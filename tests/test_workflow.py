"""Channel setup, isolation, approval gates, versions, rights, costs, calendar and analytics."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from helpers import Case, TOOLS

DAY = str(dt.date.today() + dt.timedelta(days=5))


def tree(path):
    return {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(path.rglob("*")) if p.is_file()}


class Workflow(Case):
    def setUp(self):
        super().setUp()
        self.data = self.base / "data"
        self.s("init", "alpha")
        self.ch = self.data / "alpha"

    def s(self, *args, **kw):
        return self.tool("studio.py", *args, **kw)

    def decide(self, kind, answer="approve", *extra, **kw):
        return self.s("decide", "alpha", kind, answer, "--question", "Synthetic question?", "--evidence", "test fixture", *extra, **kw)

    def episode(self):
        name = self.s("episode", "alpha", "ice")["episode"]
        job = self.ch / "episodes" / name
        (job / "script.txt").write_text("Why does ice float?")
        (job / "voice.wav").write_bytes(b"synthetic take")
        return name, job

    def test_blank_channel(self):
        profile = json.loads((self.ch / "profile.json").read_text())
        self.assertTrue(all(v is None or v == [] or v == {} for v in profile.values()))
        for key in ("niche", "audience", "voice", "look", "route", "format", "budget", "goals"):
            self.assertIsNone(profile[key])
        for name in ("research", "strategy", "design", "brand", "analytics", "episodes"):
            self.assertTrue((self.ch / name).is_dir())
        self.assertEqual(json.loads((self.ch / "decisions.json").read_text()), [])
        status = self.s("status")
        self.assertEqual(status["channels"][0]["configured"], False)
        self.assertEqual(status["calendar"], [])
        self.assertEqual(oct(self.ch.stat().st_mode & 0o777), "0o700")

    def test_adopt_marks_an_earlier_studio_workspace_and_nothing_else(self):
        (self.data / ".studio-root").unlink()
        (self.data / "brand-only").mkdir()
        old = self.ch / "episodes/first-v1"
        old.mkdir()
        (old / "master.mp4").write_bytes(b"earlier cut")
        self.assertIn("run adopt", self.s("status", fail=True))
        before = tree(self.data)
        plan = self.s("adopt")
        self.assertEqual((plan["applied"], plan["channels"], plan["left_alone"]), (False, ["alpha"], ["brand-only"]))
        self.s("adopt", "--apply", fail=True)  # needs the owner's yes
        self.assertEqual(tree(self.data), before)
        self.s("adopt", "--apply", "--evidence", "chat")
        after = tree(self.data)
        after.pop(".studio-root")
        self.assertEqual(after, before)
        self.assertEqual(self.s("status")["channels"][0]["untracked"], ["first-v1"])
        self.s("progress", "alpha", "first-v1", "brief", "done", fail=True)
        self.assertIn("state.json", self.s("track", "alpha", "first-v1", "--format", "short")["added"])
        self.s("progress", "alpha", "first-v1", "brief", "done")
        self.s("track", "alpha", "first-v1", fail=True)
        self.assertEqual((old / "master.mp4").read_bytes(), b"earlier cut")

    def test_adopt_refuses_other_folders(self):
        other = self.base / "other"
        (other / "project").mkdir(parents=True)
        self.assertIn("No studio channels", self.s("adopt", root=other, fail=True))
        (self.data / ".studio-root").unlink()
        (self.data / "notes.txt").write_text("someone's work")
        self.assertIn("Loose files", self.s("adopt", root=self.data, fail=True))

    def test_new_pilot_episodes_are_ready_to_track(self):
        self.s("pilot", "tenner", "--idea", "Ten test questions")
        self.s("progress", "tenner", "ep01-v1", "brief", "done")
        self.s("pilot", "tenner", "--idea", "Again", fail=True)

    def test_workspace_never_adopts_existing_folders(self):
        other = self.base / "existing"
        other.mkdir()
        (other / "production.txt").write_text("someone else's work")
        before = tree(other)
        self.assertIn("Not a Faceless Studio workspace", self.s("init", "beta", root=other, fail=True))
        self.assertIn("Not a Faceless Studio workspace", self.s("status", root=self.base / "fresh", fail=True))
        self.assertEqual(tree(other), before)
        self.assertFalse((other / ".studio-root").exists())
        proc = subprocess.run([sys.executable, "-B", str(TOOLS / "studio.py"), "status"], text=True, capture_output=True,
                              env={**os.environ, "FACELESS_STUDIO_HOME": str(self.data)})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        env = {k: v for k, v in os.environ.items() if k != "FACELESS_STUDIO_HOME"}
        proc = subprocess.run([sys.executable, "-B", str(TOOLS / "studio.py"), "status"], text=True, capture_output=True, env=env)
        self.assertNotEqual(proc.returncode, 0)

    def test_two_channels_stay_isolated(self):
        self.s("init", "beta")
        beta = self.data / "beta"
        before = tree(beta)
        profile = json.loads((self.ch / "profile.json").read_text())
        profile.update(niche="glaciers", voice="voice-a", look="cut paper", style_version="v1")
        (self.ch / "profile.json").write_text(json.dumps(profile))
        (self.ch / "STYLE.md").write_text("alpha style")
        (self.ch / "strategy/strategy.md").write_text("alpha strategy")
        self.decide("strategy", "approve", "--file", "strategy/strategy.md")
        self.decide("script", "delegate")
        name, job = self.episode()
        self.s("idea", "alpha", "Why ice floats", "--pillar", "physics")
        self.s("asset", "alpha", name, "script.txt", "--rights", "original", "--source", "written here", "--evidence", "fixture")
        self.assertEqual(tree(beta), before)
        self.assertIn("No recorded owner decision", self.s("gate", "beta", "strategy", fail=True))
        self.assertIn("No recorded owner decision", self.s("gate", "beta", "script", fail=True))
        self.assertEqual(self.s("backlog", "beta"), [])
        self.assertIn("Create the episode first", self.s("progress", "beta", name, "brief", "done", fail=True))
        self.assertIsNone(json.loads((beta / "profile.json").read_text())["niche"])
        self.s("episode", "beta", "ice")
        self.assertFalse((beta / "episodes/ice-v1/script.txt").exists())
        for bad in ("../alpha/profile.json", str(self.ch / "profile.json")):
            self.assertIn("relative", self.s("decide", "beta", "strategy", "approve", "--question", "q", "--evidence", "e",
                                             "--file", bad, fail=True))
        link = beta / "linked.md"
        link.symlink_to(self.ch / "strategy/strategy.md")
        self.assertIn("unsafe", self.s("decide", "beta", "strategy", "approve", "--question", "q", "--evidence", "e",
                                       "--file", "linked.md", fail=True))
        names = [c["channel"] for c in self.s("status")["channels"]]
        self.assertEqual(names, ["alpha", "beta"])

    def test_episode_versions(self):
        first = self.s("episode", "alpha", "ice", "--format", "short")
        second = self.s("episode", "alpha", "ice")
        self.assertEqual((first["episode"], second["episode"]), ("ice-v1", "ice-v2"))
        self.assertEqual(second["previous"], ["ice-v1"])
        self.assertTrue((self.ch / "episodes/ice-v1/scratch").is_dir())
        self.assertEqual(json.loads((self.ch / "episodes/ice-v1/state.json").read_text())["format"], "short")
        self.s("episode", "alpha", "../x", fail=True)

    def test_approval_gates(self):
        name, job = self.episode()
        self.s("progress", "alpha", name, "brief", "done")
        self.s("progress", "alpha", name, "script", "done")
        for stage in ("voice", "visuals", "edit", "captions"):
            self.assertIn("No recorded owner decision", self.s("progress", "alpha", name, stage, "active", fail=True))
        self.assertIn("Bind the decision", self.decide("script", "approve", "--episode", name, fail=True))
        self.decide("script", "revise", "--episode", name, "--file", "script.txt")
        self.assertIn("revise, not approve", self.s("gate", "alpha", "script", "--episode", name, fail=True))
        self.decide("script", "approve", "--episode", name, "--file", "script.txt")
        self.assertEqual(self.s("gate", "alpha", "script", "--episode", name)["passed"], "approved")
        self.s("progress", "alpha", name, "voice", "active")
        self.assertIn("No recorded owner decision for voice", self.s("progress", "alpha", name, "visuals", "active", fail=True))
        self.decide("voice", "approve", "--episode", name, "--file", "voice.wav", "--option", "take 1")
        self.s("progress", "alpha", name, "visuals", "active")
        (job / "script.txt").write_text("Why does ice sink?")
        self.assertIn("changed after the script approval", self.s("progress", "alpha", name, "edit", "active", fail=True))
        (job / "script.txt").write_text("Why does ice float?")
        self.s("progress", "alpha", name, "edit", "done")
        # an approval for one episode does not cover the next version
        again = self.s("episode", "alpha", "ice")["episode"]
        self.assertIn("No recorded owner decision", self.s("progress", "alpha", again, "visuals", "active", fail=True))
        # delivery needs review, report, rights and a master
        self.assertIn("quality review", self.s("progress", "alpha", name, "delivered", "done", fail=True))
        self.s("progress", "alpha", name, "qa", "done")
        (job / "assets/a.png").write_bytes(b"png")
        self.assertIn("rights ledger", self.s("progress", "alpha", name, "delivered", "done", fail=True))
        self.s("asset", "alpha", name, "assets/a.png", "--rights", "original", "--source", "made here", "--evidence", "fixture")
        self.assertIn("Missing or unsafe file", self.s("progress", "alpha", name, "delivered", "done", fail=True))
        (job / "master.mp4").write_bytes(b"synthetic master")
        self.assertIn("quality report", self.s("progress", "alpha", name, "delivered", "done", fail=True))
        (job / "quality-report.md").write_text("fixture")
        self.assertEqual(self.s("progress", "alpha", name, "delivered", "done")["stages"]["delivered"], "done")
        history = json.loads((job / "state.json").read_text())["history"]
        self.assertEqual(history[-1]["stage"], "delivered")

    def test_delegation_and_revoke(self):
        name, job = self.episode()
        self.assertIn("per channel", self.decide("script", "delegate", "--episode", name, fail=True))
        self.decide("script", "delegate")
        self.decide("voice", "delegate")
        self.assertEqual(self.s("gate", "alpha", "script", "--episode", name)["passed"], "delegated")
        self.s("progress", "alpha", name, "visuals", "active")
        self.decide("script", "revoke")
        self.assertIn("revoke", self.s("progress", "alpha", name, "edit", "active", fail=True))
        # an explicit rejection for the episode outranks a channel-wide delegation
        self.decide("script", "delegate")
        self.decide("script", "reject", "--episode", name, "--file", "script.txt")
        self.assertIn("reject", self.s("gate", "alpha", "script", "--episode", name, fail=True))

    def test_rights_ledger(self):
        name, job = self.episode()
        (job / "assets/photo.jpg").write_bytes(b"jpeg")
        (job / "assets/font.woff2").write_bytes(b"font")
        report = self.s("assets", "alpha", name)
        self.assertEqual((report["ok"], report["missing"]), (False, ["assets/font.woff2", "assets/photo.jpg"]))
        self.assertIn("source and rights evidence", self.s("asset", "alpha", name, "assets/photo.jpg", "--rights", "licensed", fail=True))
        self.assertIn("Unknown rights", self.s("asset", "alpha", name, "assets/photo.jpg", "--rights", "found-online",
                                               "--source", "x", "--evidence", "y", fail=True))
        self.s("asset", "alpha", name, "assets/photo.jpg", "--rights", "unresolved")
        self.s("asset", "alpha", name, "assets/font.woff2", "--rights", "licensed", "--source", "https://example.invalid/font",
               "--license", "OFL-1.1", "--evidence", "licence file read", "--attribution", "Font by Example")
        report = self.s("assets", "alpha", name)
        self.assertEqual((report["missing"], report["unresolved"]), ([], ["assets/photo.jpg"]))
        self.s("asset", "alpha", name, "assets/photo.jpg", "--rights", "public-domain", "--source", "https://example.invalid/p",
               "--evidence", "statement on page")
        self.assertTrue(self.s("assets", "alpha", name)["ok"])
        (job / "assets/photo.jpg").write_bytes(b"swapped")
        self.assertEqual(self.s("assets", "alpha", name)["changed"], ["assets/photo.jpg"])
        self.s("asset", "alpha", name, "../../profile.json", "--rights", "original", "--source", "x", "--evidence", "y", fail=True)

    def test_spending_needs_an_approved_limit(self):
        self.s("cost", "alpha", "0", "USD", "local render", "no charge")
        self.assertIn("No approved spending limit", self.s("cost", "alpha", "2.5", "USD", "voice credits", "receipt-1", fail=True))
        self.decide("spend", "approve", "--limit", "5", "--option", "Up to 5 USD on voice")
        self.s("cost", "alpha", "2.5", "USD", "voice credits", "receipt-1")
        total = self.s("cost", "alpha", "2.5", "USD", "voice credits", "receipt-2")["total"]
        self.assertEqual(total["USD"], 5.0)
        self.assertIn("Over the approved limit", self.s("cost", "alpha", "0.01", "USD", "voice credits", "receipt-3", fail=True))
        self.decide("spend", "reject", "--option", "No more spending")
        self.assertIn("No approved spending limit", self.s("cost", "alpha", "1", "USD", "x", "y", fail=True))

    def test_backlog_calendar_and_report(self):
        profile = json.loads((self.ch / "profile.json").read_text())
        profile.update(style_version="v1", timezone="Etc/UTC", local_time="15:00", weekdays=[1, 2, 3, 4, 5, 6, 7],
                       platforms={"video": "acct-1"})
        (self.ch / "profile.json").write_text(json.dumps(profile))
        (self.ch / "STYLE.md").write_text("approved fixture style")
        self.assertEqual(self.s("idea", "alpha", "Why ice floats", "--pillar", "physics")["id"], 1)
        self.s("idea", "alpha", "Why salt melts ice", "--pillar", "physics", "--source", "https://example.invalid")
        self.assertEqual(len(self.s("plan", "alpha", DAY, "--days", "30")["added"]), 30)
        self.assertEqual(self.s("assign", "alpha", DAY, "2")["idea"], "Why salt melts ice")
        self.s("assign", "alpha", DAY, "9", fail=True)
        rows = self.s("calendar", "alpha")
        self.assertEqual((len(rows), rows[0]["idea"], rows[0]["state"]), (30, "Why salt melts ice", "open"))
        self.assertEqual(self.s("backlog", "alpha")[1]["state"], "planned")
        days = [str(dt.date.fromisoformat(DAY) + dt.timedelta(days=i)) for i in range(3)]
        for i, (day, views) in enumerate(zip(days, (100, 300, 200))):
            name = self.s("episode", "alpha", f"ep{i}")["episode"]
            job = self.ch / "episodes" / name
            (job / "master.mp4").write_bytes(f"master {i}".encode())
            (job / "review.md").write_text("fixture")
            (job / "release.json").write_text(json.dumps({"destinations": {"video": dict(
                account_id="acct-1", title="t", caption="c", visibility="private")}}))
            pack = self.s("stage", "alpha", day, name)
            self.s("approve", "alpha", day, pack["fingerprint"], "fixture")
            self.s("record", "alpha", day, "video", "scheduled", "receipt")
            self.s("record", "alpha", day, "video", "live", "https://example.invalid/v")
            self.s("metric", "alpha", day, "video", "24", str(views), "--viewed", "60", "--subs", "1")
        group = self.s("report", "alpha")["groups"][0]
        self.assertEqual((group["sample"], group["median_views"]), (3, 200))
        self.assertEqual([e["vs_median"] for e in group["episodes"]], [0.5, 1.5, 1.0])
        storage = self.s("storage", "alpha")
        self.assertEqual(len(storage["channels"][0]["episodes"]), 3)
        self.assertGreater(storage["free_bytes"], 0)


if __name__ == "__main__":
    unittest.main()
