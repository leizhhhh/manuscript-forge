#!/usr/bin/env python3
"""Generated manuscript figure script for __GENERATED_FIGURE_ID__."""

from __future__ import annotations

import argparse
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except Exception as exc:  # pragma: no cover - dependency checked at runtime
    raise SystemExit(f"PyYAML is required for YAML manifests and figure specs: {exc}")

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # type: ignore
except Exception as exc:  # pragma: no cover - dependency checked at runtime
    raise SystemExit(f"matplotlib is required to render figures: {exc}")


DEFAULT_MANIFEST = "__DEFAULT_MANIFEST__"
DEFAULT_FIGURE_SPEC = "__DEFAULT_FIGURE_SPEC__"


def load_struct(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    return yaml.safe_load(text) or {}


def resolve_project_path(path_text: str, project_root: Path) -> Path:
    expanded = os.path.expandvars(os.path.expanduser(path_text))
    path = Path(expanded)
    if not path.is_absolute():
        path = project_root / path
    return path.resolve()


def find_source(manifest: dict[str, Any], source_id: str) -> dict[str, Any]:
    for source in manifest.get("data_sources", []):
        if isinstance(source, dict) and source.get("id") == source_id:
            return source
    raise SystemExit(f"data source not found in manifest: {source_id}")


def read_delimited_table(path: Path, delimiter: str | None = None) -> tuple[list[dict[str, str]], list[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        sample = handle.read(8192)
        handle.seek(0)
        if delimiter is None:
            try:
                dialect = csv.Sniffer().sniff(sample)
            except csv.Error:
                dialect = csv.excel
        else:
            dialect = csv.excel()
            dialect.delimiter = delimiter
        reader = csv.DictReader(handle, dialect=dialect)
        rows = [dict(row) for row in reader]
        return rows, list(reader.fieldnames or [])


def read_excel_table(path: Path, sheet_name: str | int | None) -> tuple[list[dict[str, Any]], list[str]]:
    try:
        import pandas as pd  # type: ignore
    except Exception as exc:  # pragma: no cover - dependency checked at runtime
        raise SystemExit(f"pandas is required to read Excel sources: {exc}") from exc
    sheet = 0 if sheet_name is None else sheet_name
    frame = pd.read_excel(path, sheet_name=sheet)
    columns = [str(column) for column in frame.columns]
    frame.columns = columns
    return frame.to_dict(orient="records"), columns


def load_table(source: dict[str, Any], source_path: Path, plot: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    source_block = source.get("source") or {}
    source_format = str(source_block.get("format") or source_path.suffix.lower().lstrip(".")).lower()
    if source_format == "csv":
        return read_delimited_table(source_path)
    if source_format in {"tsv", "tab"}:
        return read_delimited_table(source_path, delimiter="\t")
    if source_format in {"xlsx", "xls"}:
        return read_excel_table(source_path, plot.get("sheet_name"))
    raise SystemExit(
        "This generated Matplotlib script currently renders tabular sources "
        f"(csv, tsv, xlsx, xls); got {source_format!r}."
    )


def to_float(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def numeric_columns(rows: list[dict[str, Any]], columns: list[str]) -> list[str]:
    numeric: list[str] = []
    for column in columns:
        values = [to_float(row.get(column)) for row in rows[:50]]
        nonempty = [value for value in values if value is not None]
        if nonempty:
            numeric.append(column)
    return numeric


def choose_columns(plot: dict[str, Any], rows: list[dict[str, Any]], columns: list[str]) -> tuple[str | None, str, str | None]:
    x_column = plot.get("x")
    y_column = plot.get("y")
    group_column = plot.get("group")
    numeric = numeric_columns(rows, columns)

    if y_column is None:
        for candidate in numeric:
            if candidate != x_column:
                y_column = candidate
                break
    if y_column is None:
        raise SystemExit("No numeric y column found. Set plot.y in the figure spec.")

    if x_column is None:
        for candidate in columns:
            if candidate != y_column and candidate != group_column:
                x_column = candidate
                break

    for required in [item for item in (x_column, y_column, group_column) if item]:
        if required not in columns:
            raise SystemExit(f"Configured plot column is missing from the source: {required}")

    return str(x_column) if x_column else None, str(y_column), str(group_column) if group_column else None


def collect_points(
    rows: list[dict[str, Any]],
    x_column: str | None,
    y_column: str,
    group_column: str | None,
) -> dict[str, tuple[list[Any], list[float]]]:
    series: dict[str, tuple[list[Any], list[float]]] = {}
    row_index = 0
    for row in rows:
        y_value = to_float(row.get(y_column))
        if y_value is None:
            continue
        x_raw = row.get(x_column) if x_column else row_index
        x_number = to_float(x_raw)
        x_value: Any = x_number if x_number is not None else str(x_raw)
        group_value = str(row.get(group_column)) if group_column else "data"
        xs, ys = series.setdefault(group_value, ([], []))
        xs.append(x_value)
        ys.append(y_value)
        row_index += 1
    if not series:
        raise SystemExit("No plottable rows found after numeric y filtering.")
    return series


def apply_journal_style() -> None:
    plt.rcParams.update(
        {
            "font.size": 8,
            "axes.labelsize": 8,
            "axes.titlesize": 8,
            "legend.fontsize": 7,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "lines.linewidth": 1.2,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def draw_figure(series: dict[str, tuple[list[Any], list[float]]], plot: dict[str, Any]) -> Any:
    apply_journal_style()
    width = float(plot.get("width_inches", 3.4))
    height = float(plot.get("height_inches", 2.4))
    fig, ax = plt.subplots(figsize=(width, height))
    plot_type = str(plot.get("type", "line")).lower()

    for label, (xs, ys) in series.items():
        display_label = label if len(series) > 1 else None
        if plot_type == "scatter":
            ax.scatter(xs, ys, s=float(plot.get("marker_size", 14)), label=display_label)
        elif plot_type == "bar":
            ax.bar([str(x) for x in xs], ys, label=display_label)
        elif plot_type == "line":
            ax.plot(xs, ys, marker=str(plot.get("marker", "o")), label=display_label)
        else:
            raise SystemExit(f"Unsupported plot.type: {plot_type}")

    if plot.get("title"):
        ax.set_title(str(plot["title"]))
    if plot.get("xlabel"):
        ax.set_xlabel(str(plot["xlabel"]))
    if plot.get("ylabel"):
        ax.set_ylabel(str(plot["ylabel"]))
    if len(series) > 1:
        ax.legend(frameon=False)
    if bool(plot.get("grid", True)):
        ax.grid(True, linewidth=0.35, alpha=0.35)
    fig.tight_layout()
    return fig


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=DEFAULT_MANIFEST, help="YAML or JSON data manifest")
    parser.add_argument("--figure-spec", default=DEFAULT_FIGURE_SPEC, help="YAML or JSON figure spec")
    parser.add_argument("--project-root", default=".", help="Project root for relative paths")
    parser.add_argument("--output", help="Override output figure path")
    args = parser.parse_args()

    project_root = Path(args.project_root).resolve()
    manifest_path = resolve_project_path(args.manifest, project_root)
    figure_spec_path = resolve_project_path(args.figure_spec, project_root)
    manifest = load_struct(manifest_path)
    spec = load_struct(figure_spec_path)
    plot = spec.get("plot") or {}
    if not isinstance(plot, dict):
        raise SystemExit("figure spec field plot must be an object")

    source_ids = spec.get("data_sources") or []
    if not isinstance(source_ids, list):
        raise SystemExit("figure spec field data_sources must be a list")
    source_id = str(plot.get("source") or (source_ids[0] if source_ids else ""))
    if not source_id:
        raise SystemExit("figure spec must define data_sources or plot.source")

    source = find_source(manifest, source_id)
    source_block = source.get("source") or {}
    source_path_text = source_block.get("path")
    if not source_path_text:
        raise SystemExit(f"data source {source_id} is missing source.path")
    source_path = resolve_project_path(str(source_path_text), project_root)
    if not source_path.exists():
        raise SystemExit(f"data source path does not exist: {source_path}")

    rows, columns = load_table(source, source_path, plot)
    x_column, y_column, group_column = choose_columns(plot, rows, columns)
    series = collect_points(rows, x_column, y_column, group_column)
    fig = draw_figure(series, plot)

    outputs = spec.get("outputs") or {}
    output_text = args.output or outputs.get("manuscript_pdf")
    if not output_text:
        raise SystemExit("No output path configured. Set outputs.manuscript_pdf or pass --output.")
    output_path = resolve_project_path(str(output_text), project_root)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)

    plotted_points = sum(len(items[1]) for items in series.values())
    run_log_path = Path(str(output_path) + ".runlog.json")
    run_log = {
        "generated_by": "manuscript-forge",
        "figure_id": spec.get("id"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "manifest": str(manifest_path),
        "figure_spec": str(figure_spec_path),
        "data_source_id": source_id,
        "data_source_path": str(source_path),
        "output": str(output_path),
        "row_count": len(rows),
        "plotted_points": plotted_points,
        "columns": columns,
        "x": x_column,
        "y": y_column,
        "group": group_column,
    }
    run_log_path.write_text(json.dumps(run_log, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved figure: {output_path}")
    print(f"Saved run log: {run_log_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
