# AGENTS.md

## Project Rules

- Treat this repository as the public source for the `manuscript-forge` Codex skill.
- Keep `SKILL.md` as the canonical Codex-facing skill entrypoint.
- Keep `SKILL.zh.md` as the Chinese-readable companion guide.
- Do not commit private datasets, manuscripts, credentials, tokens, model weights, generated figures, release zips, or large outputs.
- Keep raw research data outside this repository.
- Prefer small, reviewable changes.

## Repository Workflow

1. Check `git status --short` before editing.
2. Read the relevant skill file, script, reference, or template before changing it.
3. Make the smallest change that satisfies the task.
4. Run relevant validation.
5. Review `git diff --stat` and `git diff`.
6. Commit one logical change at a time.

## Validation

Use the smallest relevant checks first:

```text
python -m py_compile scripts/*.py
python scripts/run_demo_project.py
python scripts/install_local_skill.py --dry-run
python scripts/package_skill.py --output-dir <temp-dir>
```

If the Codex skill creator validator is installed, also run:

```text
python <skill-creator>/scripts/quick_validate.py .
```

## Publishing

- Publish from a clean working tree.
- Do not force-push unless explicitly requested.
- Do not include local demo outputs, release zips, or generated package manifests in commits unless the release process explicitly requires them.
