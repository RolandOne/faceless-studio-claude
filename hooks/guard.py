#!/usr/bin/env python3
"""PreToolUse guard. Denies direct edits to Faceless Studio ledger files inside a workspace.

Ledgers record owner approvals, release receipts, costs and asset rights. They must be written
by studio.py, verify.py and clip.py so that a decision cannot be invented by editing a file.
Everything else is allowed. Any error allows the edit: this guard never blocks unrelated work."""
import json
from pathlib import Path
import sys

LEDGERS = {"decisions.json", "calendar.json", "costs.json", "backlog.json", "assets.json",
           "state.json", "qa.json", "clips.json", ".studio-root", "pilot.json", "auto.json",
           "scores.json", "arena.json"}


def in_workspace(path):
    return any((parent / ".studio-root").is_file() for parent in path.parents)


def main():
    try:
        event = json.load(sys.stdin)
        target = (event.get("tool_input") or {}).get("file_path") or (event.get("tool_input") or {}).get("notebook_path")
        if not target:
            return
        path = Path(target).expanduser()
        if not path.is_absolute():
            path = Path(event.get("cwd") or ".") / path
        path = path.resolve()
        report = path.parent.name == "astra" and path.suffix == ".json"
        if (path.name in LEDGERS or report) and (in_workspace(path) or path.name == ".studio-root"):
            if path.name == ".studio-root" and not path.exists() and not in_workspace(path):
                reason = "Create a workspace with studio.py init, not by writing the marker file."
            else:
                reason = (f"{path.name} is a Faceless Studio ledger. Record this with the studio tools "
                          "(studio.py decide, asset, cost, progress, record; verify.py qa judge, astra.py) so the "
                          "owner's decisions stay verifiable.")
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                     "permissionDecision": "deny",
                                                     "permissionDecisionReason": reason}}))
    except Exception:
        return


if __name__ == "__main__":
    main()
