#!/usr/bin/env python3
"""Inspect a user-provided data source for paper figure manifests."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
from typing import Any


def expand_path(path: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(path))).resolve()


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def detect_format(path: Path) -> str:
    if path.is_dir():
        suffixes = {p.suffix.lower() for p in path.iterdir() if p.is_file()}
        image_suffixes = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
        if suffixes and suffixes.issubset(image_suffixes):
            return "image-folder"
        return "directory"
    suffix = path.suffix.lower().lstrip(".")
    return suffix or "unknown"


def inspect_csv(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        sample = handle.read(8192)
        handle.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample)
        except csv.Error:
            dialect = csv.excel
        reader = csv.reader(handle, dialect)
        header = next(reader, [])
        rows_preview = []
        for _, row in zip(range(5), reader):
            rows_preview.append(row)
    return {
        "columns": header,
        "preview_rows": rows_preview,
        "delimiter": getattr(dialect, "delimiter", ","),
    }


def inspect_npz(path: Path) -> dict[str, Any]:
    try:
        import numpy as np  # type: ignore
    except Exception as exc:  # pragma: no cover - environment dependent
        return {"warning": f"numpy unavailable: {exc}"}
    with np.load(path, allow_pickle=False) as data:
        return {
            "variables": {
                name: {"shape": list(data[name].shape), "dtype": str(data[name].dtype)}
                for name in data.files
            }
        }


def inspect_mat(path: Path) -> dict[str, Any]:
    try:
        from scipy.io import whosmat  # type: ignore
    except Exception as exc:  # pragma: no cover - environment dependent
        return {"warning": f"scipy unavailable: {exc}"}
    return {
        "variables": {
            name: {"shape": list(shape), "class": cls}
            for name, shape, cls in whosmat(path)
        }
    }


def inspect_directory(path: Path) -> dict[str, Any]:
    files = [p for p in path.rglob("*") if p.is_file()]
    suffix_counts: dict[str, int] = {}
    total_bytes = 0
    for item in files:
        suffix = item.suffix.lower() or "<none>"
        suffix_counts[suffix] = suffix_counts.get(suffix, 0) + 1
        try:
            total_bytes += item.stat().st_size
        except OSError:
            pass
    return {
        "file_count": len(files),
        "total_bytes": total_bytes,
        "suffix_counts": suffix_counts,
        "sample_files": [str(p.relative_to(path)) for p in files[:10]],
    }


def inspect_source(path_text: str) -> dict[str, Any]:
    path = expand_path(path_text)
    result: dict[str, Any] = {
        "input_path": path_text,
        "resolved_path": str(path),
        "exists": path.exists(),
    }
    if not path.exists():
        return result

    stat = path.stat()
    fmt = detect_format(path)
    result.update(
        {
            "format": fmt,
            "modified_time": stat.st_mtime,
        }
    )

    if path.is_file():
        result.update({"size_bytes": stat.st_size, "sha256": sha256_file(path)})
        if fmt == "csv":
            result.update(inspect_csv(path))
        elif fmt == "npz":
            result.update(inspect_npz(path))
        elif fmt == "mat":
            result.update(inspect_mat(path))
    elif path.is_dir():
        result.update(inspect_directory(path))

    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="File or directory to inspect")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    args = parser.parse_args()

    result = inspect_source(args.path)
    print(json.dumps(result, indent=2 if args.pretty else None, ensure_ascii=False))
    return 0 if result.get("exists") else 2


if __name__ == "__main__":
    raise SystemExit(main())
