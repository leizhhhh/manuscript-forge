#!/usr/bin/env python3
"""Fetch and cache journal author requirements for a paper project."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except Exception as exc:  # pragma: no cover - dependency checked at runtime
    raise SystemExit(f"PyYAML is required for project config updates: {exc}")


SENSITIVE_QUERY_KEYS = {
    "api_key",
    "apikey",
    "access_token",
    "auth",
    "cookie",
    "key",
    "password",
    "private_key",
    "secret",
    "token",
}

RELEVANT_TERMS = [
    "author",
    "caption",
    "figure",
    "font",
    "format",
    "guideline",
    "image",
    "latex",
    "manuscript",
    "reference",
    "submission",
    "table",
    "template",
]


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self.parts: list[str] = []
        self.title_parts: list[str] = []
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript"}:
            self._skip_depth += 1
        if tag == "title":
            self._in_title = True
        if tag in {"br", "p", "div", "section", "article", "li", "tr", "h1", "h2", "h3", "h4"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"} and self._skip_depth:
            self._skip_depth -= 1
        if tag == "title":
            self._in_title = False
        if tag in {"p", "div", "section", "article", "li", "tr", "h1", "h2", "h3", "h4"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        text = html.unescape(data).strip()
        if not text:
            return
        if self._in_title:
            self.title_parts.append(text)
        self.parts.append(text)
        self.parts.append(" ")

    def text(self) -> str:
        return normalize_text("".join(self.parts))

    def title(self) -> str | None:
        title = normalize_inline(" ".join(self.title_parts))
        return title or None


def normalize_inline(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def normalize_text(text: str) -> str:
    lines = []
    for raw_line in text.splitlines():
        line = normalize_inline(raw_line)
        if line:
            lines.append(line)
    return "\n".join(lines)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def slugify(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-").lower()
    return slug or "journal"


def resolve_project_path(path_text: str, project_root: Path) -> Path:
    path = Path(os.path.expandvars(os.path.expanduser(path_text)))
    if not path.is_absolute():
        path = project_root / path
    return path.resolve()


def relative_or_absolute(path: Path, project_root: Path) -> str:
    try:
        return path.resolve().relative_to(project_root.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def write_yaml(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def check_url_for_sensitive_query(url: str, allow_sensitive_url: bool) -> None:
    if is_probable_local_path(url):
        return
    parsed = urllib.parse.urlparse(url)
    query = urllib.parse.parse_qs(parsed.query)
    sensitive = [key for key in query if key.lower() in SENSITIVE_QUERY_KEYS]
    if sensitive and not allow_sensitive_url:
        keys = ", ".join(sorted(sensitive))
        raise SystemExit(
            f"Refusing to fetch URL with sensitive-looking query key(s): {keys}. "
            "Remove credentials from the URL or pass --allow-sensitive-url."
        )


def is_probable_local_path(source: str) -> bool:
    path = Path(os.path.expandvars(os.path.expanduser(source)))
    if path.exists():
        return True
    return bool(re.match(r"^[A-Za-z]:[\\/]", source))


def read_local_or_url(source: str, timeout: float, user_agent: str) -> tuple[bytes, str, str | None]:
    if is_probable_local_path(source):
        path = Path(os.path.expandvars(os.path.expanduser(source)))
        data = path.read_bytes()
        content_type = "text/html" if path.suffix.lower() in {".htm", ".html"} else "text/plain"
        return data, content_type, None

    parsed = urllib.parse.urlparse(source)
    if parsed.scheme in {"", "file"}:
        path = Path(urllib.request.url2pathname(parsed.path)) if parsed.scheme == "file" else Path(source)
        data = path.read_bytes()
        content_type = "text/html" if path.suffix.lower() in {".htm", ".html"} else "text/plain"
        return data, content_type, None

    if parsed.scheme not in {"http", "https"}:
        raise SystemExit(f"Unsupported requirements source scheme: {parsed.scheme}")

    request = urllib.request.Request(source, headers={"User-Agent": user_agent})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - user-provided URL is intentional
        data = response.read()
        content_type = response.headers.get("content-type", "")
        final_url = response.geturl()
    return data, content_type, final_url


def extract_content(data: bytes, content_type: str, source: str) -> tuple[str, str | None, str]:
    lower_type = content_type.lower()
    suffix = Path(urllib.parse.urlparse(source).path).suffix.lower()
    is_html = "html" in lower_type or suffix in {".htm", ".html"}
    if is_html:
        text_input = data.decode("utf-8", errors="replace")
        parser = TextExtractor()
        parser.feed(text_input)
        return parser.text(), parser.title(), "html"
    text = data.decode("utf-8", errors="replace")
    return normalize_text(text), None, "text"


def relevant_lines(text: str, limit: int = 80) -> list[str]:
    patterns = [re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE) for term in RELEVANT_TERMS]
    selected: list[str] = []
    seen: set[str] = set()
    for line in text.splitlines():
        if any(pattern.search(line) for pattern in patterns):
            if line not in seen:
                selected.append(line)
                seen.add(line)
        if len(selected) >= limit:
            break
    return selected


def write_cache_files(
    output_dir: Path,
    source: str,
    data: bytes,
    content_type: str,
    extracted_text: str,
    title: str | None,
    metadata: dict[str, Any],
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_suffix = ".html" if metadata["source_kind"] == "html" else ".txt"
    raw_path = output_dir / f"raw{raw_suffix}"
    text_path = output_dir / "extracted_text.md"
    checklist_path = output_dir / "checklist_seed.md"
    metadata_path = output_dir / "metadata.json"

    raw_path.write_bytes(data)
    text_header = [
        "# Extracted Journal Requirements",
        "",
        f"- Source: {source}",
        f"- Checked at: {metadata['checked_at_utc']}",
        f"- Content type: {content_type or 'unknown'}",
        f"- SHA256: {metadata['sha256']}",
    ]
    if title:
        text_header.append(f"- Title: {title}")
    text_path.write_text("\n".join(text_header) + "\n\n" + extracted_text + "\n", encoding="utf-8")

    lines = relevant_lines(extracted_text)
    checklist_body = "\n".join(f"- {line}" for line in lines) if lines else "- TODO: Review extracted_text.md manually."
    checklist_path.write_text(
        "\n".join(
            [
                "# Journal Requirement Checklist Seed",
                "",
                "Review these extracted lines before turning them into project rules.",
                "",
                checklist_body,
                "",
            ]
        ),
        encoding="utf-8",
    )

    metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {
        "raw": raw_path,
        "text": text_path,
        "checklist": checklist_path,
        "metadata": metadata_path,
    }


def update_project_config(
    config_path: Path,
    project_root: Path,
    journal_name: str | None,
    source_url: str,
    metadata: dict[str, Any],
    paths: dict[str, Path],
) -> None:
    config = load_yaml(config_path)
    journal = config.setdefault("journal", {})
    if not isinstance(journal, dict):
        raise SystemExit("project config field journal must be an object")
    if journal_name:
        journal["name"] = journal_name
    journal["requirements_source_url"] = source_url
    journal["requirements_checked_at"] = metadata["checked_at_utc"]
    journal["requirements_cache_dir"] = relative_or_absolute(paths["metadata"].parent, project_root)
    journal["requirements_metadata"] = relative_or_absolute(paths["metadata"], project_root)
    journal["requirements_text"] = relative_or_absolute(paths["text"], project_root)
    journal["requirements_checklist_seed"] = relative_or_absolute(paths["checklist"], project_root)
    write_yaml(config_path, config)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="Journal requirements URL or local HTML/text file")
    parser.add_argument("--journal-name", help="Journal or venue name")
    parser.add_argument("--project-config", help="Project config YAML to update")
    parser.add_argument("--project-root", help="Project root; defaults to config parent or current directory")
    parser.add_argument("--output-dir", help="Cache output directory")
    parser.add_argument("--timeout", type=float, default=30.0, help="Network timeout in seconds")
    parser.add_argument(
        "--user-agent",
        default="manuscript-forge/0.1 (+https://openai.com)",
        help="User-Agent header for HTTP(S) requests",
    )
    parser.add_argument("--no-config-update", action="store_true", help="Do not update project config")
    parser.add_argument("--allow-sensitive-url", action="store_true", help="Allow sensitive-looking query keys")
    args = parser.parse_args()

    check_url_for_sensitive_query(args.url, args.allow_sensitive_url)
    config_path = Path(args.project_config).resolve() if args.project_config else None
    project_root = (
        Path(args.project_root).resolve()
        if args.project_root
        else (config_path.parent.resolve() if config_path else Path.cwd().resolve())
    )
    parsed = urllib.parse.urlparse(args.url)
    source_slug = slugify(args.journal_name or parsed.netloc or Path(parsed.path).stem or "journal")
    output_dir = (
        resolve_project_path(args.output_dir, project_root)
        if args.output_dir
        else project_root / "generated" / "journal_requirements" / source_slug
    )

    data, content_type, final_url = read_local_or_url(args.url, args.timeout, args.user_agent)
    extracted_text, title, source_kind = extract_content(data, content_type, args.url)
    checked_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    metadata: dict[str, Any] = {
        "source_url": args.url,
        "final_url": final_url or args.url,
        "journal_name": args.journal_name,
        "checked_at_utc": checked_at,
        "content_type": content_type,
        "source_kind": source_kind,
        "size_bytes": len(data),
        "sha256": sha256_bytes(data),
        "title": title,
        "extracted_line_count": len(extracted_text.splitlines()),
    }
    paths = write_cache_files(output_dir, args.url, data, content_type, extracted_text, title, metadata)

    if config_path and not args.no_config_update:
        update_project_config(config_path, project_root, args.journal_name, args.url, metadata, paths)
        print(f"Updated project config: {config_path}")
    elif not config_path and not args.no_config_update:
        print("No project config was provided; cache files were written without config update.", file=sys.stderr)

    print(f"Cached journal requirements in: {output_dir}")
    print(f"Extracted text: {paths['text']}")
    print(f"Checklist seed: {paths['checklist']}")
    print(f"Metadata: {paths['metadata']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
