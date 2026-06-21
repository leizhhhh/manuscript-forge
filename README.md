# Manuscript Forge

Manuscript Forge is a Codex skill for building a reproducible data-to-figure-to-LaTeX manuscript workflow.

It helps an agent configure data sources, generate or revise plotting scripts, create LaTeX figure/table snippets, cache journal requirements, audit manuscript figure references, and package the skill for sharing.

## What It Does

- Configure data sources from script-generated outputs or user-imported files.
- Inspect CSV, Excel, MAT, NPZ, image folders, and external result directories.
- Generate plotting scripts from a data manifest and figure specification.
- Render manuscript-ready PDF figures with small run logs.
- Generate conservative LaTeX figure and table snippets.
- Fetch and cache target-journal requirements from official author guideline pages.
- Audit LaTeX labels, references, captions, figure files, and table conventions.
- Install the skill into a local Codex skills directory.
- Package the skill into a distributable zip with a SHA256 manifest.

## Repository Layout

```text
SKILL.md
SKILL.zh.md
agents/
assets/
references/
scripts/
```

`SKILL.md` is the Codex-facing skill entrypoint. `SKILL.zh.md` is a Chinese-readable guide for users and maintainers.

## Installation

Clone this repository, then install the skill into your local Codex skills directory:

```bash
python scripts/install_local_skill.py
```

If a previous installation already exists:

```bash
python scripts/install_local_skill.py --replace
```

You can preview what would be copied:

```bash
python scripts/install_local_skill.py --dry-run
```

## Quick Validation

Run the bundled demo before publishing or after making changes:

```bash
python scripts/run_demo_project.py
```

If you have the Codex skill creator validator installed, run:

```bash
python ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py .
```

On Windows, the validator is commonly located at:

```powershell
python $env:USERPROFILE\.codex\skills\.system\skill-creator\scripts\quick_validate.py .
```

## Typical Workflow

1. Initialize or inspect a data source with `scripts/init_data_source.py` or `scripts/inspect_data_source.py`.
2. Validate the manifest with `scripts/check_data_manifest.py`.
3. Create a figure specification from `assets/templates/figure_spec.yaml`.
4. Generate a plotting script with `scripts/generate_plot_script.py`.
5. Render the figure with `scripts/render_figure.py`.
6. Generate LaTeX snippets with `scripts/generate_latex_scaffold.py`.
7. Audit manuscript figure/table references with `scripts/audit_manuscript_figures.py`.
8. Package the skill with `scripts/package_skill.py`.

## Safety Notes

This skill is designed to keep private research data out of the skill package.

Do not publish:

- raw datasets
- private experiment folders
- credentials, cookies, tokens, API keys, or `.env` files
- model weights, checkpoints, ONNX files, TensorRT engines, or large generated outputs
- manuscript drafts or figures that are not intended for public release

Prefer project-relative paths or environment variables such as `%PAPER_DATA_ROOT%` in reusable manifests.

## License

MIT License. See `LICENSE`.
