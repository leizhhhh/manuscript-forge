#!/usr/bin/env python3
"""Audit LaTeX manuscript figure/table references and configured outputs."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except Exception as exc:  # pragma: no cover - dependency checked at runtime
    raise SystemExit(f"PyYAML is required for YAML figure specs: {exc}")


LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
REF_RE = re.compile(r"\\(?:ref|eqref|autoref|cref|Cref)\{([^}]+)\}")
INCLUDEGRAPHICS_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")
FLOAT_RE = re.compile(r"\\begin\{(figure|table)\}.*?\\end\{\1\}", re.DOTALL)
CAPTION_RE = re.compile(r"\\caption(?:\[[^\]]*\])?\{")


@dataclass
class Finding:
    severity: str
    message: str


def load_struct(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    return yaml.safe_load(text) or {}


def resolve_project_path(path_text: str, project_root: Path) -> Path:
    path = Path(path_text)
    if not path.is_absolute():
        path = project_root / path
    return path.resolve()


def split_ref_targets(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


def find_labels(text: str) -> dict[str, int]:
    labels: dict[str, int] = {}
    for match in LABEL_RE.finditer(text):
        labels.setdefault(match.group(1), match.start())
    return labels


def find_refs(text: str) -> dict[str, list[int]]:
    refs: dict[str, list[int]] = {}
    for match in REF_RE.finditer(text):
        for target in split_ref_targets(match.group(1)):
            refs.setdefault(target, []).append(match.start())
    return refs


def existing_graphics_path(path_text: str, base_dir: Path) -> Path | None:
    raw = path_text.strip()
    candidate = resolve_project_path(raw, base_dir)
    if candidate.exists():
        return candidate
    if candidate.suffix:
        return None
    for suffix in [".pdf", ".png", ".jpg", ".jpeg", ".eps"]:
        with_suffix = candidate.with_suffix(suffix)
        if with_suffix.exists():
            return with_suffix
    return None


def audit_float_blocks(text: str, findings: list[Finding]) -> None:
    for match in FLOAT_RE.finditer(text):
        kind = match.group(1)
        block = match.group(0)
        labels = LABEL_RE.findall(block)
        if not labels:
            findings.append(Finding("warning", f"{kind} float at character {match.start()} has no label"))
        if not CAPTION_RE.search(block):
            label_text = f" {labels[0]}" if labels else ""
            findings.append(Finding("error", f"{kind} float{label_text} has no caption"))
        if kind == "table" and "\\toprule" not in block:
            label_text = f" {labels[0]}" if labels else ""
            findings.append(Finding("warning", f"table{label_text} does not use booktabs top rule"))


def audit_refs_and_labels(text: str, findings: list[Finding]) -> tuple[dict[str, int], dict[str, list[int]]]:
    labels = find_labels(text)
    refs = find_refs(text)
    for target, positions in refs.items():
        if target not in labels:
            findings.append(Finding("error", f"reference target has no matching label: {target}"))
        elif positions and min(positions) > labels[target]:
            if target.startswith(("fig:", "tab:")):
                findings.append(Finding("warning", f"first reference to {target} appears after its float label"))
    for label in labels:
        if label.startswith(("fig:", "tab:")) and label not in refs:
            findings.append(Finding("warning", f"figure/table label is not referenced: {label}"))
    return labels, refs


def audit_graphics_files(text: str, manuscript_dir: Path, findings: list[Finding]) -> None:
    for match in INCLUDEGRAPHICS_RE.finditer(text):
        graphics_path = match.group(1)
        if existing_graphics_path(graphics_path, manuscript_dir) is None:
            findings.append(Finding("error", f"included graphics file does not exist: {graphics_path}"))


def spec_paths(specs_dir: Path | None, figure_specs: list[str]) -> list[Path]:
    paths = [Path(path).resolve() for path in figure_specs]
    if specs_dir:
        paths.extend(sorted(path.resolve() for path in specs_dir.glob("*.yaml")))
        paths.extend(sorted(path.resolve() for path in specs_dir.glob("*.yml")))
        paths.extend(sorted(path.resolve() for path in specs_dir.glob("*.json")))
    unique: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        if path not in seen:
            unique.append(path)
            seen.add(path)
    return unique


def audit_specs(
    paths: list[Path],
    labels: dict[str, int],
    refs: dict[str, list[int]],
    project_root: Path,
    findings: list[Finding],
) -> None:
    for path in paths:
        if not path.exists():
            findings.append(Finding("error", f"figure spec does not exist: {path}"))
            continue
        spec = load_struct(path)
        spec_id = str(spec.get("id") or path.stem)
        label = spec.get("label")
        if label:
            label_text = str(label)
            if label_text not in labels:
                findings.append(Finding("warning", f"spec {spec_id} label is not present in manuscript: {label_text}"))
            elif label_text not in refs:
                findings.append(Finding("warning", f"spec {spec_id} label is present but not referenced: {label_text}"))
        outputs = spec.get("outputs") or {}
        if isinstance(outputs, dict) and outputs.get("manuscript_pdf"):
            output_path = resolve_project_path(str(outputs["manuscript_pdf"]), project_root)
            if not output_path.exists():
                findings.append(Finding("error", f"spec {spec_id} output file does not exist: {output_path}"))


def print_findings(findings: list[Finding]) -> None:
    error_count = sum(1 for finding in findings if finding.severity == "error")
    warning_count = sum(1 for finding in findings if finding.severity == "warning")
    print(f"Audit findings: {error_count} error(s), {warning_count} warning(s)")
    for finding in findings:
        print(f"{finding.severity.upper()}: {finding.message}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manuscript", required=True, help="Main LaTeX manuscript path")
    parser.add_argument("--project-root", help="Project root; defaults to manuscript parent")
    parser.add_argument("--specs-dir", help="Directory containing figure spec YAML/JSON files")
    parser.add_argument("--figure-spec", action="append", default=[], help="Specific figure spec to audit")
    parser.add_argument("--json", action="store_true", help="Emit JSON findings")
    args = parser.parse_args()

    manuscript_path = Path(args.manuscript).resolve()
    if not manuscript_path.exists():
        print(f"ERROR: manuscript does not exist: {manuscript_path}")
        return 1
    project_root = Path(args.project_root).resolve() if args.project_root else manuscript_path.parent.resolve()
    specs_dir = resolve_project_path(args.specs_dir, project_root) if args.specs_dir else None

    text = manuscript_path.read_text(encoding="utf-8", errors="replace")
    findings: list[Finding] = []
    audit_float_blocks(text, findings)
    labels, refs = audit_refs_and_labels(text, findings)
    audit_graphics_files(text, manuscript_path.parent, findings)
    audit_specs(spec_paths(specs_dir, args.figure_spec), labels, refs, project_root, findings)

    if args.json:
        print(
            json.dumps(
                [finding.__dict__ for finding in findings],
                indent=2,
                ensure_ascii=False,
            )
        )
    else:
        print_findings(findings)
    return 1 if any(finding.severity == "error" for finding in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
