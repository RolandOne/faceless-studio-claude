#!/usr/bin/env python3
"""Show passages worth reading aloud in one or more plain narration drafts."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re


def words(text):
    return re.findall(r"[^\W_]+(?:['’][^\W_]+)*", text.casefold().replace("’", "'"))


def inspect_script(text):
    text = " ".join(text.split())
    lines = [s for s in re.split(r'(?<=[.!?])\s+|(?<=[.!?]["”])\s+', text) if words(s)]
    if not lines:
        raise ValueError("Provide spoken text")
    lengths = [len(words(line)) for line in lines]
    notes = []
    start = 0
    for i, length in enumerate(lengths + [5]):
        if length > 4:
            if i - start >= 3:
                notes.append({"check": "short sentence run", "sentence": start + 1,
                              "excerpt": " ".join(lines[start:i])})
            start = i + 1
    for i, line in enumerate(lines):
        if re.search(r"\b(?:in this video|have you ever wondered|let['’]s dive in|"
                     r"the best part\?|game.changer\b|without further ado)", line, re.I):
            notes.append({"check": "stock wording", "sentence": i + 1, "excerpt": line})
    return {"words": sum(lengths), "sentence_lengths": lengths, "opening": lines[0],
            "ending": lines[-1], "read_aloud": notes}


def compare(drafts):
    groups = defaultdict(list)
    reports = {}
    for path, text in drafts.items():
        report = reports[path] = inspect_script(text)
        for edge in ("opening", "ending"):
            tokens = words(report[edge])
            # Short sign-offs often keep the first word and swap the last one.
            key = tokens[:1] if edge == "ending" and len(tokens) <= 4 else tokens[:3]
            groups[edge, tuple(key)].append(path)
    shared = [{"check": f"similar {edge}", "examples": {p: reports[p][edge] for p in paths}}
              for (edge, _), paths in groups.items() if len(paths) > 1]
    return {"scripts": reports, "compare_aloud": shared}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scripts", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        result = compare({str(p): p.read_text(encoding="utf-8-sig") for p in args.scripts})
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=False))
