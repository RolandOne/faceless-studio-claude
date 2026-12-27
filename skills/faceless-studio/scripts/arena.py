#!/usr/bin/env python3
"""Rank channel or video ideas by short test clips, then hold the best against real rivals.

init     start an arena with its rules
idea     add an idea and its test clip          rival   add a published rival by link (nothing is downloaded)
score    one judge's scores for one clip        duel    one judge's pick between two entrants
rank     the table so far

Makers never judge their own clips. A rank says which clips the judges preferred, not what viewers will watch."""
import argparse
import json
from pathlib import Path
import statistics
import sys

from clip import info
from studio import digest, require, save, slug

ASKS = {"first-second": "Would the first second stop someone scrolling?", "look": "Is the picture strong and clean?",
        "ending": "Does it pay off or loop well?", "original": "Does it look like its own thing?",
        "repeatable": "Could this be made many times at this quality?"}


def load(folder):
    path = folder / "arena.json"
    require(path.is_file(), "Run init first")
    return json.loads(path.read_text(encoding="utf8"))


def entrant(data, name):
    require(name in data["entrants"], f"No entrant called {name}")
    return data["entrants"][name]


def judge_ok(data, judge, *names):
    judge = judge.strip()
    require(judge, "Name the judge")
    for name in names:
        require(judge.lower() != (data["entrants"][name].get("maker") or "").lower(), f"{judge} made {name} and cannot judge it")
    return judge


def unchanged(folder, row):
    if row["kind"] == "idea":
        require(digest(folder / row["clip"]) == row["sha256"], "The clip changed after it was entered")


def rank(data):
    rows = []
    for name, e in data["entrants"].items():
        means = [statistics.mean(s["scores"].values()) for s in e["scores"]]
        duels = [d for d in data["duels"] if name in (d["one"], d["two"])]
        won = sum(d["winner"] == name for d in duels)
        rows.append(dict(name=name, title=e["title"], kind=e["kind"], judges=len(means), score=round(statistics.median(means), 2) if means else None,
                         spread=round(max(means) - min(means), 2) if means else None, duels=len(duels), won=won,
                         against_rivals={"won": sum(d["winner"] == name for d in duels if rival(data, d, name)),
                                         "of": sum(rival(data, d, name) for d in duels)} if e["kind"] == "idea" else None))
    ideas = sorted((r for r in rows if r["kind"] == "idea"),
                   key=lambda r: (-(r["score"] if r["score"] is not None else -1), -(r["won"] / r["duels"] if r["duels"] else 0), r["name"]))
    short = [r["name"] for r in ideas if r["judges"] < data["judges"]]
    return dict(ideas=ideas, rivals=[r for r in rows if r["kind"] == "rival"], needs_judges=short,
                verdict="incomplete" if short or not ideas else "ranked",
                next=f"Get {data['judges']} judges for every clip before ranking" if short else
                     "Duel the top five against each other, then against rivals. Publish a small test before choosing a channel.",
                scope="Judges' opinions of short clips. Only real viewers can show demand.")


def rival(data, duel, name):
    other = duel["two"] if duel["one"] == name else duel["one"]
    return data["entrants"][other]["kind"] == "rival"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name, *keys):
        p = sub.add_parser(name)
        p.add_argument("folder", type=Path)
        for key in keys:
            p.add_argument(key)
        return p
    p = command("init")
    p.add_argument("--judges", type=int, default=3, help="Judges needed for each clip")
    p.add_argument("--max-seconds", type=float, default=10)
    p = command("idea", "name", "title", "clip")
    p.add_argument("--maker", required=True)
    p = command("rival", "name", "title", "link")
    p.add_argument("--for", dest="idea", required=True, help="The idea it competes with")
    p.add_argument("--note", default="", help="Size of the channel, views and date seen")
    p = command("score", "name")
    p.add_argument("--judge", required=True)
    p.add_argument("--part", action="append", required=True, metavar="NAME=0-10")
    p.add_argument("--why", required=True)
    p = command("duel", "one", "two")
    p.add_argument("--judge", required=True)
    p.add_argument("--winner", required=True)
    p.add_argument("--why", required=True)
    command("rank")
    a = parser.parse_args()
    folder = a.folder.expanduser().resolve()
    if a.command == "init":
        require(1 <= a.judges <= 9 and 1 <= a.max_seconds <= 60, "Choose 1 to 9 judges and clips up to 60 seconds")
        require(not (folder / "arena.json").exists(), "This arena already exists")
        folder.mkdir(parents=True, exist_ok=True)
        data = dict(judges=a.judges, max_seconds=a.max_seconds, parts=ASKS, entrants={}, duels=[])
        save(folder / "arena.json", data)
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return
    data = load(folder)
    if a.command in ("idea", "rival"):
        name = slug(a.name)
        require(name not in data["entrants"], f"{name} is already entered")
        row = dict(title=a.title, kind=a.command, scores=[])
        if a.command == "idea":
            clip = folder / a.clip
            require(not Path(a.clip).is_absolute() and clip.resolve() == clip and folder in clip.parents, "Put the clip inside the arena folder")
            row.update(clip=a.clip, sha256=digest(clip), maker=a.maker.strip(), seconds=round(info(clip)["seconds"], 2))
            require(row["maker"], "Name the maker")
            require(row["seconds"] <= data["max_seconds"] + 0.1, f"Keep test clips to {data['max_seconds']:g} seconds")
            require(row["sha256"] not in [e.get("sha256") for e in data["entrants"].values()], "That clip is already entered")
        else:
            require(a.link.startswith("https://"), "Give the rival's public link")
            require(entrant(data, a.idea)["kind"] == "idea", "A rival competes with an idea")
            row.update(link=a.link, against=a.idea, note=a.note)
        data["entrants"][name] = row
    elif a.command == "score":
        e = entrant(data, a.name)
        judge = judge_ok(data, a.judge, a.name)
        unchanged(folder, e)
        require(a.why.strip(), "Say why")
        require(judge.lower() not in [s["judge"].lower() for s in e["scores"]], "This judge already scored it")
        given = {k: float(v) for k, _, v in (item.partition("=") for item in a.part)}
        require(set(given) == set(data["parts"]) and all(0 <= v <= 10 for v in given.values()),
                f"Score each from 0 to 10: {', '.join(data['parts'])}")
        e["scores"].append(dict(judge=judge, scores=given, why=a.why))
    elif a.command == "duel":
        require(a.one != a.two and a.winner in (a.one, a.two), "Name two entrants and one of them as the winner")
        judge = judge_ok(data, a.judge, a.one, a.two) if entrant(data, a.one) and entrant(data, a.two) else None
        for name in (a.one, a.two):
            unchanged(folder, data["entrants"][name])
        require(a.why.strip(), "Say why")
        require(not any(d["judge"].lower() == judge.lower() and {d["one"], d["two"]} == {a.one, a.two} for d in data["duels"]),
                "This judge already picked between these two")
        data["duels"].append(dict(one=a.one, two=a.two, winner=a.winner, judge=judge, why=a.why))
    if a.command != "rank":
        save(folder / "arena.json", data)
    print(json.dumps(rank(data), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError) as error:
        sys.exit(f"Stopped • {error}")
