#!/usr/bin/env python3
"""Score a cut with independent reviewers and decide what to fix next.

plan   set who made the cut, what is scored, the weights and the goal
add    record one fresh reviewer's scores for the current cut
show   the rounds so far and the next step

Two reviewers score each cut and the lower total counts. The maker never scores their own work and a reviewer never
returns for a later cut. The loop stops when a round gains too little. Scores are opinions that rank the work; they
do not replace qa.json and never mark a visual or listening check as passed.

Exit codes: 0 goal met, 1 fix the weakest part, 3 waiting for a reviewer, 4 stopped below the goal."""
import argparse
import json
import math
from pathlib import Path
import sys

from studio import digest, inside, read, require, save

# A plain starting point. Set the channel's own parts and weights with --part.
PARTS = {"opening": 25, "clarity": 20, "picture": 20, "pace": 20, "ending": 15}
BOOK = "scores.json"


def store(job, data):
    save(job / BOOK, data)


def plan(a):
    job = a.episode
    parts = {}
    for item in a.part:
        name, _, weight = item.partition("=")
        require(name and weight.isdigit() and int(weight) > 0, "Write each part as name=weight")
        parts[name] = int(weight)
    parts = parts or PARTS
    require(sum(parts.values()) == 100, "The weights must add up to 100")
    caps = {}
    for item in a.cap:
        name, _, top = item.partition("=")
        require(name and 0 <= float(top or -1) <= 10, "Write each cap as fault=highest-total")
        caps[name] = float(top)
    require(0 < a.goal <= 10 and a.min_gain >= 0 and 1 <= a.max_rounds <= 20, "Check the goal, gain and round limit")
    require(a.maker, "Name who made the cut, so they cannot score it")
    old = read(job / BOOK) if (job / BOOK).exists() else None
    require(not old or not old["reviews"], "Reviews exist. The goal and weights stay fixed for this episode version.")
    data = dict(makers=sorted(set(a.maker)), parts=parts, caps=caps, goal=a.goal, min_gain=a.min_gain, max_rounds=a.max_rounds, reviews=[])
    store(job, data)
    return data


def add(a):
    job = a.episode
    data = read(job / BOOK)
    sha = digest(inside(job, a.cut))
    who = a.reviewer.strip().lower()
    require(who and who not in [m.lower() for m in data["makers"]], "The maker never reviews their own work")
    require(who not in [r["reviewer"].lower() for r in data["reviews"]], "Use a fresh reviewer. This one has already scored a cut.")
    rounds = grouped(data)
    if rounds and rounds[-1]["sha256"] != sha:
        require(len(rounds[-1]["reviews"]) >= 2, "The last cut still needs its second reviewer")
        require(sha not in [r["sha256"] for r in rounds], "That is an older cut")
        require(len(rounds) < data["max_rounds"], f"{data['max_rounds']} rounds are done")
    index = read(inside(job, a.frames) / "frames.json")
    require(index["sha256"] == sha, "Those review frames came from a different cut")
    names = {f["frame"] for f in index["frames"]}
    given = read(a.scores)
    require(set(given) <= {"parts", "faults", "summary"} and set(given["parts"]) == set(data["parts"]),
            f"Score exactly these parts: {', '.join(data['parts'])}")
    for name, row in given["parts"].items():
        require(isinstance(row["score"], (int, float)) and math.isfinite(row["score"]) and 0 <= row["score"] <= 10, f"{name}: score from 0 to 10")
        require(str(row.get("why", "")).strip(), f"{name}: say why")
        require(row.get("frame") in names, f"{name}: name a frame that was opened")
        require(row["score"] >= 9 or str(row.get("fix", "")).strip(), f"{name}: below 9 needs one concrete fix")
    hit = given.get("faults", [])
    require(set(hit) <= set(data["caps"]), f"Unknown fault. Known: {', '.join(data['caps']) or 'none'}")
    total = sum(row["score"] * data["parts"][name] for name, row in given["parts"].items()) / 100
    total = min([total] + [data["caps"][f] for f in hit])
    data["reviews"].append(dict(sha256=sha, cut=a.cut, reviewer=a.reviewer.strip(), total=round(total, 2), parts=given["parts"], faults=hit,
                                summary=given.get("summary", "")))
    store(job, data)
    return show(job)


