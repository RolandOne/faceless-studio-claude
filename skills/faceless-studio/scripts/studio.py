#!/usr/bin/env python3
"""Local studio ledger for macOS/Linux. Never logs in, uploads or posts."""
import argparse
import contextlib
import csv
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import platform as machine
import re
import shutil
import statistics
import subprocess
import sys
import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ASSETS = Path(__file__).resolve().parents[1] / "assets"
UTC = dt.timezone.utc
MARK = ".studio-root"
RIGHTS = ("original", "owned", "licensed", "permitted", "public-domain")
STAGES = ("brief", "facts", "script", "voice", "storyboard", "assets", "visuals", "edit",
          "sound", "captions", "thumbnail", "qa", "delivered")
# A stage may start only after the owner's recorded decisions on these items for this episode.
GATES = {stage: ("script", "voice") for stage in STAGES[4:]}
GATES["voice"] = ("script",)
# What each platform's own upload page accepted when last seen (2026-12). A channel can correct these in
# profile.json under upload_limits. min_minutes and max_days are how far ahead a post can be scheduled.
UPLOAD_LIMITS = {"facebook": dict(min_minutes=20, max_days=29)}
AUTO_DAYS = 31  # the longest one full-auto approval may run before the owner is asked again


def require(ok, explanation):
    if not ok:
        raise ValueError(explanation)


