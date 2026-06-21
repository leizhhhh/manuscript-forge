#!/usr/bin/env python3
"""Run a generated manuscript figure script and save its configured output."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except Exception as exc:  # pragma: no cover - dependency checked at runtime
    raise SystemExit(f"PyYAML is required for YAML figure specs: {exc}")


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


def script_path_from_spec(spec: dict[str, Any], project_root: Path) -> Path:
    script = spec.get("script") or {}
    if not isinstance(script, dict):
        raise SystemExit("figure spec field script must be an object")
    script_path = script.get("path")
    if not script_path:
        figure_id = str(spec.get("id") or "figure")
        script_path = f"scripts/{figure_id}.py"
    return resolve_project_path(str(script_path), project_root)


def run_checked(command: list[str], cwd: Path) -> int:
    print("Running:")
    print(" ".join(command))
    completed = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    if completed.stdout:
        print(completed.stdout, end="")
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr)
    return completed.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="YAML or JSON data manifest")
    parser.add_argument("--figure-spec", required=True, help="YAML or JSON figure specification")
    parser.add_argument("--script", help="Override generated script path")
    parser.add_argument("--output", help="Override figure output path")
    parser.add_argument(
        "--project-root",
        help="Project root for relative paths; defaults to the manifest parent directory",
    )
    parser.add_argument("--python", default=sys.executable, help="Python executable for the figure script")
    parser.add_argument(
        "--no-manifest-check",
        action="store_true",
        help="Skip data manifest validation before rendering",
    )
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    figure_spec_path = Path(args.figure_spec).resolve()
    project_root = Path(args.project_root).resolve() if args.project_root else manifest_path.parent.resolve()
    spec = load_struct(figure_spec_path)

    script_path = resolve_project_path(args.script, project_root) if args.script else script_path_from_spec(spec, project_root)
    if not script_path.exists():
        print(f"ERROR: generated script does not exist: {script_path}", file=sys.stderr)
        print("Run generate_plot_script.py first.", file=sys.stderr)
        return 1

    if not args.no_manifest_check:
        validator = Path(__file__).resolve().with_name("check_data_manifest.py")
        code = run_checked(
            [sys.executable, str(validator), "--manifest", str(manifest_path)],
            cwd=project_root,
        )
        if code:
            return code

    command = [
        args.python,
        str(script_path),
        "--manifest",
        str(manifest_path),
        "--figure-spec",
        str(figure_spec_path),
        "--project-root",
        str(project_root),
    ]
    if args.output:
        command.extend(["--output", str(resolve_project_path(args.output, project_root))])
    return run_checked(command, cwd=project_root)


if __name__ == "__main__":
    raise SystemExit(main())