def grouped(data):
    rounds = []
    for review in data["reviews"]:
        if not rounds or rounds[-1]["sha256"] != review["sha256"]:
            rounds.append(dict(sha256=review["sha256"], cut=review["cut"], reviews=[]))
        rounds[-1]["reviews"].append(review)
    return rounds


def standing(job, sha):
    """The lower total for one exact cut, for other tools. None if nobody scored it."""
    path = job / BOOK
    found = [r for r in read(path)["reviews"] if r["sha256"] == sha] if path.is_file() else []
    return dict(score=min(r["total"] for r in found), reviewers=len(found)) if found else None


def show(job):
    data = read(job / BOOK)
    rounds = grouped(data)
    table = [dict(round=n, cut=r["cut"], scores={x["reviewer"]: x["total"] for x in r["reviews"]},
                  counts=min(x["total"] for x in r["reviews"]) if len(r["reviews"]) > 1 else None) for n, r in enumerate(rounds, 1)]
    out = dict(goal=data["goal"], rounds=table, scope="Reviewers' opinions of still frames unless they say otherwise. Sound is not scored.")
    if not rounds or table[-1]["counts"] is None:
        return dict(out, decision="review", next="Have a fresh reviewer who has not seen earlier scores look at this cut.")
    now, last = table[-1]["counts"], rounds[-1]
    low = {name: min(r["parts"][name]["score"] for r in last["reviews"]) for name in data["parts"]}
    faults = sorted({f for r in last["reviews"] for f in r["faults"]})
    weakest = max(low, key=lambda name: ((10 - low[name]) * data["parts"][name], name))  # most points to win back
    fixes = [r["parts"][weakest].get("fix") for r in last["reviews"] if r["parts"][weakest].get("fix")]
    out.update(score=now, weakest=weakest, faults=faults, fixes=fixes)
    if now >= data["goal"]:
        return dict(out, decision="met", next="Goal met. Finish the quality review.")
    gain = round(now - table[-2]["counts"], 2) if len(table) > 1 else None
    if gain is not None and gain < data["min_gain"]:
        return dict(out, gain=gain, decision="stop", next="The last round gained too little. Show the owner the best cut and what limits it.")
    if len(table) >= data["max_rounds"]:
        return dict(out, gain=gain, decision="stop", next="The round limit is reached. Show the owner the best cut and what limits it.")
    first = f"the fault {faults[0]}, then {weakest}" if faults else weakest
    return dict(out, gain=gain, decision="fix", next=f"Fix {first}. Change little else, render a new cut and ask two fresh reviewers.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("episode", type=Path)
    p.add_argument("--maker", action="append", default=[], help="Who made the cut. Repeat for more.")
    p.add_argument("--part", action="append", default=[], metavar="NAME=WEIGHT")
    p.add_argument("--cap", action="append", default=[], metavar="FAULT=HIGHEST", help="A fault that limits the total")
    p.add_argument("--goal", type=float, required=True)
    p.add_argument("--min-gain", type=float, default=0.3)
    p.add_argument("--max-rounds", type=int, default=5)
    p = sub.add_parser("add")
    p.add_argument("episode", type=Path)
    p.add_argument("cut")
    p.add_argument("--reviewer", required=True)
    p.add_argument("--frames", required=True, help="Review folder made by verify.py sheet from this cut")
    p.add_argument("--scores", type=Path, required=True, help="JSON: parts, each with score, why, frame and fix; faults; summary")
    sub.add_parser("show").add_argument("episode", type=Path)
    a = parser.parse_args()
    a.episode = a.episode.resolve()
    require(a.episode.is_dir(), "Supply the episode folder")
    out = plan(a) if a.command == "plan" else add(a) if a.command == "add" else show(a.episode)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    sys.exit({"met": 0, "fix": 1, "review": 3, "stop": 4}.get(out.get("decision"), 0))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, AttributeError, OSError) as error:
        sys.exit(f"Stopped • {error}")
