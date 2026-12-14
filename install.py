#!/usr/bin/env python3
"""Install Faceless Studio's skills and subagents into one project's .claude folder.

This gives the bare /faceless-studio command in that project. Links by default, so updates
to this checkout apply at once; --copy makes an independent copy. Nothing is overwritten and
nothing outside the chosen project is touched. For all projects at once, use the plugin
instead (see README)."""
import argparse
import os
from pathlib import Path
import shutil
import sys

REPO = Path(__file__).resolve().parent


def items():
    skills = sorted(p.parent for p in (REPO / "skills").glob("*/SKILL.md"))
    agents = sorted((REPO / "agents").glob("*.md"))
    if not skills:
        sys.exit("No skills found beside install.py.")
    return skills, agents


def plan(project):
    skills, agents = items()
    base = project.resolve() / ".claude"
    pairs = [(s, base / "skills" / s.name) for s in skills] + [(a, base / "agents" / a.name) for a in agents]
    return base, pairs


def install(project, copy):
    base, pairs = plan(project)
    todo = []
    for source, target in pairs:
        if target.is_symlink() and target.resolve() == source.resolve():
            continue
        if target.exists() or target.is_symlink():
            sys.exit(f"Already occupied, no changes made: {target}")
        todo.append((source, target))
    for source, target in todo:
        target.parent.mkdir(parents=True, exist_ok=True)
        if copy:
            if source.is_dir():
                shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
            else:
                shutil.copyfile(source, target)
        else:
            target.symlink_to(os.path.relpath(source, target.parent), target_is_directory=source.is_dir())
    for source, target in pairs:
        if not target.exists():
            sys.exit(f"Install check failed for {target}")
    skills = sum(1 for s, _ in pairs if s.is_dir())
    print(f"{len(todo)} added, {len(pairs)} present in {base} ({skills} skills, {len(pairs) - skills} subagents, "
          f"{'copied' if copy else 'linked'}).")
    print("Start a new Claude Code session in that project and type /faceless-studio.")
    if not copy:
        print(f"Keep this checkout in place: {REPO}")


def uninstall(project):
    base, pairs = plan(project)
    removed = 0
    for source, target in pairs:
        if target.is_symlink() and target.resolve() == source.resolve():
            target.unlink()
            removed += 1
    print(f"{removed} links removed from {base}. Copied installs and your workspace data are left alone.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path, help="Existing project folder to install into")
    parser.add_argument("--copy", action="store_true", help="Copy files instead of linking")
    parser.add_argument("--uninstall", action="store_true", help="Remove links made by this installer")
    a = parser.parse_args()
    project = a.project.expanduser()
    if not project.is_dir():
        sys.exit("Choose an existing project folder.")
    if project.resolve() == Path.home().resolve():
        sys.exit("That is your home folder, which would install for every project. "
                 "Use the plugin install in the README for that.")
    uninstall(project) if a.uninstall else install(project, a.copy)


if __name__ == "__main__":
    main()