def slug(s):
    require(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", s), "Use a lowercase slug")
    return s


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def save(p, value):
    temp = p.with_suffix(".tmp")
    with temp.open("x", encoding="utf8") as out:
        json.dump(value, out, indent=2, ensure_ascii=False)
        out.write("\n")
    temp.replace(p)


def digest(path):
    require(path.is_file() and path.resolve() == path and path.stat().st_size, f"Missing or unsafe file {path}")
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def inside(base, name):
    """Resolve an owner-supplied relative path that must stay inside base."""
    require(isinstance(name, str) and name.strip() and not Path(name).is_absolute()
            and ".." not in Path(name).parts, "Use a path relative to the channel or episode")
    path = base / name
    require(path.resolve() == path, f"Linked or unsafe path: {name}")
    return path


def ledger(path, default):
    return read(path) if path.exists() else default


def track(ch, job, form):
    """Add the stage tracker and rights ledger to an episode folder. Existing files are kept."""
    added = []
    for part in ("scratch", "assets"):
        if not (job/part).exists():
            (job/part).mkdir()
            added.append(part + "/")
    base = re.fullmatch(r"(.+)-v\d+", job.name)
    for name, value in (("state.json", dict(channel=ch.name, episode=job.name, name=base[1] if base else job.name,
                                            created=dt.datetime.now(UTC).isoformat(), format=form, stages={}, history=[])),
                        ("assets.json", {})):
        if not (job/name).exists():
            save(job/name, value)
            added.append(name)
    return added


def versions(ch, name):
    found = []
    for p in (ch / "episodes").glob(f"{name}-v*"):
        tail = p.name[len(name) + 2:]
        if p.is_dir() and tail.isdigit():
            found.append(int(tail))
    return sorted(found)


def decision(ch, kind, episode):
    """Latest owner decision for this item. An episode falls back to a channel-wide delegation."""
    entries = ledger(ch / "decisions.json", [])
    for scope in ((episode, None) if episode else (None,)):
        for entry in reversed(entries):
            if entry["kind"] == kind and entry.get("episode") == scope:
                if scope is None and episode and entry["answer"] not in ("delegate", "revoke"):
                    continue
                return entry
    return None


def gate(ch, kind, episode=None):
    entry = decision(ch, kind, episode)
    require(entry, f"No recorded owner decision for {kind}. Ask the owner, then record the answer.")
    if entry["answer"] == "delegate":
        return dict(kind=kind, passed="delegated", evidence=entry["evidence"])
    require(entry["answer"] == "approve", f"Latest {kind} decision is {entry['answer']}, not approve")
    base = ch / "episodes" / entry["episode"] if entry.get("episode") else ch
    for name, old in entry["files"].items():
        path = base / name
        require(path.is_file() and digest(path) == old,
                f"{name} changed after the {kind} approval. Show the new version and ask again.")
    return dict(kind=kind, passed="approved", evidence=entry["evidence"], files=sorted(entry["files"]))


def rights(job):
    """Compare every file under the episode's assets directory with its rights record."""
    records = ledger(job / "assets.json", {})
    report = dict(recorded=len(records), missing=[], unresolved=[], changed=[])
    store = job / "assets"
    seen = set()
    for path in sorted(store.rglob("*")) if store.is_dir() else []:
        if path.is_file() and path.name != ".DS_Store":
            seen.add(path.relative_to(job).as_posix())
    for name in sorted(seen | set(records)):
        item = records.get(name)
        path = job / name
        if not item:
            report["missing"].append(name)
        elif not path.is_file() or path.is_symlink() or digest(path) != item["sha256"]:
            report["changed"].append(name)
        elif item["rights"] not in RIGHTS or not item["evidence"].strip():
            report["unresolved"].append(name)
    report["ok"] = not (report["missing"] or report["unresolved"] or report["changed"])
    return report


@contextlib.contextmanager
def locked(root):
    """One writer at a time in a workspace."""
    with (root/".studio.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def charge(ch, amount, currency, item, evidence, episode=None):
    """Record a cost. Anything above zero must fit inside the owner's approved limit."""
    require(math.isfinite(amount) and amount>=0 and currency.strip() and item.strip() and evidence.strip(), "Invalid cost record")
    costs = ledger(ch/"costs.json", [])
    if amount > 0:
        entry = decision(ch,"spend",episode) or decision(ch,"spend",None)
        require(entry and entry["answer"]=="approve" and entry.get("limit") is not None,
                "No approved spending limit. Ask the owner before any paid step.")
        used = sum(c["amount"] for c in costs if c["time"]>=entry["time"] and c["currency"]==currency)
        require(used+amount<=entry["limit"]+1e-9, f"Over the approved limit of {entry['limit']} {currency}. Ask again.")
    costs.append(dict(amount=amount,currency=currency,item=item,evidence=evidence,episode=episode,
                      time=dt.datetime.now(UTC).isoformat()))
    save(ch/"costs.json", costs)
    return costs


def measurement(slot, platform, hours, views, viewed=None, subs=None, saves=None, shares=None):
    """One reading of a live post, in the form every report uses."""
    require(slot.get("posts",{}).get(platform,{}).get("state")=="live","Only measure a confirmed live post")
    require(views>=0 and hours>0 and math.isfinite(hours),"Invalid age or views")
    require(viewed is None or (math.isfinite(viewed) and viewed>=0),"Invalid percentage")
    row = dict(platform=platform,age_hours=hours,views=views,average_viewed_pct=viewed,
               recorded=dt.datetime.now(UTC).isoformat(),episode=slot["episode"])
    for key,count in (("subs",subs),("saves",saves),("shares",shares)):
        require(key=="subs" or count is None or count>=0,f"Invalid {key} count")
        row["net_subscribers" if key=="subs" else key] = count
        row[key+"_per_1000"] = round(1000*count/views,3) if views and count is not None else None
    return row


def import_metrics(slots, path):
    """Read a CSV of numbers. Every row must be valid or nothing is kept. Known readings are skipped."""
    require(path.is_file(), "No such CSV file")
    with path.open(encoding="utf-8-sig", newline="") as f:
        table = csv.DictReader(f)
        need, extra = {"day","platform","hours","views"}, {"viewed","subs","saves","shares"}
        head = set(table.fieldnames or [])
        require(need <= head <= need|extra, f"Use the columns {', '.join(sorted(need))} and optionally {', '.join(sorted(extra))}")
        rows = list(table)
    added, skipped = [], 0
    for n,row in enumerate(rows,2):
        try:
            cell = {k:(v or "").strip() for k,v in row.items() if k}
            require(cell["day"] in slots, f"No slot on {cell['day']}")
            slot = slots[cell["day"]]
            count = {k:int(cell[k]) if cell.get(k) else None for k in ("subs","saves","shares")}
            new = measurement(slot,cell["platform"],float(cell["hours"]),int(cell["views"]),
                              float(cell["viewed"]) if cell.get("viewed") else None,**count)
        except (ValueError, KeyError) as exc:
            raise ValueError(f"Line {n}: {exc}. Nothing was imported.") from None
        old = slot.setdefault("metrics",[])
        if any(all(m.get(k)==new[k] for k in ("platform","age_hours","episode")) for m in old):
            skipped += 1
            continue
        old.append(new)
        added.append(dict(day=cell["day"],platform=new["platform"],age_hours=new["age_hours"],views=new["views"]))
    return added, skipped


def window(profile, platform, at, now):
    """Refuse a time the platform's own scheduler will not take, before anything is uploaded."""
    rule = {**UPLOAD_LIMITS.get(platform,{}), **(profile.get("upload_limits") or {}).get(platform,{})}
    ahead = at-now
    if rule.get("min_minutes"):
        require(ahead>=dt.timedelta(minutes=rule["min_minutes"]),
                f"{platform} needs at least {rule['min_minutes']} minutes. Move the slot.")
    if rule.get("max_days"):
        opens = at-dt.timedelta(days=rule["max_days"])
        require(now>=opens, f"{platform} accepts dates up to {rule['max_days']} days ahead. This one opens {opens.isoformat()}.")


def upload_copy(job, master):
    """A smaller copy made by publish.py, only while both files are exactly as recorded."""
    book = job/"upload/copy.json"
    if not book.is_file():
        return None
    made = read(book)
    path = inside(job, made["file"])
    ok = made["master_sha256"]==master and path.is_file() and digest(path)==made["sha256"]
    return str(path) if ok else None


def same_words(text):
    return " ".join(text.split())


def tree_bytes(path):
    return sum(p.lstat().st_size for p in path.rglob("*") if p.is_file() and not p.is_symlink()) if path.is_dir() else 0


def clock(day, profile):
    zone = ZoneInfo(profile["timezone"])
    local = dt.datetime.combine(dt.date.fromisoformat(day), dt.time.fromisoformat(profile["local_time"]))
    stamp = local.replace(tzinfo=zone)
    require(stamp.utcoffset() == stamp.replace(fold=1).utcoffset(), "Ambiguous or nonexistent local time")
    return stamp.isoformat()


def package(ch, job, day):
    """Bind the actual channel, route, style, files, accounts and time into a single approval."""
    profile = read(ch / "profile.json")
    require(profile.get("style_version") and digest(ch/"STYLE.md")!=digest(ASSETS/"STYLE.md"),
            "Save the owner’s chosen style and version before staging")
    detail = read(job / "release.json")
    targets = detail["destinations"]
    require(isinstance(targets, dict) and targets, "Specify at least one destination")
    for platform, meta in targets.items():
        slug(platform)
        require(isinstance(meta, dict) and all(isinstance(meta.get(k),str) and meta[k].strip()
                for k in ("account_id", "title", "caption", "visibility")), "Incomplete destination metadata")
        require(meta["account_id"] == profile["platforms"].get(platform), "Wrong account for this profile")
    files = ["master.mp4", "review.md", "release.json"]
    if "cover" in detail:
        require(detail["cover"] in ("cover.png", "cover.jpg"), "Use cover.png or cover.jpg")
        files.append(detail["cover"])
    data = dict(channel=ch.name, episode=job.name, day=day, at=clock(day,profile),
                profile=digest(ch/"profile.json"), style=digest(ch/"STYLE.md"),
                files={name:digest(job/name) for name in files},
                accounts={k:v["account_id"] for k,v in targets.items()})
    data["fingerprint"] = hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
    return data


def checked(ch, job, slot, approved=True):
    require(slot["state"] == ("approved" if approved else "review"), "Slot has no matching decision")
    require(package(ch,job,slot["day"]) == slot["package"], "Files, style, account or time changed. Hold and restage.")
    require(not (job/"BUSY").exists(), "Build active")


def clean(ch, job, slot, apply):
    checked(ch,job,slot)
    work = job/"scratch"
    require(not (job/"KEEP_BUILD").exists(), "Build protected")
    require(work.resolve()==work, "Unsafe scratch directory")
    cutoff = slot["staged_ns"]
    targets = []
    for p in work.rglob("*"):
        rel = p.relative_to(work).as_posix()
        if not re.fullmatch(r"(?:frames/(?:[\w-]+/)*f\d+\.png|judge\d+/[\w-]+\.(?:jpg|png)|pre-fix\d+\.mp4)",rel):
            continue
        s = p.lstat()
        require(p.resolve()==p and p.is_file() and s.st_nlink==1, "Linked or invalid scratch file")
        require(s.st_mtime_ns <= cutoff, "New work detected")
        targets.append((p,s))
    free = shutil.disk_usage(ch).free
    if apply and targets:
        checked(ch,job,slot)
        for p,s in targets:
            require(not any((job/k).exists() for k in ("BUSY","KEEP_BUILD")), "Cleanup paused")
            t=p.lstat()
            require(p.resolve()==p and (s.st_ino,s.st_mtime_ns,s.st_size,s.st_nlink)==
                    (t.st_ino,t.st_mtime_ns,t.st_size,t.st_nlink), "File changed")
            p.unlink()
    return dict(applied=apply,files=len(targets),bytes=sum(s.st_size for _,s in targets),
                free_before=free,free_after=shutil.disk_usage(ch).free)


def grant(ch, now):
    """The channel's current full-auto approval, or None. It ends by itself at the end of its last day."""
    book = ledger(ch/"auto.json", [])
    if not book or book[-1].get("stopped"):
        return None
    last = book[-1]
    return dict(last, number=len(book)) if now < dt.datetime.fromisoformat(last["ends"]) else None


def auto_slots(slots, number):
    return {d:s for d,s in slots.items() if s.get("approval",{}).get("grant")==number}


def auto_ready(ch, job, slot, slots, now):
    """Everything that stands in for the owner's look at one cut. Any doubt leaves the slot empty."""
    from score import standing
    g = grant(ch, now)
    require(g, "No running full-auto approval. Ask the owner.")
    require(slot["day"]<=g["until"], f"The full-auto approval ends on {g['until']}")
    for platform,account in slot["package"]["accounts"].items():
        require(g["accounts"].get(platform)==account, f"{platform} is outside the full-auto approval")
    mine = auto_slots(slots, g["number"])
    for day,other in mine.items():
        for platform,post in other["posts"].items():
            require(post["state"]!="uploading" and post.get("confirmed") is not False,
                    f"Check {platform} on {day} first. Its last upload was not confirmed.")
    require(len([s for s in mine.values() if s is not slot and s["state"]=="approved"])<g["max_posts"], f"All {g['max_posts']} approved posts are used")
    master = slot["package"]["files"]["master.mp4"]
    require((job/"qa.json").is_file(), "Finish the quality review first")
    qa = read(job/"qa.json")
    open_items = [k for k,v in qa["items"].items() if v["status"]!="pass"]
    require(qa["sha256"]==master and not open_items, f"The quality review of this cut is not a full pass: {open_items[:4]}")
    require(rights(job)["ok"], "Resolve the asset rights ledger first")
    seen = standing(job, master)
    require(seen and seen["reviewers"]>=2, "Two fresh reviewers must score this exact cut first")
    require(seen["score"]>=g["min_score"], f"Scored {seen['score']}, below the approved minimum of {g['min_score']}. Leave the slot empty.")
    return g


def auto(ch, a, profile, slots, now):
    """Full-auto: one written approval for one channel, with an end date, a post limit and a quality bar."""
    book = ledger(ch/"auto.json", [])
    if a.action=="grant":
        require(a.question.strip() and a.evidence.strip(), "Record the question asked and where the owner answered")
        require(a.until and a.max_posts and a.max_posts>0 and a.platform and a.min_score is not None,
                "Give --until, --max-posts, --min-score and each --platform the owner named")
        require(0<a.min_score<=10, "Scores run from 0 to 10")
        require(not grant(ch,now), "A full-auto approval is already running. Stop it first.")
        require(profile.get("timezone") and profile.get("local_time"), "Set the channel's timezone and local_time first")
        accounts = {p:profile["platforms"].get(p) for p in a.platform}
        require(all(accounts.values()), "Every platform needs its account ID in profile.json")
        last = dt.date.fromisoformat(a.until)
        ends = dt.datetime.combine(last+dt.timedelta(days=1), dt.time(), ZoneInfo(profile["timezone"]))
        require(now<ends<=now+dt.timedelta(days=AUTO_DAYS+1), f"Choose an end date within {AUTO_DAYS} days")
        book.append(dict(started=now.isoformat(),until=str(last),ends=ends.isoformat(),max_posts=a.max_posts,
                         min_score=a.min_score,accounts=accounts,question=a.question,evidence=a.evidence))
        save(ch/"auto.json", book)
    require(book, "This channel has no full-auto approval")
    if a.action=="stop":
        require(grant(ch,now), "No full-auto approval is running")
        require(a.evidence.strip(), "Record why it stopped")
        book[-1]["stopped"] = dict(when=now.isoformat(),evidence=a.evidence)
        save(ch/"auto.json", book)
    last, number = book[-1], len(book)
    running = grant(ch,now)
    first = dt.datetime.fromisoformat(last["started"]).astimezone(ZoneInfo(profile["timezone"])).date().isoformat()
    mine = auto_slots(slots, number)
    rows, due = [], []
    for day,slot in sorted(slots.items()):
        if not first<=day<=last["until"]:
            continue
        rows.append(dict(day=day,at=slot["at"],episode=slot.get("episode"),state=slot["state"],full_auto=day in mine,
                         posts={k:v["state"] for k,v in slot.get("posts",{}).items()},
                         metrics=[{k:m[k] for k in ("platform","age_hours","views","average_viewed_pct")} for m in slot.get("metrics",[])]))
        age = (now-dt.datetime.fromisoformat(slot["at"])).total_seconds()/3600
        for platform,post in slot.get("posts",{}).items():
            if post["state"]=="scheduled" and age>0:
                due.append(f"{day} {platform}: check that it is public and record the link")
            for hours,slack in ((24,2),(168,12)):
                if post["state"]=="live" and age>=hours and not any(m["platform"]==platform and abs(m["age_hours"]-hours)<=slack
                                                                     for m in slot.get("metrics",[])):
                    due.append(f"{day} {platform}: {hours}-hour numbers" + ("" if age<=hours+slack else " (window passed, record the real age)"))
    out = dict(channel=ch.name,running=bool(running),until=last["until"],stopped=last.get("stopped"),
               used=len([s for s in mine.values() if s["state"]=="approved"]),max_posts=last["max_posts"],min_score=last["min_score"],
               accounts=last["accounts"],days=rows,due=due)
    if a.action=="check":
        free = shutil.disk_usage(ch).free/1e9
        problems = [] if running else ["No running full-auto approval"]
        if free<a.need_gb:
            problems.append(f"Only {free:.1f} GB free, {a.need_gb:g} GB needed")
        problems += [f"{j.name} has a BUSY file" for j in sorted((ch/"episodes").iterdir()) if (j/"BUSY").exists()]
        if machine.system()=="Darwin":
            text = subprocess.run(["pmset","-g"],capture_output=True,text=True).stdout
            nap = re.search(r"^\s*sleep\s+(\d+)", text, re.M)
            if nap and nap[1]!="0" and "prevented by" not in text:
                problems.append(f"This Mac sleeps after {nap[1]} minutes. Keep it awake with caffeinate while work runs.")
        out.update(free_gb=round(free,1),problems=problems,look_at=[
            "Each platform is signed in to the approved account in the browser that will be used",
            "The plan's usage limits leave room for today's work"])
    if not running:
        out["next"] = "The approval has ended. Give the owner the results and wait for a new one."
    return out


def pilot_report(ch, slots):
    """Summarize local evidence. Each live episode contributes once per platform and age."""
    path = ch/"pilot.json"
    require(path.resolve() == path and path.is_file(), "No pilot here. Check the existing channel ledger.")
    pilot = read(path)
    names = pilot["episodes"]
    require(isinstance(names, list) and names and len(set(names)) == len(names), "Check pilot episode IDs")
    rows, groups = [], {}
    for name in names:
        job = ch/"episodes"/slug(name)
        require(job.resolve() == job, "Unsafe pilot episode path")
        files = [job/f for f in ("master.mp4", "review.md", "release.json")]
        present = [f.name for f in files if f.resolve() == f and f.is_file() and f.stat().st_size]
        row = dict(episode=name, files=present, state="local", posts={})
        rows.append(row)
        matches = [s for s in slots.values() if s.get("episode") == name]
        if not matches:
            continue
        require(len(matches) == 1, f"Reconcile multiple slots for {name}")
        slot = matches[0]
        row.update(state=slot["state"], at=slot["at"], posts=slot["posts"])
        if slot["state"] != "approved":
            continue
        for platform, post in slot["posts"].items():
            if post["state"] != "live":
                continue
            samples = [m for m in slot.get("metrics", []) if m["episode"] == name
                       and m["platform"] == platform and m["recorded"] >= post["checked"]]
            row.setdefault("missing_windows", {})[platform] = []
            for age, tolerance in ((24, 2), (168, 12)):
                nearest = min(reversed(samples), key=lambda m: abs(m["age_hours"] - age), default=None)
                if nearest is None or abs(nearest["age_hours"] - age) > tolerance:
                    row["missing_windows"][platform].append(age)
                    continue
                groups.setdefault((platform, age), []).append(nearest)
    results = []
    for (platform, age), samples in sorted(groups.items()):
        summary = dict(platform=platform, target_hours=age, n=len(samples), medians={})
        for key in ("views", "average_viewed_pct", "subs_per_1000", "shares_per_1000", "saves_per_1000"):
            values = [m[key] for m in samples if m.get(key) is not None]
            if values:
                summary["medians"][key] = dict(value=statistics.median(values), n=len(values))
        results.append(summary)
    counts = {}
    for row in rows:
        for platform, post in row["posts"].items():
            states = counts.setdefault(platform, {})
            states[post["state"]] = states.get(post["state"], 0) + 1
    return dict(channel=ch.name, idea=pilot["idea"], total=len(rows),
                masters_present=sum("master.mp4" in r["files"] for r in rows),
                recorded_posts=counts, episodes=rows, results=results)


def channel_folders(root):
    """Sort a workspace's folders into channels this tool can run and everything else."""
    good, other = [], []
    for path in sorted(p for p in root.iterdir() if not p.name.startswith(".")):
        ok = path.is_dir() and not path.is_symlink() and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", path.name)
        if ok:
            try:
                slots, profile = read(path/"calendar.json"), read(path/"profile.json")
                ok = ((path/"STYLE.md").is_file() and (path/"episodes").is_dir() and "platforms" in profile
                      and isinstance(slots, dict) and all(k in s for s in slots.values() for k in ("at", "day", "state")))
            except (OSError, ValueError, TypeError):
                ok = False
        (good if ok else other).append(path.name)
    return good, other


def adopt(root, a):
    """Mark a workspace made by the earlier studio tool. Writes the marker and changes nothing else."""
    require(root.is_dir(), "No such folder")
    require(not (root/MARK).exists(), "Already a Faceless Studio workspace")
    good, other = channel_folders(root)
    require(good, "No studio channels here. A channel has profile.json, calendar.json, STYLE.md and episodes/.")
    loose = [n for n in other if not (root/n).is_dir()]
    require(not loose, f"Loose files here, so this is not a studio workspace: {', '.join(loose[:5])}")
    if a.apply:
        require(a.evidence.strip(), "Record where the owner agreed with --evidence")
        (root/MARK).write_text(f"faceless-studio-claude workspace\nadopted {dt.datetime.now(UTC).isoformat()} - {a.evidence}\n",
                               encoding="utf8")
    return dict(applied=a.apply, channels=good, left_alone=other,
                note="Only the marker file is written. Channel files stay as they are.")


def run(root, a):
    op=a.command
    if op=="status":
        result=[]
        pilots=[]
        for cal in sorted(root.glob("*/calendar.json")):
            require(cal.resolve()==cal, "Unsafe calendar path")
            slots=read(cal)
            if (cal.parent/"pilot.json").is_file():
                try:
                    report=pilot_report(cal.parent, slots)
                    pilots.append({k:v for k,v in report.items() if k not in ("episodes","results")})
                except (ValueError, KeyError, TypeError, OSError) as exc:
                    pilots.append(dict(channel=cal.parent.name, error=str(exc)))
            for day,slot in sorted(slots.items()):
                result.append(dict(channel=cal.parent.name,day=day,at=slot["at"],episode=slot.get("episode"),
                                   state=slot["state"],posts={k:v["state"] for k,v in slot.get("posts",{}).items()}))
        channels=[]
        for cal in sorted(root.glob("*/calendar.json")):
            ch=cal.parent
            jobs=[]
            for state in sorted(ch.glob("episodes/*/state.json")):
                data=read(state)
                jobs.append(dict(episode=state.parent.name,stages=data.get("stages",{}),
                                 busy=(state.parent/"BUSY").exists()))
            latest={}
            for entry in ledger(ch/"decisions.json",[]):
                latest[(entry["kind"],entry.get("episode"))]=entry["answer"]
            channels.append(dict(channel=ch.name,configured=bool(read(ch/"profile.json").get("style_version")),
                                 episodes=jobs,untracked=[j.name for j in sorted((ch/"episodes").iterdir())
                                                          if j.is_dir() and not (j/"state.json").exists()],
                                 decisions=[dict(kind=k,episode=e,answer=v) for (k,e),v in latest.items()]))
        return dict(free_bytes=shutil.disk_usage(root).free,channels=channels,pilots=pilots,
                    calendar=sorted(result,key=lambda r:dt.datetime.fromisoformat(r["at"])))
    if op=="storage":
        rows=[]
        for cal in sorted(root.glob("*/calendar.json")):
            ch=cal.parent
            if a.channel and ch.name!=a.channel:
                continue
            rows.append(dict(channel=ch.name,bytes=tree_bytes(ch),episodes=[
                dict(episode=j.name,bytes=tree_bytes(j),scratch_bytes=tree_bytes(j/"scratch"),
                     busy=(j/"BUSY").exists(),keep=(j/"KEEP_BUILD").exists())
                for j in sorted((ch/"episodes").iterdir()) if j.is_dir()]))
        return dict(free_bytes=shutil.disk_usage(root).free,channels=rows,
                    note="Read-only. Use cleanup with an approved slot to remove scratch files.")
    ch = root/slug(a.channel)
    require(ch.resolve()==ch, "Unsafe channel path")
    calendar = ch/"calendar.json"
    new_pilot = op=="pilot" and a.idea is not None
    if new_pilot:
        require(a.idea.strip(), "Supply a pilot idea")
        require(1<=a.count<=10, "Choose 1 to 10 videos")
        require(not ch.exists(), "Channel exists. Resume with pilot CHANNEL without --idea.")
    if op=="init" or new_pilot:
        ch.mkdir(mode=0o700)
        for name in ("episodes","research","strategy","design","brand","analytics"):
            (ch/name).mkdir()
        save(ch/"profile.json", read(ASSETS/"profile.json"))
        shutil.copyfile(ASSETS/"STYLE.md",ch/"STYLE.md")
        save(calendar,{})
        save(ch/"decisions.json",[])
        save(ch/"backlog.json",[])
        if new_pilot:
            names=[f"ep{i:02}-v1" for i in range(1,a.count+1)]
            save(ch/"pilot.json",dict(idea=a.idea.strip(),episodes=names))
            for name in names:
                (ch/"episodes"/name).mkdir()
                track(ch,ch/"episodes"/name,None)
            return pilot_report(ch,{})
        return str(ch)
    require(calendar.resolve()==calendar,"Unsafe calendar path")
    slots=read(calendar)
    if op=="pilot":
        return pilot_report(ch,slots)
    profile=read(ch/"profile.json")
    if op=="plan":
        require(profile.get("timezone") and profile.get("local_time") and profile.get("weekdays"),
                "Choose timezone, local_time and weekdays in profile.json before planning")
        require(all(type(n) is int and 1<=n<=7 for n in profile["weekdays"]), "Use ISO weekdays 1–7")
        start=dt.date.fromisoformat(a.start)
        require(1<=a.days<=366, "Choose 1 to 366 days")
        added=[]
        for i in range(a.days):
            d=start+dt.timedelta(days=i)
            if d.isoweekday() in profile["weekdays"] and str(d) not in slots:
                slots[str(d)]=dict(at=clock(str(d),profile),day=str(d),state="open")
                added.append(str(d))
        save(calendar,slots)
        return dict(added=added)
    now=dt.datetime.now(UTC)
    stamp=now.isoformat()
    if op=="auto":
        return auto(ch,a,profile,slots,now)
    if op=="metrics":
        added,skipped=import_metrics(slots,Path(a.csv).expanduser())
        save(calendar,slots)
        return dict(added=added,already_recorded=skipped)
    if op=="episode":
        name=slug(a.name)
        require(len(name)<=56,"Use a shorter episode name")
        job=ch/"episodes"/f"{name}-v{(versions(ch,name) or [0])[-1]+1}"
        job.mkdir()
        track(ch,job,a.format)
        return dict(episode=job.name,path=str(job),previous=[f"{name}-v{n}" for n in versions(ch,name)[:-1]])
    if op=="track":
        job=ch/"episodes"/slug(a.episode)
        require(job.resolve()==job and job.is_dir(),"No such episode folder")
        require(not (job/"state.json").exists(),"Already tracked")
        require(not (job/"BUSY").exists(),"Build active")
        return dict(episode=job.name,added=track(ch,job,a.format))
    if op in ("decide","gate","progress","asset","assets","cost"):
        episode=getattr(a,"episode",None)
        job=None
        if episode:
            job=ch/"episodes"/slug(episode)
            require(job.resolve()==job and (job/"state.json").is_file(),"Create the episode first")
        if op=="gate":
            return gate(ch,slug(a.kind),episode)
        if op=="assets":
            return rights(job)
        if op=="decide":
            require(a.evidence.strip() and a.question.strip(),"Record the question asked and where the owner answered")
            base=job or ch
            entry=dict(kind=slug(a.kind),episode=episode,answer=a.answer,question=a.question,option=a.option,
                       evidence=a.evidence,limit=a.limit,time=stamp,
                       files={name:digest(inside(base,name)) for name in a.file})
            require(a.answer in ("delegate","revoke") or a.limit is not None or entry["files"] or a.option,
                    "Bind the decision to the exact files shown, or record the option text chosen")
            require(a.answer not in ("delegate","revoke") or not episode,"Delegation is recorded per channel")
            require(a.limit is None or (math.isfinite(a.limit) and a.limit>=0),"Invalid spending limit")
            entries=ledger(ch/"decisions.json",[])
            entries.append(entry)
            save(ch/"decisions.json",entries)
            return entry
        if op=="cost":
            costs=charge(ch,a.amount,a.currency,a.item,a.evidence,episode)
            return dict(recorded=costs[-1],total={cur:round(sum(c["amount"] for c in costs if c["currency"]==cur),4)
                                                   for cur in sorted({c["currency"] for c in costs})})
        if op=="asset":
            path=inside(job,a.file)
            require(path.is_file() and path.stat().st_size,"Missing or empty asset file")
            require(a.rights in RIGHTS+("unresolved",),"Unknown rights value")
            require(a.rights=="unresolved" or (a.evidence.strip() and a.source.strip()),
                    "A cleared asset needs its source and rights evidence")
            records=ledger(job/"assets.json",{})
            records[a.file]=dict(sha256=digest(path),rights=a.rights,source=a.source,creator=a.creator,
                                 license=a.license,evidence=a.evidence,attribution=a.attribution,recorded=stamp)
            save(job/"assets.json",records)
            return records[a.file]
        require(a.stage in STAGES,"Unknown stage. Use one of "+", ".join(STAGES))
        require(a.state in ("todo","active","done","blocked"),"Use todo, active, done or blocked")
        state=read(job/"state.json")
        passed=[]
        if a.state in ("active","done"):
            passed=[gate(ch,kind,episode) for kind in GATES.get(a.stage,())]
            if a.stage=="delivered":
                require(state["stages"].get("qa")=="done","Finish the quality review first")
                require(rights(job)["ok"],"Resolve the asset rights ledger first")
                digest(job/"master.mp4")
                require((job/"quality-report.md").is_file(),"Write the quality report first")
        state["stages"][a.stage]=a.state
        state["history"].append(dict(time=stamp,stage=a.stage,state=a.state,note=a.note))
        save(job/"state.json",state)
        return dict(episode=episode,stages=state["stages"],gates=passed)
    if op in ("idea","backlog"):
        ideas=ledger(ch/"backlog.json",[])
        if op=="idea":
            require(a.title.strip(),"Give the idea a title")
            ideas.append(dict(id=len(ideas)+1,title=a.title.strip(),pillar=a.pillar,note=a.note,
                              source=a.source,added=stamp,state="open"))
            save(ch/"backlog.json",ideas)
            return ideas[-1]
        return ideas
    if op=="calendar":
        return [dict(day=day,at=slot["at"],state=slot["state"],idea=slot.get("idea"),episode=slot.get("episode"),
                     posts={k:v["state"] for k,v in slot.get("posts",{}).items()}) for day,slot in sorted(slots.items())]
    if op=="report":
        groups={}
        for day,slot in sorted(slots.items()):
            for m in slot.get("metrics",[]):
                groups.setdefault((m["platform"],m["age_hours"]),[]).append(dict(m,day=day))
        rows=[]
        for (platform,age),items in sorted(groups.items()):
            views=sorted(m["views"] for m in items)
            mid=(views[(len(views)-1)//2]+views[len(views)//2])/2
            rows.append(dict(platform=platform,age_hours=age,sample=len(items),median_views=mid,episodes=[
                dict(day=m["day"],episode=m["episode"],views=m["views"],vs_median=round(m["views"]/mid,3) if mid else None,
                     average_viewed_pct=m["average_viewed_pct"],
                     **{k:m.get(k) for k in ("subs_per_1000","saves_per_1000","shares_per_1000")}) for m in items]))
        return dict(channel=ch.name,groups=rows,
                    note="Matched ages only. Small samples show direction, not proof. Views do not explain cause.")
    require(a.day in slots, "Plan the day first")
    slot=slots[a.day]
    if op=="assign":
        ideas=ledger(ch/"backlog.json",[])
        require(slot["state"]=="open" and 1<=a.idea<=len(ideas),"Choose an open slot and a backlog idea")
        slot["idea"]=ideas[a.idea-1]["title"]
        ideas[a.idea-1]["state"]="planned"
        save(ch/"backlog.json",ideas)
        save(calendar,slots)
        return dict(day=a.day,idea=slot["idea"])
    name=slug(a.episode if op=="stage" else slot.get("episode",""))
    job=ch/"episodes"/name
    require(job.resolve()==job,"Unsafe episode path")
    if op=="stage":
        require(slot["state"] in {"open","review","withdrawn"},"Withdraw current approval before replacing a cut")
        require(all(x["state"]=="removed" for x in slot.get("posts",{}).values()),"Reconcile existing posts first")
        require(not (job/"BUSY").exists(), "Build active")
        pack=package(ch,job,a.day)
        require(dt.datetime.fromisoformat(pack["at"])>now, "Choose a future date")
        for s in slots.values():
            old=s.get("package",{})
            if old.get("files",{}).get("master.mp4")==pack["files"]["master.mp4"]:
                require(s is slot and s["state"]=="review","Duplicate or withdrawn cut")
            require(pack["files"]["master.mp4"] not in s.get("retired",[]),"Withdrawn cut")
        slot.update(episode=name,state="review",package=pack,at=pack["at"],posts={},staged_ns=time.time_ns())
        slot.pop("approval",None)
        result=pack
    elif op=="approve":
        # A second answer on the same unchanged cut may change who uploads, before anything has been sent.
        again=slot["state"]=="approved" and not slot["posts"]
        checked(ch,job,slot,again)
        require(a.fingerprint==slot["package"]["fingerprint"] and a.evidence.strip(),"Approval mismatch")
        require(dt.datetime.fromisoformat(slot["at"])>now, "Slot expired")
        approval=dict(when=stamp,evidence=a.evidence,upload=a.upload)
        if a.upload=="auto":
            approval["grant"]=auto_ready(ch,job,slot,slots,now)["number"]
        slot.update(state="approved",approval=approval)
        result=f"Approval recorded locally. Upload by {a.upload}."
    elif op=="withdraw":
        require(slot["state"] in ("approved","review"),"Nothing to withdraw")
        slot["state"]="withdrawn"
        slot.setdefault("retired",[]).append(slot["package"]["files"]["master.mp4"])
        result={"blocked":True,"reconcile_externally":[k for k,v in slot["posts"].items() if v["state"]!="removed"]}
    elif op=="cleanup":
        result=clean(ch,job,slot,a.apply)
        if not a.apply or not result["files"]:
            return result
    else:
        platform=slug(a.platform)
        require(platform in slot["package"]["accounts"], "Destination outside approved package")
        previous=slot["posts"].get(platform,{}).get("state")
        if op in ("preflight","upload"):
            checked(ch,job,slot)
            require(dt.datetime.fromisoformat(slot["at"])>now, "No automatic backfill")
            require(previous!="uploading","An upload was already started. Look for it on the platform, then record what is there.")
            require(not previous, "Receipt already exists. Reconcile manually.")
            require(a.account_id==slot["package"]["accounts"][platform],"Active account mismatch")
            window(profile,platform,dt.datetime.fromisoformat(slot["at"]),now)
            if op=="upload":
                by=slot["approval"].get("upload")
                require(by in ("studio","auto"),
                        "The owner has not approved a studio upload for this cut. Ask, then approve again with --upload studio.")
                if by=="auto":
                    g=grant(ch,now)
                    require(g and g["number"]==slot["approval"]["grant"],"The full-auto approval has ended. Ask the owner about this cut.")
                slot["posts"][platform]=dict(state="uploading",evidence="started",checked=stamp)
                slot.setdefault("history",[]).append(dict(time=stamp,operation=op,episode=name,detail=platform))
                save(calendar,slots)
            return dict(state="upload started" if op=="upload" else "local checks passed",at=slot["at"],account=a.account_id,
                        master=str(job/"master.mp4"),upload_copy=upload_copy(job,slot["package"]["files"]["master.mp4"]),
                        next="Check native drafts, schedules and posts before uploading")
        if op=="confirm":
            require(previous=="uploading","Run upload first, then confirm what the page shows before pressing Schedule")
            checked(ch,job,slot)
            meta=read(job/"release.json")["destinations"][platform]
            require(a.account_id==slot["package"]["accounts"][platform],"The page shows a different account. Stop.")
            caption=Path(a.caption_file).expanduser().read_text(encoding="utf8")
            require(same_words(caption)==same_words(meta["caption"]),"The caption on the page is not the approved one. Fix it before scheduling.")
            shown=dt.datetime.fromisoformat(a.time)
            if shown.tzinfo is None:
                shown=shown.replace(tzinfo=ZoneInfo(profile["timezone"]))
            require(shown==dt.datetime.fromisoformat(slot["at"]),f"The page shows {shown.isoformat()}, the approved time is {slot['at']}")
            require(a.copyright!="pending","Wait for the platform's copyright check to finish")
            require(a.copyright!="claim","The platform found a copyright problem. Do not schedule. Tell the owner.")
            result=dict(account=a.account_id,time=slot["at"],copyright=a.copyright,checked=stamp)
            slot["posts"][platform]["confirmed"]=result
            result=dict(platform=platform,**result,next="Schedule it, then find it in the platform's list and record it")
        elif op=="record":
            require(a.evidence.strip(),"Provide receipt or removal evidence")
            if a.state=="removed":
                require(slot["state"]=="withdrawn" and previous in ("uploading","scheduled","live"),"Withdraw before recording removal")
            elif a.state=="not-found":
                require(previous=="uploading","Only an upload that was started can be recorded as not found")
            else:
                checked(ch,job,slot)
                require(previous in (None,"uploading") or (previous=="scheduled" and a.state=="live"),"Duplicate or invalid transition")
                if a.state=="live":
                    require(a.evidence.startswith("https://"),"Provide the verified public URL")
            result=dict(state=a.state,evidence=a.evidence,checked=stamp)
            if a.state in ("scheduled","live") and (previous=="uploading" or "confirmed" in slot["posts"].get(platform,{})):
                result["confirmed"]=slot["posts"][platform].get("confirmed",False)
            if a.state=="not-found":
                del slot["posts"][platform]  # verified absent, so one new attempt is safe
            else:
                slot["posts"][platform]=result
        elif op=="metric":
            result=measurement(slot,platform,a.hours,a.views,a.viewed,a.subs,a.saves,a.shares)
            slot.setdefault("metrics",[]).append(result)
    slot.setdefault("history",[]).append(dict(time=stamp,operation=op,episode=name,detail=result))
    save(calendar,slots)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=os.environ.get("FACELESS_STUDIO_HOME"),
                   help="Private workspace directory outside any repository. Defaults to $FACELESS_STUDIO_HOME")
    commands=p.add_subparsers(dest="command",required=True)
    def sub(name,*keys):
        command=commands.add_parser(name)
        for key in keys:
            command.add_argument(key)
        return command
    sub("status")
    commands.add_parser("storage").add_argument("channel",nargs="?")
    sub("episode","channel","name").add_argument("--format")
    d=sub("decide","channel","kind")
    d.add_argument("answer",choices=["approve","revise","reject","delegate","revoke"])
    d.add_argument("--question",required=True,help="What the owner was asked")
    d.add_argument("--evidence",required=True,help="Where the owner answered, never a secret")
    d.add_argument("--option",help="Exact option text chosen")
    d.add_argument("--episode")
    d.add_argument("--file",action="append",default=[],help="Shown file, relative to the episode or channel")
    d.add_argument("--limit",type=float,help="Spending limit for a spend decision")
    sub("gate","channel","kind").add_argument("--episode")
    pr=sub("progress","channel","episode","stage","state")
    pr.add_argument("--note")
    asset=sub("asset","channel","episode","file")
    asset.add_argument("--rights",required=True)
    for key in ("source","creator","license","evidence","attribution"):
        asset.add_argument("--"+key,default="")
    sub("assets","channel","episode")
    cost=sub("cost","channel")
    cost.add_argument("amount",type=float)
    for key in ("currency","item","evidence"):
        cost.add_argument(key)
    cost.add_argument("--episode")
    idea=sub("idea","channel","title")
    for key in ("pillar","note","source"):
        idea.add_argument("--"+key)
    sub("backlog","channel")
    sub("calendar","channel")
    sub("report","channel")
    sub("assign","channel","day").add_argument("idea",type=int)
    sub("init","channel")
    ad=commands.add_parser("adopt",help="Preview, then mark, a workspace made by the earlier studio tool")
    ad.add_argument("--apply",action="store_true")
    ad.add_argument("--evidence",default="",help="Where the owner agreed")
    sub("track","channel","episode").add_argument("--format")
    pil=sub("pilot","channel")
    pil.add_argument("--idea",help="Start a new pilot. Omit to read progress and metrics.")
    pil.add_argument("--count",type=int,default=10,help="Videos in a new pilot, 1 to 10")
    au=commands.add_parser("auto",help="Full-auto mode for one channel, only while the owner's approval runs")
    au.add_argument("channel")
    au.add_argument("action",choices=["grant","status","check","stop"])
    au.add_argument("--until",help="Last day covered, YYYY-MM-DD")
    au.add_argument("--max-posts",type=int)
    au.add_argument("--min-score",type=float,help="Lowest score, out of 10, that may go out")
    au.add_argument("--platform",action="append",default=[],help="A platform the owner named. Repeat for more.")
    au.add_argument("--question",default="")
    au.add_argument("--evidence",default="",help="Where the owner answered")
    au.add_argument("--need-gb",type=float,default=20)
    sub("metrics","channel","csv")
    sub("plan","channel","start").add_argument("--days",type=int,default=30)
    sub("stage","channel","day","episode")
    sub("approve","channel","day","fingerprint","evidence").add_argument(
        "--upload",choices=["owner","studio","auto"],default="owner",
        help="Who the owner said may upload this exact cut. auto needs a running full-auto approval.")
    sub("withdraw","channel","day")
    sub("preflight","channel","day","platform","account_id")
    sub("upload","channel","day","platform","account_id")
    con=sub("confirm","channel","day","platform","account_id")
    con.add_argument("--time",required=True,help="Date and time read back from the page, ISO format")
    con.add_argument("--caption-file",required=True,help="Text file with the caption read back from the page")
    con.add_argument("--copyright",required=True,choices=["clear","none-shown","pending","claim"])
    rec=sub("record","channel","day","platform")
    rec.add_argument("state",choices=["scheduled","live","removed","not-found"])
    rec.add_argument("evidence")
    metric=sub("metric","channel","day","platform")
    metric.add_argument("hours",type=float)
    metric.add_argument("views",type=int)
    metric.add_argument("--viewed",type=float)
    metric.add_argument("--subs",type=int)
    metric.add_argument("--saves",type=int)
    metric.add_argument("--shares",type=int)
    sub("cleanup","channel","day").add_argument("--apply",action="store_true")
    a=p.parse_args()
    if not a.root:
        p.error("Give --root or set FACELESS_STUDIO_HOME to the owner's private workspace")
    workspace = Path(a.root).expanduser()
    if not workspace.is_absolute():
        p.error("Choose an absolute private workspace path")
    root=workspace.resolve()
    os.umask(0o077)
    if a.command=="adopt":
        print(json.dumps(adopt(root,a),indent=2,ensure_ascii=False))
        return
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    if not (root/MARK).exists():
        # Only a new, empty folder becomes a workspace. Existing work is never adopted.
        if not (a.command=="init" or (a.command=="pilot" and a.idea is not None)) or any(x.name not in (".studio.lock",".DS_Store") for x in root.iterdir()):
            p.error("Not a Faceless Studio workspace. Choose a new, empty private folder and run init, "
                    "or run adopt to preview a workspace made by the earlier studio tool.")
        (root/MARK).write_text("faceless-studio-claude workspace\n")
    with locked(root):
        print(json.dumps(run(root,a),indent=2,ensure_ascii=False))


if __name__=="__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, ZoneInfoNotFoundError) as exc:
        sys.exit(f"Stopped • {exc}")
