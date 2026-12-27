"""Render queue, stand-in worker, scoring loop, topic arena, upload copy, 3D hand-off, reference report and logo sound."""
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import unittest

from helpers import Case, FFMPEG, TOOLS
import studio


class Base(Case):
    def setUp(self):
        super().setUp()
        self.tool("studio.py", "init", "alpha")
        self.tool("studio.py", "episode", "alpha", "ice")
        self.job = self.base / "data/alpha/episodes/ice-v1"


class Batch(Base):
    def render(self, *cmd, extra=(), **kw):
        return self.tool("batch.py", "render", self.job, "--need-gb", 0, "--keep-gb", 0, *extra, "--", *cmd, **kw)

    def test_render_runs_marks_and_cleans_up(self):
        out = self.render(sys.executable, "-c", "import pathlib;print(pathlib.Path('BUSY').exists())")
        self.assertEqual(Path(out["log"]).read_text().strip(), "True")
        self.assertFalse((self.job / "BUSY").exists())
        out = self.render(sys.executable, "-c", "raise SystemExit(7)", codes=(7,))
        self.assertEqual(out["exit"], 7)
        self.assertFalse((self.job / "BUSY").exists())
        (self.job / "BUSY").write_text("someone")
        self.assertIn("BUSY", self.render("true", fail=True))
        self.assertEqual((self.job / "BUSY").read_text(), "someone")

    def test_one_at_a_time_and_disk_room(self):
        with (self.base / "data/.render.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assertIn("A render is running", self.render("true", codes=(75,))["reason"])
        out = self.tool("batch.py", "render", self.job, "--need-gb", 10 ** 9, "--", "true", codes=(75,))
        self.assertIn("must stay free", out["reason"])
        other = self.base / "other.lock"
        other.touch()
        self.assertIn("other.lock", self.render("true", extra=("--respect", other), codes=(75,))["reason"])
        self.assertTrue(other.exists())
        self.assertFalse((self.job / "BUSY").exists())

    def test_stopping_the_tool_stops_the_render(self):
        cmd = [sys.executable, "-B", str(TOOLS / "batch.py"), "render", str(self.job), "--need-gb", "0", "--keep-gb", "0", "--",
               sys.executable, "-c", "import os,time;open('pid','w').write(str(os.getpid()));os.rename('pid','ready');time.sleep(60)"]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        for _ in range(200):
            if (self.job / "ready").exists():
                break
            time.sleep(0.05)
        self.assertEqual(self.tool("batch.py", "status", self.base / "data")["busy"][0]["state"], "running")
        proc.send_signal(signal.SIGTERM)
        proc.communicate(timeout=30)
        with self.assertRaises(ProcessLookupError):
            os.kill(int((self.job / "ready").read_text()), 0)
        self.assertFalse((self.job / "BUSY").exists())
        self.render("true")

    def test_stale_busy_is_named_but_left_alone(self):
        gone = subprocess.Popen(["true"])
        gone.wait()
        (self.job / "BUSY").write_text(json.dumps(dict(pid=gone.pid)))
        self.assertIn("ended", self.tool("batch.py", "status", self.base / "data")["busy"][0]["state"])
        self.assertTrue((self.job / "BUSY").exists())

    def test_the_second_worker_takes_over_only_at_a_limit(self):
        folder = self.base / "bin"
        folder.mkdir()
        for name, body in dict(full="echo 'You have hit your usage limit'; exit 1", broken="echo syntax error; exit 3", fine="echo ok >> made").items():
            (folder / name).write_text(f"#!/bin/sh\n{body}\n")
            (folder / name).chmod(0o755)
        f = {n: str(folder / n) for n in ("full", "broken", "fine")}
        out = self.tool("batch.py", "work", self.job, "--first", f["full"], "--then", f["fine"])
        self.assertEqual((out["done"], out["by"], len(out["tries"])), (True, f["fine"], 2))
        self.tool("batch.py", "work", self.job, "--first", f["broken"], "--then", f["fine"], codes=(3,))
        self.assertEqual((self.job / "made").read_text(), "ok\n")
        self.tool("batch.py", "work", self.job, "--first", f["full"], "--then", f["full"], codes=(75,))


class Score(Base):
    def setUp(self):
        super().setUp()
        self.new_cut(1)
        self.tool("score.py", "plan", self.job, "--maker", "builder", "--part", "opening=60", "--part", "look=40", "--cap", "wrong-freeze=6", "--goal", 9)

    def new_cut(self, n):
        (self.job / "cut.mp4").write_bytes(b"cut %d" % n)
        folder = self.job / f"review-{n}"
        folder.mkdir()
        (folder / "frames.json").write_text(json.dumps(dict(sha256=studio.digest(self.job / "cut.mp4"), frames=[dict(frame="frame-01.jpg")])))
        self.n = n

    def add(self, who, opening, look, faults=(), fail=False, codes=(0, 1, 3, 4), **kw):
        row = lambda v: dict(dict(score=v, why="seen", frame="frame-01.jpg", fix="change it"), **kw)
        path = self.base / "scores.json"
        path.write_text(json.dumps(dict(parts=dict(opening=row(opening), look=row(look)), faults=list(faults))))
        return self.tool("score.py", "add", self.job, "cut.mp4", "--reviewer", who, "--frames", f"review-{self.n}", "--scores", path, fail=fail, codes=codes)

    def test_loop(self):
        self.assertIn("maker never reviews", self.add("Builder", 9, 9, fail=True))
        self.assertEqual(self.add("ann", 8, 6, codes=(3,))["decision"], "review")
        out = self.add("bo", 6, 7, codes=(1,))
        self.assertEqual((out["score"], out["weakest"], out["decision"]), (6.4, "opening", "fix"))
        self.new_cut(2)
        self.assertIn("fresh reviewer", self.add("Ann", 9, 9, fail=True))
        self.add("cy", 8, 7)
        out = self.add("di", 8, 7, codes=(1,))
        self.assertEqual((out["gain"], out["decision"]), (1.2, "fix"))
        self.new_cut(3)
        self.add("ed", 8, 7.5)
        self.assertEqual(self.add("flo", 8, 7.5, codes=(4,))["decision"], "stop")

    def test_faults_cap_the_total_and_goal_is_met(self):
        self.add("ann", 10, 10, faults=["wrong-freeze"])
        self.assertEqual(self.add("bo", 10, 10)["score"], 6)
        self.new_cut(2)
        self.add("cy", 9.5, 9)
        self.assertEqual(self.add("di", 9.2, 9, codes=(0,))["decision"], "met")
        self.assertIn("goal and weights stay fixed", self.tool("score.py", "plan", self.job, "--maker", "x", "--goal", 5, fail=True))

    def test_scores_need_reasons_and_real_frames(self):
        self.assertIn("frame", self.add("ann", 8, 8, frame="frame-99.jpg", fail=True))
        self.assertIn("concrete fix", self.add("ann", 8, 8, fix="", fail=True))
        (self.job / "cut.mp4").write_bytes(b"swapped")
        self.assertIn("different cut", self.add("ann", 8, 8, fail=True))
        self.new_cut(2)
        self.add("ann", 8, 8)
        self.new_cut(3)
        self.assertIn("second reviewer", self.add("bo", 8, 8, fail=True))


@unittest.skipUnless(FFMPEG, "needs ffmpeg")
class Media(Base):
    def test_arena(self):
        lab = self.base / "arena"
        self.tool("arena.py", "init", lab, "--judges", 2, "--max-seconds", 3)
        for name, seconds in (("ice", 1), ("tide", 2), ("long", 5)):
            self.video(lab / f"{name}.mp4", seconds, audio=False)
        self.tool("arena.py", "idea", lab, "ice", "Ice", "ice.mp4", "--maker", "builder")
        self.tool("arena.py", "idea", lab, "tide", "Tide", "tide.mp4", "--maker", "other")
        self.assertIn("test clips to 3 seconds", self.tool("arena.py", "idea", lab, "long", "Long", "long.mp4", "--maker", "x", fail=True))
        self.tool("arena.py", "rival", lab, "big", "Big channel", "https://example.invalid/v", "--for", "ice")

        def score(name, judge, value, **kw):
            parts = [x for p in ("first-second", "look", "ending", "original", "repeatable") for x in ("--part", f"{p}={value}")]
            return self.tool("arena.py", "score", lab, name, "--judge", judge, "--why", "seen", *parts, **kw)
        self.assertIn("cannot judge", score("ice", "builder", 9, fail=True))
        self.assertEqual(score("ice", "j1", 7)["verdict"], "incomplete")
        for name, judge, value in (("ice", "j2", 8), ("tide", "j1", 7), ("tide", "j2", 8)):
            out = score(name, judge, value)
        self.assertEqual(out["verdict"], "ranked")
        self.assertIn("already scored", score("ice", "j1", 9, fail=True))
        duel = ("arena.py", "duel", lab, "tide", "ice", "--judge", "j1", "--winner", "tide", "--why", "stronger start")
        self.assertEqual([r["name"] for r in self.tool(*duel)["ideas"]], ["tide", "ice"])  # a duel breaks the tie
        self.tool("arena.py", "duel", lab, "ice", "tide", "--judge", "j1", "--winner", "ice", "--why", "again", fail=True)
        out = self.tool("arena.py", "duel", lab, "ice", "big", "--judge", "j1", "--winner", "big", "--why", "cleaner")
        self.assertEqual(out["ideas"][1]["against_rivals"], {"won": 0, "of": 1})
        self.video(lab / "ice.mp4.new.mp4", 1)
        (lab / "ice.mp4.new.mp4").replace(lab / "ice.mp4")
        self.assertIn("changed", score("ice", "j3", 9, fail=True))

    def test_upload_copy_is_small_and_tied_to_the_master(self):
        master = self.job / "master.mp4"
        self.ff("-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=6,noise=alls=6:allf=t", "-f", "lavfi", "-i", "sine=d=6", "-shortest",
                "-c:v", "libx264", "-qp", "8", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", master)
        self.assertGreater(master.stat().st_size, 1_000_000)
        before = studio.digest(master)
        self.assertIn("too different", self.tool("publish.py", "copy", self.job, "--max-mb", 1, "--preset", "veryfast", "--min-ssim", 0.9999, fail=True))
        self.assertEqual([p.name for p in (self.job / "upload").iterdir()], [])
        out = self.tool("publish.py", "copy", self.job, "--max-mb", 1, "--preset", "veryfast", "--min-ssim", 0.5)
        copy = self.job / out["file"]
        self.assertLessEqual(copy.stat().st_size, 1_000_000)
        self.assertEqual(studio.digest(master), before)
        self.assertEqual(studio.upload_copy(self.job, before), str(copy))
        copy.write_bytes(b"swapped")
        self.assertIsNone(studio.upload_copy(self.job, before))
        self.assertIsNone(studio.upload_copy(self.job, "another master"))
        self.assertFalse(self.tool("publish.py", "copy", self.job, "--max-mb", 100)["needed"])

    def colour_at(self, path, seconds):
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(seconds), "-i", str(path), "-frames:v", "1", "-vf", "scale=1:1",
                                       "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
        return tuple(raw[:3])

    def test_real_clip_hands_over_to_3d(self):
        real, made, out = self.base / "real.mp4", self.base / "made.mp4", self.base / "join.mp4"
        # red until 1.0 s, then green: the freeze must hold the last red frame and never show green
        self.ff("-f", "lavfi", "-i", "color=red:s=96x160:r=30:d=1", "-f", "lavfi", "-i", "color=green:s=96x160:r=30:d=1",
                "-filter_complex", "[0][1]concat", "-pix_fmt", "yuv420p", real)
        self.ff("-f", "lavfi", "-i", "color=blue:s=96x160:r=30:d=2", "-pix_fmt", "yuv420p", made)
        args = ["clip.py", "handoff", real, made, out, "--at", "0.95", "--hold", "0.5", "--blend", "0.4", "--width", 96, "--height", 160, "--fps", 30]
        self.assertIn("right to use", self.tool(*args, "--rights", "unresolved", "--evidence", "x", fail=True).lower())
        info = self.tool(*args, "--rights", "owned", "--evidence", "owner filmed it")
        self.assertAlmostEqual(info["freeze_at"], 0.95, delta=0.04)
        for t in (0.2, 0.9, 1.2, info["dissolve"][0] - 0.05):
            r, g, b = self.colour_at(out, t)
            self.assertTrue(r > 200 and g < 60 and b < 60, (t, r, g, b))
        r, g, b = self.colour_at(out, sum(info["dissolve"]) / 2)
        self.assertTrue(r > 50 and b > 50, (r, g, b))
        r, g, b = self.colour_at(out, info["dissolve"][1] + 0.3)
        self.assertTrue(b > 200 and r < 60)
        from clip import info as probe
        self.assertAlmostEqual(probe(out)["seconds"], info["dissolve"][0] + 2, delta=0.1)
        self.assertEqual(json.loads((self.base / "clips.json").read_text())[0]["rights"], "owned")
        self.tool("clip.py", "pose", real, made, self.base / "pose.png", "--at", 0.5)
        self.assertEqual(int.from_bytes((self.base / "pose.png").read_bytes()[16:20], "big"), 288)

    def test_reference_report(self):
        video = self.base / "ref.mp4"
        self.ff("-f", "lavfi", "-i", "color=white:s=96x160:r=30:d=2", "-f", "lavfi", "-i", "color=black:s=96x160:r=30:d=2",
                "-filter_complex", "[0][1]concat", "-pix_fmt", "yuv420p", video)
        self.assertIn("does not download", self.tool("reference.py", "https://example.invalid/v", self.base / "r", "--source", "x", fail=True))
        out = self.tool("reference.py", video, self.base / "report", "--source", "owner's file", "--count", 4)
        self.assertEqual(out["hard_cuts"], 1)
        text = (self.base / "report/style-report.md").read_text()
        self.assertIn("no sound", text)
        self.assertIn("What we will do differently", text)
        self.assertTrue((self.base / "report/contact-sheet.jpg").is_file())

    def test_logo_sound_lands_on_its_hit(self):
        out = self.base / "sting.wav"
        self.tool("audio.py", "sting", out, 3, "--hit", 1.2)
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(out), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"])
        data = memoryview(raw).cast("h")
        level = lambda a, b: (sum(x * x for x in data[int(a * 8000):int(b * 8000)]) / ((b - a) * 8000)) ** .5
        self.assertGreater(level(1.2, 1.4), 2 * level(0.9, 1.15))
        self.assertGreater(level(1.2, 1.4), 5 * level(2.7, 2.95))
        self.tool("audio.py", "sting", out, 3, "--hit", 1.2, fail=True)
        self.tool("audio.py", "sting", self.base / "b.wav", 3, "--hit", 2.9, fail=True)


if __name__ == "__main__":
    unittest.main()
