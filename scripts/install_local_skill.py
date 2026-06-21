#!/usr/bin/env python3
"""Install this skill into a local Codex skills directory."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


DEFAULT_ALLOWED_ENTRIES = {
    "SKILL.md",
    "SKILL.zh.md",
    "agents",
    "assets",
    "references",
    "scripts",
}

EXCLUDED_DIRS = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    "__pycache__",
    "generated",
}

EXCLUDED_SUFFIXES = {
    ".pyc",
    ".pyo",
    ".tmp",
}


def default_skills_root() -> Path:
    return Path.home() / ".codex" / "skills"


def default_validator() -> Path:
    return default_skills_root() / ".system" / "skill-creator" / "scripts" / "quick_validate.py"


def skill_root_from_script() -> Path:
    return Path(__file__).resolve().parents[1]


def ensure_safe_source(source: Path) -> None:
    if not source.exists():
        raise SystemExit(f"Source skill does not exist: {source}")
    if not (source / "SKILL.md").exists():
        raise SystemExit(f"Source is not a skill directory; missing SKILL.md: {source}")


def ensure_safe_destination(source: Path, dest_root: Path, skill_name: str) -> Path:
    dest_root = dest_root.resolve()
    destination = (dest_root / skill_name).resolve()
    drive_root = Path(destination.anchor).resolve()
    if destination == drive_root or dest_root == drive_root:
        raise SystemExit(f"Refusing to install into a filesystem root: {destination}")
    if destination == source.resolve():
        raise SystemExit("Refusing to install over the source skill directory")
    try:
        destination.relative_to(source.resolve())
    except ValueError:
        pass
    else:
        raise SystemExit("Refusing to install inside the source skill directory")
    return destination


def should_skip(path: Path) -> bool:
    if any(part in EXCLUDED_DIRS for part in path.parts):
        return True
    return path.suffix.lower() in EXCLUDED_SUFFIXES


def iter_copy_files(source: Path) -> list[Path]:
    files: list[Path] = []
    for entry_name in sorted(DEFAULT_ALLOWED_ENTRIES):
        entry = source / entry_name
        if not entry.exists():
            continue
        if entry.is_file():
            if not should_skip(entry.relative_to(source)):
                files.append(entry)
            continue
        for item in sorted(entry.rglob("*")):
            rel = item.relative_to(source)
            if should_skip(rel):
                continue
            if item.is_file():
                files.append(item)
    return files


def run_validator(validator: Path | None, skill_path: Path, label: str) -> None:
    if validator is None:
        return
    if not validator.exists():
        raise SystemExit(f"Validator not found: {validator}")
    command = [sys.executable, str(validator), str(skill_path)]
    print(f"Validating {label}: {' '.join(command)}")
    completed = subprocess.run(command, text=True, capture_output=True)
    if completed.stdout:
        print(completed.stdout, end="")
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr)
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)


def copy_to_staging(source: Path, staging: Path) -> int:
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    copied = 0
    for item in iter_copy_files(source):
        rel = item.relative_to(source)
        target = staging / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)
        copied += 1
    return copied


def unique_backup_path(destination: Path) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    candidate = destination.with_name(f"{destination.name}.backup-{timestamp}")
    index = 1
    while candidate.exists():
        candidate = destination.with_name(f"{destination.name}.backup-{timestamp}-{index}")
        index += 1
    return candidate


def install(source: Path, destination: Path, replace: bool, dry_run: bool) -> tuple[int, Path | None]:
    files = iter_copy_files(source)
    if dry_run:
        print(f"Would install {len(files)} file(s) to: {destination}")
        for item in files:
            print(item.relative_to(source).as_posix())
        return len(files), None

    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = destination.with_name(f".{destination.name}.tmp-install")
    copied = copy_to_staging(source, staging)

    backup_path: Path | None = None
    if destination.exists():
        if not replace:
            shutil.rmtree(staging)
            raise SystemExit(f"Destination already exists; rerun with --replace to back it up and install: {destination}")
        backup_path = unique_backup_path(destination)
        shutil.move(str(destination), str(backup_path))

    shutil.move(str(staging), str(destination))
    return copied, backup_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=str(skill_root_from_script()), help="Source skill directory")
    parser.add_argument("--dest-root", default=str(default_skills_root()), help="Codex skills root")
    parser.add_argument("--name", help="Installed skill directory name; defaults to source folder name")
    parser.add_argument("--replace", action="store_true", help="Back up and replace an existing installed skill")
    parser.add_argument("--dry-run", action="store_true", help="Show files that would be installed")
    parser.add_argument(
        "--validator",
        default=str(default_validator()),
        help="quick_validate.py path; pass empty string to skip validation",
    )
    args = parser.parse_args()

    source = Path(args.source).resolve()
    ensure_safe_source(source)
    skill_name = args.name or source.name
    destination = ensure_safe_destination(source, Path(args.dest_root), skill_name)
    validator = Path(args.validator).resolve() if args.validator else None

    run_validator(validator, source, "source")
    copied, backup_path = install(source, destination, args.replace, args.dry_run)
    if args.dry_run:
        return 0

    run_validator(validator, destination, "installed skill")
    print(f"Installed {copied} file(s) to: {destination}")
    if backup_path:
        print(f"Previous installation backed up to: {backup_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
