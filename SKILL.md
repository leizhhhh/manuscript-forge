---
name: manuscript-forge
description: Journal-ready manuscript and figure workflow for LaTeX papers. Use when Codex needs to set up paper projects, configure data sources, generate or revise plotting scripts, generate LaTeX figure/table scaffolds, fetch or record journal requirements, audit figure/table placement and references, or prepare submission-ready figure assets. Supports script-generated and user-imported data provenance for CSV, Excel, MAT, NPZ, image folders, and external result directories.
---

# Manuscript Forge

## Overview

Use this skill to build an auditable paper figure workflow: configure data sources, connect each figure to scripts and outputs, generate manuscript-ready assets, and check figure/table consistency before submission.

The skill must not invent data, results, citations, device parameters, or experimental settings. Keep raw data read-only. Do not copy private datasets, credentials, model weights, or large result folders into the skill package.

## Workflow

1. Identify the project root and read local instructions such as `AGENTS.md`.
2. Choose or create a project config from `assets/templates/project_config.yaml`.
3. Configure data sources using one of two modes:
   - `script-generated`: run or describe a script that creates derived data.
   - `user-imported`: inspect a user-provided file, folder, or external result directory.
4. Create or update figure specs from `assets/templates/figure_spec.yaml`.
5. Generate or update plotting scripts with `scripts/generate_plot_script.py`.
6. Render generated scripts with `scripts/render_figure.py` so outputs are saved into the project figure directory, not into the skill directory.
7. Generate LaTeX figure/table snippets with `scripts/generate_latex_scaffold.py`; review before inserting them into the manuscript.
8. Audit LaTeX labels, references, figure files, captions, and placement with `scripts/audit_manuscript_figures.py`.
9. Fetch and cache target-journal requirements with `scripts/fetch_journal_requirements.py` before applying venue-specific rules.
10. Install or sync the skill locally with `scripts/install_local_skill.py` when the user wants to use it in Codex.
11. Package the skill for distribution with `scripts/package_skill.py` when the user wants to publish or share it.
12. Run the end-to-end demo with `scripts/run_demo_project.py` before a release.
13. Record commands, paths, checksums, and unresolved validation warnings.

## Data Sources

Start with `scripts/init_data_source.py` when the user wants an easy setup flow. Use `scripts/inspect_data_source.py` when the user has already imported a file or folder and needs Codex to infer structure. Use `scripts/check_data_manifest.py` before plotting or packaging.

For detailed fields, read `references/data_manifest_schema.md`.

### Script-Generated Data

Use this mode when data should be created by running a script. Ask before running expensive, destructive, or long-running commands. Record:

- command and working directory
- script path and checksum
- parameters
- generated outputs
- output checksums when available
- timestamp

Never overwrite existing result files unless the user explicitly approves.

### User-Imported Data

Use this mode when the user points Codex to a CSV, Excel workbook, MAT file, NPZ file, image folder, or result directory. Inspect what can be inspected automatically, then ask only for missing semantic meaning such as what columns represent or which figure uses the source.

Prefer environment variables such as `%PAPER_DATA_ROOT%` or project-relative paths over private absolute paths when writing reusable manifests.

## LaTeX And Plotting

When using venue rules, fetch current official author instructions first and cache the source URL, checked time, raw page, extracted text, and checklist seed. Review the extracted text before turning it into manuscript edits.

Generate LaTeX source conservatively:

- Use the selected journal template.
- Preserve existing manuscript content.
- Add figure/table snippets from figure specs, but do not edit the manuscript automatically.
- Use `booktabs` for generated table scaffolds.
- Compile only when requested or when validation requires it.

Generate plotting scripts conservatively:

- Read inputs from the manifest.
- Read chart choices from the figure spec `plot` block.
- Fail clearly on missing files or mismatched columns.
- Export manuscript-ready PDF by default.
- Save a small run log next to generated outputs.
- Keep raw data read-only.

For planned generation rules, read `references/workflow.md`.

## Validation

Run validation in this order:

```text
python scripts/check_data_manifest.py --manifest paper_data_manifest.yaml
python scripts/generate_plot_script.py --manifest paper_data_manifest.yaml --figure-spec figure_specs/figure01.yaml
python scripts/render_figure.py --manifest paper_data_manifest.yaml --figure-spec figure_specs/figure01.yaml
python scripts/generate_latex_scaffold.py --figure-spec figure_specs/figure01.yaml
python scripts/audit_manuscript_figures.py --manuscript main.tex --specs-dir figure_specs
python scripts/fetch_journal_requirements.py --url <official-author-guidelines-url> --project-config project_config.yaml
python <skill-creator>/scripts/quick_validate.py <path-to-this-skill>
python scripts/install_local_skill.py --dry-run
python scripts/package_skill.py --output-dir <release-output-dir>
python scripts/run_demo_project.py
```

For manuscript checks, audit at least:

- every `\ref{}` has a matching `\label{}`
- every figure/table label is referenced
- referenced figure files exist
- captions are present
- table style matches project rules
- generated artifacts exclude raw data, credentials, large caches, and model weights

## Resources

- `assets/templates/project_config.yaml`: starter project config.
- `assets/templates/data_manifest.yaml`: starter data manifest.
- `assets/templates/figure_spec.yaml`: starter figure spec.
- `assets/templates/journal_requirements.yaml`: starter venue requirement cache/checklist structure.
- `assets/templates/matplotlib_figure.py`: generated Python/Matplotlib script template.
- `references/workflow.md`: workflow details and milestone order.
- `references/data_manifest_schema.md`: manifest fields and examples.
- `scripts/init_data_source.py`: create or update manifest entries.
- `scripts/inspect_data_source.py`: inspect files and folders.
- `scripts/check_data_manifest.py`: validate manifest structure and paths.
- `scripts/generate_plot_script.py`: generate a plotting script from a manifest and figure spec.
- `scripts/render_figure.py`: validate the manifest and run a generated plotting script.
- `scripts/generate_latex_scaffold.py`: generate reviewed LaTeX figure/table snippets.
- `scripts/audit_manuscript_figures.py`: audit LaTeX labels, refs, captions, and figure files.
- `scripts/fetch_journal_requirements.py`: fetch and cache official journal requirements.
- `scripts/install_local_skill.py`: install or sync this skill into the local Codex skills directory.
- `scripts/package_skill.py`: create a distributable zip and sha256 manifest.
- `scripts/run_demo_project.py`: run an end-to-end demo project and release-package smoke test.
