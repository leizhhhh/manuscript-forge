#!/usr/bin/env python3
"""Create a distributable zip package for this skill."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from install_local_skill import default_validator, iter_copy_files, run_validator, skill_root_from_script


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_version(value: str) -> str:
    version = re.sub(r"[^A-Za-z0-9._+-]+", "-", value).strip("-")
    if not version:
        raise SystemExit("Version cannot be empty after sanitization")
    return version


def default_version() -> str:
    return datetime.now(timezone.utc).strftime("%Y.%m.%d.%H%M%S")


def read_skill_name(source: Path) -> str:
    skill_md = source / "SKILL.md"
    text = skill_md.read_text(encoding="utf-8")
    match = re.search(r"^name:\s*([A-Za-z0-9_.-]+)\s*$", text, re.MULTILINE)
    if match:
        return match.group(1)
    return source.name


def file_record(source: Path, path: Path) -> dict[str, Any]:
    rel = path.relative_to(source).as_posix()
    data = path.read_bytes()
    return {
        "path": rel,
        "size_bytes": len(data),
        "sha256": sha256_bytes(data),
    }


def build_manifest(source: Path, skill_name: str, version: str, files: list[Path]) -> dict[str, Any]:
    created_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    file_records = [file_record(source, path) for path in files]
    return {
        "package_schema": 1,
        "name": skill_name,
        "version": version,
        "created_at_utc": created_at,
        "file_count": len(file_records),
        "files": file_records,
        "install_hint": f"Extract the '{skill_name}' folder into your Codex skills directory.",
        "excludes": [
            ".git",
            "__pycache__",
            ".pytest_cache",
            ".mypy_cache",
            "generated",
            "*.pyc",
            "*.pyo",
            "*.tmp",
        ],
    }


def write_package(zip_path: Path, source: Path, skill_name: str, manifest: dict[str, Any], files: list[Path]) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8") + b"\n"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            rel = path.relative_to(source).as_posix()
            archive.write(path, f"{skill_name}/{rel}")
        archive.writestr(f"{skill_name}/release_manifest.json", manifest_bytes)


def verify_package(zip_path: Path, skill_name: str, manifest: dict[str, Any]) -> None:
    with zipfile.ZipFile(zip_path, "r") as archive:
        names = set(archive.namelist())
    required = {
        f"{skill_name}/SKILL.md",
        f"{skill_name}/agents/openai.yaml",
        f"{skill_name}/release_manifest.json",
    }
    missing = required - names
    if missing:
        raise SystemExit(f"Package is missing required entries: {', '.join(sorted(missing))}")

    forbidden_markers = ["/__pycache__/", "/.git/", "/generated/"]
    bad_entries = [
        name
        for name in names
        if any(marker in f"/{name}" for marker in forbidden_markers)
        or name.endswith((".pyc", ".pyo", ".tmp"))
    ]
    if bad_entries:
        raise SystemExit(f"Package contains excluded entries: {', '.join(sorted(bad_entries)[:10])}")

    expected_count = int(manifest["file_count"]) + 1
    if len(names) != expected_count:
        raise SystemExit(f"Package entry count mismatch: expected {expected_count}, got {len(names)}")


def write_external_manifest(zip_path: Path, manifest: dict[str, Any]) -> Path:
    external = dict(manifest)
    external["zip_file"] = zip_path.name
    external["zip_size_bytes"] = zip_path.stat().st_size
    external["zip_sha256"] = sha256_file(zip_path)
    external_path = zip_path.with_suffix(".manifest.json")
    external_path.write_text(json.dumps(external, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return external_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=str(skill_root_from_script()), help="Source skill directory")
    parser.add_argument("--output-dir", default="dist/skills", help="Directory for package artifacts")
    parser.add_argument("--version", default=default_version(), help="Package version string")
    parser.add_argument(
        "--validator",
        default=str(default_validator()),
        help="quick_validate.py path; pass empty string to skip validation",
    )
    args = parser.parse_args()

    source = Path(args.source).resolve()
    if not (source / "SKILL.md").exists():
        raise SystemExit(f"Source is not a skill directory; missing SKILL.md: {source}")
    validator = Path(args.validator).resolve() if args.validator else None
    run_validator(validator, source, "source")

    skill_name = read_skill_name(source)
    version = safe_version(args.version)
    output_dir = Path(args.output_dir).resolve()
    zip_path = output_dir / f"{skill_name}-{version}.zip"
    if zip_path.exists():
        raise SystemExit(f"Package already exists: {zip_path}")

    files = iter_copy_files(source)
    manifest = build_manifest(source, skill_name, version, files)
    write_package(zip_path, source, skill_name, manifest, files)
    verify_package(zip_path, skill_name, manifest)
    external_manifest = write_external_manifest(zip_path, manifest)

    print(f"Packaged {manifest['file_count']} file(s).")
    print(f"Zip: {zip_path}")
    print(f"Manifest: {external_manifest}")
    print(f"Zip SHA256: {sha256_file(zip_path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
