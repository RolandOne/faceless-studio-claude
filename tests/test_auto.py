"""Full-auto mode, the upload read-back, scheduling windows, metric imports and short pilots."""
import datetime as dt
import json
import unittest

from helpers import Case, TOOLS
import studio

TODAY = dt.datetime.now(dt.timezone.utc).date()


def day(n):
    return str(TODAY + dt.timedelta(days=n))


class Auto(Case):
    def setUp(self):
        super().setUp()
        self.s("init", "alpha")
        self.ch = self.base / "data/alpha"
        self.profile(platforms={"facebook": "page-1", "video": "acct-1"})
        (self.ch / "STYLE.md").write_text("approved fixture style")
        self.s("plan", "alpha", day(1), "--days", "45")

    def s(self, *args, **kw):
        return self.tool("studio.py", *args, **kw)

    def profile(self, **new):
        path = self.ch / "profile.json"
        data = json.loads(path.read_text())
        data.update(dict(style_version="v1", timezone="Etc/UTC", local_time="15:00", weekdays=[1, 2, 3, 4, 5, 6, 7]), **new)
        path.write_text(json.dumps(data))

    def cut(self, name, on, platforms=("facebook",)):
        job = self.ch / "episodes" / self.s("episode", "alpha", name)["episode"]
        (job / "master.mp4").write_bytes(f"cut {name}".encode())
        (job / "review.md").write_text("reviewed")
        accounts = json.loads((self.ch / "profile.json").read_text())["platforms"]
        (job / "release.json").write_text(json.dumps(dict(destinations={
            p: dict(account_id=accounts[p], title=name, caption=f"About {name}.\n\n#sea", visibility="public") for p in platforms})))
        self.s("stage", "alpha", on, job.name)
        return job

    def judged(self, job, *totals, status="pass"):
        sha = studio.digest(job / "master.mp4")
        (job / "qa.json").write_text(json.dumps(dict(sha256=sha, items={"hook": dict(status=status)})))
        (job / "scores.json").write_text(json.dumps(dict(reviews=[dict(sha256=sha, total=t) for t in totals])))

    def grant(self, until=5, posts=2, **kw):
        return self.s("auto", "alpha", "grant", "--until", day(until), "--max-posts", posts, "--min-score", 7.5, "--platform", "facebook",
                      "--question", "Run the channel alone until then?", "--evidence", "chat", **kw)

    def approve(self, on, by="auto", **kw):
        slots = json.loads((self.ch / "calendar.json").read_text())
        return self.s("approve", "alpha", on, slots[on]["package"]["fingerprint"], "fixture", "--upload", by, **kw)

    def confirm(self, job, on, fail=False, account="page-1", time=None, copyright="clear", text=None):
        page = self.base / "page.txt"
        page.write_text(text or f"About {job.name[:-3]}. #sea ")
        return self.s("confirm", "alpha", on, "facebook", account, "--time", time or f"{on}T15:00", "--caption-file", page,
                      "--copyright", copyright, fail=fail)

    def test_no_approval_means_no_automatic_post(self):
        job = self.cut("one", day(1))
        self.judged(job, 9, 9)
        self.assertIn("No running full-auto approval", self.approve(day(1), fail=True))
        self.assertIn("no full-auto approval", self.s("auto", "alpha", "status", fail=True))
        self.s("auto", "alpha", "grant", "--until", day(3), "--max-posts", 1, "--platform", "facebook", "--min-score", 7,
               "--question", "q", fail=True)  # no evidence
        self.assertIn("within 31 days", self.grant(until=60, fail=True))
        self.profile(platforms={"video": "acct-1"})
        self.assertIn("account ID", self.grant(fail=True))

    def test_only_a_strong_checked_cut_goes_out(self):
        self.grant()
        job = self.cut("one", day(1))
        self.assertIn("quality review", self.approve(day(1), fail=True))
        self.judged(job, 9, 9, status="unchecked")
        self.assertIn("not a full pass", self.approve(day(1), fail=True))
        self.judged(job, 9)
        self.assertIn("Two fresh reviewers", self.approve(day(1), fail=True))
        self.judged(job, 9, 7.4)
        self.assertIn("Leave the slot empty", self.approve(day(1), fail=True))
        (job / "assets/x.png").write_bytes(b"x")
        self.judged(job, 9, 7.5)
        self.assertIn("rights ledger", self.approve(day(1), fail=True))
        (job / "assets/x.png").unlink()
        self.approve(day(1))
        self.assertEqual(self.s("upload", "alpha", day(1), "facebook", "page-1")["state"], "upload started")

    def test_limits_of_the_grant(self):
        self.grant(until=3, posts=1)
        far, other, one, two = self.cut("far", day(4)), self.cut("other", day(3), ("facebook", "video")), self.cut("one", day(1)), self.cut("two", day(2))
        for job in (far, other, one, two):
            self.judged(job, 9, 9)
        self.assertIn("ends on", self.approve(day(4), fail=True))
        self.assertIn("video is outside", self.approve(day(3), fail=True))
        self.approve(day(1))
        self.assertIn("All 1 approved posts are used", self.approve(day(2), fail=True))
        self.assertIn("already running", self.grant(fail=True))
        out = self.s("auto", "alpha", "stop", "--evidence", "owner said stop")
        self.assertFalse(out["running"])
        self.assertIn("approval has ended", self.s("upload", "alpha", day(1), "facebook", "page-1", fail=True))
        self.approve(day(1), by="studio")  # the owner's own yes for this cut still works
        self.s("upload", "alpha", day(1), "facebook", "page-1")

    def test_an_expired_grant_stops_uploads(self):
        self.grant()
        job = self.cut("one", day(1))
        self.judged(job, 9, 9)
        self.approve(day(1))
        path = self.ch / "auto.json"
        data = json.loads(path.read_text())
        data[-1]["ends"] = "2020-01-01T00:00:00+00:00"
        path.write_text(json.dumps(data))
        self.assertIn("approval has ended", self.s("upload", "alpha", day(1), "facebook", "page-1", fail=True))
        self.assertIn("Give the owner the results", self.s("auto", "alpha", "status")["next"])

    def test_the_page_must_match_before_scheduling(self):
        self.grant()
        one, two = self.cut("one", day(1)), self.cut("two", day(2))
        self.judged(one, 9, 9)
        self.judged(two, 9, 9)
        self.approve(day(1))
        self.assertIn("Run upload first", self.confirm(one, day(1), fail=True))
        self.s("upload", "alpha", day(1), "facebook", "page-1")
        self.assertIn("different account", self.confirm(one, day(1), account="page-2", fail=True))
        self.assertIn("caption", self.confirm(one, day(1), text="Your reel", fail=True))
        self.assertIn("approved time", self.confirm(one, day(1), time=f"{day(1)}T15:00+08:00", fail=True))
        self.assertIn("Wait", self.confirm(one, day(1), copyright="pending", fail=True))
        self.assertIn("Do not schedule", self.confirm(one, day(1), copyright="claim", fail=True))
        self.assertIn("was not confirmed", self.approve(day(2), fail=True))
        self.confirm(one, day(1))
        self.s("record", "alpha", day(1), "facebook", "scheduled", "library")
        live = self.s("record", "alpha", day(1), "facebook", "live", "https://example.invalid/1")
        self.assertEqual(live["confirmed"]["copyright"], "clear")
        self.approve(day(2))
        self.s("upload", "alpha", day(2), "facebook", "page-1")
        self.assertIs(self.s("record", "alpha", day(2), "facebook", "scheduled", "library")["confirmed"], False)

    def test_status_and_check(self):
        self.grant(until=3)
        self.cut("one", day(1))
        out = self.s("auto", "alpha", "status")
        self.assertEqual([d["state"] for d in out["days"]], ["review", "open", "open"])
        (self.ch / "episodes/one-v1/BUSY").touch()
        out = self.s("auto", "alpha", "check", "--need-gb", 10 ** 9)
        self.assertEqual(len([p for p in out["problems"] if "GB free" in p or "BUSY" in p]), 2)
        self.assertTrue(any("signed in" in x for x in out["look_at"]))

    def test_scheduling_window(self):
        self.cut("far", day(40), ("facebook", "video"))
        self.approve(day(40), by="studio")
        self.assertIn("up to 29 days ahead", self.s("upload", "alpha", day(40), "facebook", "page-1", fail=True))
        self.s("upload", "alpha", day(40), "video", "acct-1")
        self.profile(platforms={"facebook": "page-1"}, upload_limits={"facebook": {"max_days": 60}})
        self.cut("later", day(41))
        self.approve(day(41), by="studio")
        self.s("upload", "alpha", day(41), "facebook", "page-1")

    def test_metrics_import_is_all_or_nothing(self):
        self.cut("one", day(1))
        self.approve(day(1), by="owner")
        self.s("record", "alpha", day(1), "facebook", "live", "https://example.invalid/1")
        sheet = self.base / "numbers.csv"
        good = f"day,platform,hours,views,viewed,shares\n{day(1)},facebook,24,200,61.5,2\n"
        sheet.write_text(good + f"{day(2)},facebook,24,5,,\n")
        self.assertIn("Line 3", self.s("metrics", "alpha", sheet, fail=True))
        self.assertEqual(self.s("report", "alpha")["groups"], [])
        sheet.write_text(good)
        self.assertEqual(len(self.s("metrics", "alpha", sheet)["added"]), 1)
        self.assertEqual(self.s("metrics", "alpha", sheet)["already_recorded"], 1)
        row = self.s("report", "alpha")["groups"][0]["episodes"][0]
        self.assertEqual((row["views"], row["average_viewed_pct"], row["shares_per_1000"], row["saves_per_1000"]), (200, 61.5, 10, None))
        sheet.write_text("day,platform,hours\n")
        self.assertIn("Use the columns", self.s("metrics", "alpha", sheet, fail=True))

    def test_one_video_pilot(self):
        self.assertEqual(self.s("pilot", "solo", "--idea", "One clear question", "--count", 1)["total"], 1)
        self.s("pilot", "many", "--idea", "x", "--count", 11, fail=True)
        self.assertFalse((self.base / "data/many").exists())


if __name__ == "__main__":
    unittest.main()
