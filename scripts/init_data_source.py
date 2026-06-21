#!/usr/bin/env python3
"""Create or update a paper data manifest entry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except Exception as exc:  # pragma: no cover - dependency checked at runtime
    raise SystemExit(f"PyYAML is required for YAML manifests: {exc}")

from inspect_data_source import inspect_source


def load_manifest(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"version": 1, "project": None, "data_sources": []}
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        data = json.loads(text)
    else:
        data = yaml.safe_load(text) or {}
    data.setdefault("version", 1)
    data.setdefault("data_sources", [])
    return data


def write_manifest(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() == ".json":
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    else:
        path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def infer_columns_or_variables(inspection: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    columns = {name: "" for name in inspection.get("columns", []) if isinstance(name, str)}
    variables = {}
    raw_variables = inspection.get("variables")
    if isinstance(raw_variables, dict):
        variables = {name: "" for name in raw_variables.keys()}
    return columns, variables


def upsert_source(manifest: dict[str, Any], entry: dict[str, Any]) -> None:
    sources = manifest.setdefault("data_sources", [])
    for index, existing in enumerate(sources):
        if existing.get("id") == entry["id"]:
            sources[index] = entry
            return
    sources.append(entry)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="paper_data_manifest.yaml", help="Manifest path")
    parser.add_argument("--id", required=True, help="Stable source id")
    parser.add_argument("--path", required=True, help="Source file or directory path")
    parser.add_argument(
        "--mode",
        choices=["user-imported", "script-generated"],
        default="user-imported",
        help="Data source mode",
    )
    parser.add_argument("--description", default="", help="Human-readable source description")
    parser.add_argument("--figure", action="append", default=[], help="Figure id that uses this source")
    parser.add_argument("--publishable", action="store_true", help="Mark source as publishable")
    parser.add_argument("--sensitive", action="store_true", help="Mark source as sensitive")
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    manifest = load_manifest(manifest_path)
    inspection = inspect_source(args.path)
    columns, variables = infer_columns_or_variables(inspection)

    source_format = inspection.get("format", "unknown")
    entry: dict[str, Any] = {
        "id": args.id,
        "mode": args.mode,
        "source": {
            "path": args.path,
            "format": source_format,
            "description": args.description,
        },
        "usage": {"figures": args.figure},
        "visibility": {
            "publishable": bool(args.publishable),
            "contains_sensitive_data": bool(args.sensitive),
        },
        "inspection": inspection,
    }
    if columns:
        entry["columns"] = columns
    if variables:
        entry["variables"] = variables

    upsert_source(manifest, entry)
    write_manifest(manifest_path, manifest)
    print(f"Updated {manifest_path} with data source '{args.id}'.")
    if not inspection.get("exists"):
        print("Warning: source path does not exist after environment-variable expansion.")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
