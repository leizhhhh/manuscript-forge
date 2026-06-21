# Manuscript Forge Workflow

## Minimal Start

1. Copy `assets/templates/project_config.yaml` into the paper project.
2. Run `scripts/init_data_source.py` for each data source.
3. Create one figure spec from `assets/templates/figure_spec.yaml`.
4. Generate a plotting script from the manifest and figure spec.
5. Run the generated plotting script through the render helper.
6. Export figures into the project figure directory.
7. Generate a LaTeX figure/table snippet and review it before insertion.
8. Fetch/cache target-journal requirements from an official source URL.
9. Audit manuscript references, labels, captions, and file existence.
10. Install or sync the skill into the local Codex skills directory when ready to use it.
11. Package the skill as a distributable zip when ready to share it.
12. Run the end-to-end demo before publishing a release.

```text
python <skill>/scripts/generate_plot_script.py --manifest paper_data_manifest.yaml --figure-spec figure_specs/figure01.yaml
python <skill>/scripts/render_figure.py --manifest paper_data_manifest.yaml --figure-spec figure_specs/figure01.yaml
python <skill>/scripts/generate_latex_scaffold.py --figure-spec figure_specs/figure01.yaml
python <skill>/scripts/fetch_journal_requirements.py --url <official-author-guidelines-url> --project-config project_config.yaml
python <skill>/scripts/audit_manuscript_figures.py --manuscript main.tex --specs-dir figure_specs
python <skill>/scripts/install_local_skill.py --dry-run
python <skill>/scripts/package_skill.py --output-dir <release-output-dir>
python <skill>/scripts/run_demo_project.py
```

## Data Entry Modes

Use `script-generated` for derived files produced by a command. Record the generator command, script, parameters, outputs, and checksums.

Use `user-imported` for files or folders supplied by the user. Inspect the structure, infer columns or variables, and ask the user only for semantic details that cannot be inferred.

## Plot Script Generation

For tabular sources, put the plotting choices in the figure spec:

```yaml
plot:
  source: "example_source"
  type: "line"
  x: "snr"
  y: "cee_px"
  group: "method"
  xlabel: "Input PSNR (dB)"
  ylabel: "CEE (px)"
```

The generator writes a Python script at `script.path`. The render helper then runs the generated script, saves `outputs.manuscript_pdf`, and writes a small `.runlog.json` next to the output. The generated script currently renders CSV, TSV, and Excel tabular sources; other formats should first be converted by a recorded `script-generated` source or handled by a figure-specific script.

## LaTeX Snippets And Audit

The LaTeX scaffold generator writes a standalone snippet under `latex.snippet_path` or `generated/latex/<id>.tex`. It does not modify the manuscript directly. Review the snippet, then insert it into the manuscript by hand or through a separate, project-aware edit.

For figures, the snippet uses `outputs.manuscript_pdf` as the `\includegraphics` target. For tables, the snippet uses a `booktabs` skeleton from `table.columns` and `table.rows`.

The manuscript audit checks:

- references whose labels are missing
- figure/table labels that are never referenced
- first references that appear after the float label
- missing captions in figure/table floats
- missing files referenced by `\includegraphics`
- configured figure-spec outputs that do not exist

## Journal Requirement Cache

Use `fetch_journal_requirements.py` with an official author-guidelines or template URL. The script writes:

- `raw.html` or `raw.txt`
- `extracted_text.md`
- `checklist_seed.md`
- `metadata.json`

When `--project-config` is provided, the script updates the `journal` block with the source URL, checked time, cache directory, metadata path, extracted text path, and checklist seed path. Treat the checklist seed as review material, not final rules; the user or agent should inspect the extracted text before editing the manuscript.

## Local Installation

Use `install_local_skill.py` to sync the checked skill source into a Codex skills directory. Run it first with `--dry-run`; then run with `--replace` when the destination should be backed up and replaced.

```text
python <skill>/scripts/install_local_skill.py --dry-run
python <skill>/scripts/install_local_skill.py --replace
```

The installer validates the source and installed copy with `quick_validate.py`, copies only `SKILL.md`, `agents`, `assets`, `references`, and `scripts`, and excludes cache directories such as `__pycache__`.

## Distribution Package

Use `package_skill.py` to create a zip that can be shared with another Codex user. The package contains a top-level skill folder, an internal `release_manifest.json`, and an external `<zip>.manifest.json` with file hashes and the zip SHA256.

```text
python <skill>/scripts/package_skill.py --output-dir <release-output-dir> --version 0.1.0
```

Do not commit generated release zips unless the user explicitly asks. For normal development, write release artifacts outside the repository or into an ignored release directory.

## End-To-End Demo

Use `run_demo_project.py` as a release smoke test. It creates a temporary paper project, imports demo CSV data, validates the manifest, generates and renders a figure, creates a LaTeX snippet, writes a minimal manuscript, caches demo journal requirements, audits the manuscript, and generates a release zip.

```text
python <skill>/scripts/run_demo_project.py
```

The demo writes its outputs to a unique temporary directory by default and prints a `demo_summary.json` path at the end. Do not commit demo outputs unless the user explicitly asks.

## Publishing Boundary

The skill package may include templates, schema references, and utility scripts. It must not include raw datasets, private experiment folders, credentials, cookies, API keys, model weights, TensorRT engines, or bulky generated outputs.

## Milestone Order

1. Skill skeleton and UI metadata.
2. Data manifest setup and validation.
3. Figure spec, plotting script generation, and render helper.
4. LaTeX figure/table scaffolding and manuscript audit.
5. Journal requirement fetch/cache.
6. Full manuscript and submission package audit.
