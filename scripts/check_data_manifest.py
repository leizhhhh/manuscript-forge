#!/usr/bin/env python3
"""Validate paper figure data manifest structure and paths."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except Exception as exc:  # pragma: no cover - dependency checked at runtime
    raise SystemExit(f"PyYAML is required for YAML manifests: {exc}")


SECRET_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in [
        r"api[_-]?key",
        r"token",
        r"password",
        r"passwd",
        r"cookie",
        r"secret",
        r"private[_-]?key",
    ]
]


def load_manifest(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    return yaml.safe_load(text) or {}


def expand_path(path_text: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(path_text))).resolve()


def has_unexpanded_variable(path_text: str) -> bool:
    return "%" in path_text or "$" in path_text


def scan_for_sensitive_keys(value: Any, trail: str = "") -> list[str]:
    findings: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            current = f"{trail}.{key}" if trail else str(key)
            if any(pattern.search(str(key)) for pattern in SECRET_PATTERNS):
                findings.append(current)
            findings.extend(scan_for_sensitive_keys(item, current))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            findings.extend(scan_for_sensitive_keys(item, f"{trail}[{index}]"))
    return findings


def validate_source(source: dict[str, Any], index: int, check_paths: bool) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    source_id = source.get("id", f"<index {index}>")

    if not source.get("id"):
        errors.append(f"data_sources[{index}] missing id")
    if source.get("mode") not in {"user-imported", "script-generated"}:
        errors.append(f"{source_id}: mode must be user-imported or script-generated")

    source_block = source.get("source")
    if not isinstance(source_block, dict):
        errors.append(f"{source_id}: missing source block")
        return errors, warnings

    path_text = source_block.get("path")
    if not path_text:
        errors.append(f"{source_id}: missing source.path")
    elif check_paths:
        resolved = expand_path(str(path_text))
        if has_unexpanded_variable(str(path_text)):
            warnings.append(f"{source_id}: source.path contains an environment variable: {path_text}")
        if not resolved.exists():
            errors.append(f"{source_id}: source.path does not exist after expansion: {resolved}")

    if not source_block.get("format"):
        warnings.append(f"{source_id}: missing source.format")
    if not source_block.get("description"):
        warnings.append(f"{source_id}: missing source.description")

    visibility = source.get("visibility")
    if not isinstance(visibility, dict):
        warnings.append(f"{source_id}: missing visibility block")
    else:
        for key in ("publishable", "contains_sensitive_data"):
            if key not in visibility:
                warnings.append(f"{source_id}: visibility.{key} is not set")

    usage = source.get("usage")
    if not isinstance(usage, dict) or "figures" not in usage:
        warnings.append(f"{source_id}: usage.figures is not set")

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="YAML or JSON manifest path")
    parser.add_argument("--no-path-check", action="store_true", help="Skip checking source.path existence")
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    if not manifest_path.exists():
        print(f"ERROR: manifest does not exist: {manifest_path}")
        return 1

    manifest = load_manifest(manifest_path)
    errors: list[str] = []
    warnings: list[str] = []

    if manifest.get("version") != 1:
        warnings.append("manifest version should be 1")

    sources = manifest.get("data_sources")
    if not isinstance(sources, list):
        errors.append("data_sources must be a list")
        sources = []

    seen_ids: set[str] = set()
    for index, source in enumerate(sources):
        if not isinstance(source, dict):
            errors.append(f"data_sources[{index}] must be an object")
            continue
        source_id = source.get("id")
        if source_id in seen_ids:
            errors.append(f"duplicate data source id: {source_id}")
        if source_id:
            seen_ids.add(str(source_id))
        item_errors, item_warnings = validate_source(source, index, not args.no_path_check)
        errors.extend(item_errors)
        warnings.extend(item_warnings)

    sensitive = scan_for_sensitive_keys(manifest)
    for key_path in sensitive:
        warnings.append(f"possible sensitive field name: {key_path}")

    print(f"Checked {manifest_path}: {len(sources)} data source(s)")
    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
