#!/usr/bin/env python3
"""Generate a manuscript plotting script from a manifest and figure spec."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except Exception as exc:  # pragma: no cover - dependency checked at runtime
    raise SystemExit(f"PyYAML is required for YAML figure specs: {exc}")


SKILL_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = SKILL_ROOT / "assets" / "templates" / "matplotlib_figure.py"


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


def relative_or_absolute(path: Path, project_root: Path) -> str:
    try:
        return path.resolve().relative_to(project_root.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def source_ids_from_spec(spec: dict[str, Any]) -> list[str]:
    raw_ids = spec.get("data_sources", [])
    if raw_ids is None:
        raw_ids = []
    if not isinstance(raw_ids, list):
        raise SystemExit("figure spec field data_sources must be a list")
    source_ids = [str(item) for item in raw_ids]

    plot = spec.get("plot") or {}
    if not isinstance(plot, dict):
        raise SystemExit("figure spec field plot must be an object when present")
    plot_source = plot.get("source")
    if plot_source and str(plot_source) not in source_ids:
        source_ids.append(str(plot_source))
    return source_ids


def check_sources(manifest: dict[str, Any], spec: dict[str, Any]) -> None:
    manifest_sources = {
        str(source.get("id")): source
        for source in manifest.get("data_sources", [])
        if isinstance(source, dict) and source.get("id")
    }
    missing = [source_id for source_id in source_ids_from_spec(spec) if source_id not in manifest_sources]
    if missing:
        raise SystemExit(f"figure spec references unknown data source id(s): {', '.join(missing)}")


def default_script_path(spec: dict[str, Any], project_root: Path) -> Path:
    script = spec.get("script") or {}
    if not isinstance(script, dict):
        raise SystemExit("figure spec field script must be an object")
    language = str(script.get("language", "python")).lower()
    if language not in {"python", "py"}:
        raise SystemExit(f"only Python plotting scripts are generated in this milestone; got {language!r}")
    script_path = script.get("path")
    if not script_path:
        figure_id = str(spec.get("id") or "figure")
        script_path = f"scripts/{figure_id}.py"
    return resolve_project_path(str(script_path), project_root)


def render_template(template: str, figure_id: str, manifest_ref: str, spec_ref: str) -> str:
    return (
        template.replace("__GENERATED_FIGURE_ID__", figure_id)
        .replace("__DEFAULT_MANIFEST__", manifest_ref)
        .replace("__DEFAULT_FIGURE_SPEC__", spec_ref)
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="YAML or JSON data manifest")
    parser.add_argument("--figure-spec", required=True, help="YAML or JSON figure specification")
    parser.add_argument("--output", help="Generated plotting script path; defaults to spec script.path")
    parser.add_argument(
        "--project-root",
        help="Project root for relative paths; defaults to the manifest parent directory",
    )
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    figure_spec_path = Path(args.figure_spec).resolve()
    project_root = Path(args.project_root).resolve() if args.project_root else manifest_path.parent.resolve()

    manifest = load_struct(manifest_path)
    spec = load_struct(figure_spec_path)
    check_sources(manifest, spec)

    output_path = (
        resolve_project_path(args.output, project_root)
        if args.output
        else default_script_path(spec, project_root)
    )
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    script_text = render_template(
        template=template,
        figure_id=str(spec.get("id") or output_path.stem),
        manifest_ref=relative_or_absolute(manifest_path, project_root),
        spec_ref=relative_or_absolute(figure_spec_path, project_root),
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(script_text, encoding="utf-8")
    print(f"Generated plotting script: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
