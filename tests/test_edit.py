"""Offline production tests using isolated, synthetic episode inputs."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

REPO = Path(__file__).resolve().parents[1]
TOOLS = REPO / "skills/faceless-studio/scripts"
sys.path.insert(0, str(TOOLS))
import edit


class Edit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=REPO)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.job = self.root / "episode"
        self.job.mkdir()
        self.spec = self.job / "edit.json"
        self.words = [{"word": " Look", "start": 0.05, "end": 0.24},
                      {"display": "up.", "start": 0.25, "end": 0.42},
                      {"display": "Why?", "start": 0.56, "end": 0.92}]
        self.data = dict(width=64, height=96, fps=30, frames=30, audio="mix.wav", words="words.json",
                         caption_ends=[2, 3], shots=[dict(at=0, visual="Question", image="a.png"),
                                                    dict(at="word:3", visual="Reveal", image="b.png")],
                         assets={name: dict(rights="original", evidence="Synthetic test fixture")
                                 for name in ("mix.wav", "a.png", "b.png")})
        for name in self.data["assets"]:
            (self.job / name).write_bytes(b"fixture")

    def save(self):
        self.spec.write_text(json.dumps(self.data))
        (self.job / "words.json").write_text(json.dumps(self.words))

    def run_edit(self, *args, fail=False):
        self.save()
        proc = subprocess.run([sys.executable, "-B", TOOLS / "edit.py", self.spec, *args],
                              text=True, capture_output=True, timeout=30)
        self.assertEqual(proc.returncode != 0, fail, proc.stderr)
        if fail:
            self.assertNotIn("Traceback", proc.stderr)
            self.assertFalse(proc.stdout)
            return proc.stderr
        return proc.stdout

    def test_plan_and_srt(self):
        plan = json.loads(self.run_edit())
        self.assertEqual([s["frames"] for s in plan["shots"]], [17, 13])
        srt = self.run_edit("--srt")
        self.assertIn("00:00:00,050 --> 00:00:00,420\nLook up.", srt)
        self.assertIn("00:00:00,560 --> 00:00:00,920\nWhy?", srt)
        self.assertEqual(edit.stamp(3601001), "01:00:01,001")

    def test_bad_cues_and_incomplete_subtitles(self):
        for cue in [0, 30, -1, 0.5, True, "word:0", "word:4", "word:x"]:
            self.data["shots"][1]["at"] = cue
            self.save()
            with self.subTest(cue=cue), self.assertRaises(ValueError):
                edit.compile_edit(self.spec)
        self.data["shots"][1]["at"] = "word:3"
        self.data["caption_ends"] = [1, 2]
        self.assertIn("final word", self.run_edit("--srt", fail=True))
        self.words[2]["start"] = 0.4
        self.assertIn("word 3", self.run_edit(fail=True))

    def test_story_retimes_with_words(self):
        self.assertNotIn("story", json.loads(self.run_edit()))
        self.data["story"] = dict(opening_frames=9, first_value=dict(at="word:2", visual="Trace"),
                                  promises=[dict(question="Where?", open=0, close="word:3", evidence="Map")])
        story = json.loads(self.run_edit())["story"]
        self.assertEqual(story["first_value"]["at"], 8)
        self.assertEqual(story["promises"][0]["close"], 17)
        self.words[2]["start"] = 0.65
        self.assertEqual(json.loads(self.run_edit())["story"]["promises"][0]["close"], 20)
        self.words[1]["start"] = 0.30
        self.assertIn("misses opening", self.run_edit(fail=True))

    def test_story_in_continuous_silent_shot(self):
        main = dict(question="Which path?", open=0, close=29, evidence="Trace B lights up")
        extra = dict(question="Where?", open=7, close=7, evidence="Pin appears")
        story = dict(opening_frames=5, first_value=dict(at=4, visual="Two paths diverge"),
                     promises=[main, extra])
        self.data = dict(width=64, height=96, fps=30, frames=30, story=story,
                         shots=[dict(at=0, visual="Follow the trace")])
        self.assertEqual(json.loads(self.run_edit())["story"], story)
        for field, bad in [("opening_frames", True), ("opening_frames", 31), ("promises", []),
                           ("first_value", dict(at=0, visual=" ")), ("promises", [dict(main, open=5)]),
                           ("promises", [main, dict(extra, close=6)]), ("promises", [dict(main, close=30)]),
                           ("promises", [dict(main, close="word:1")]), ("promises", [dict(main, evidence="")]),
                           ("promises", [dict(main, close=None)])]:
            self.data["story"] = dict(story, **{field: bad})
            self.save()
            with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                edit.compile_edit(self.spec)

    def test_rights_and_isolation(self):
        self.data["assets"]["a.png"]["rights"] = "pending"
        self.assertIn("rights", self.run_edit(fail=True))
        self.data["assets"]["a.png"]["rights"] = "owned"
        other = self.root / "other.mp4"
        other.write_bytes(b"external")
        (self.job / "linked.mp4").symlink_to(other)
        for name in ["linked.mp4", "../other.mp4", str(other), "missing.mp4"]:
            self.data["shots"][0]["uses"] = [name]
            self.data["assets"][name] = dict(rights="owned", evidence="test")
            self.save()
            with self.subTest(name=name), self.assertRaises(ValueError):
                edit.compile_edit(self.spec)
        self.assertEqual(other.read_bytes(), b"external")

    def test_stills_editor_rejects_omitted_media(self):
        self.data["shots"][1]["uses"] = ["a.png"]
        timeline = self.job / "timeline.json"
        timeline.write_text(self.run_edit())
        out = self.job / "must-not-render.mp4"
        proc = subprocess.run([sys.executable, "-B", TOOLS / "compose.py", timeline, out],
                              text=True, capture_output=True, timeout=30)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Stills only", proc.stderr)
        self.assertFalse(out.exists())

    def test_silent_motion(self):
        self.data = dict(width=64, height=96, fps=24, frames=36,
                         shots=[dict(at=0, visual="Diagram"), dict(at=12, visual="Trace the path")])
        self.assertEqual(json.loads(self.run_edit())["shots"][1]["frames"], 24)
        self.assertIn("caption_ends", self.run_edit("--srt", fail=True))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "optional FFmpeg tools")
    def test_round_trip(self):
        for name, color in [("a.png", "red"), ("b.png", "blue")]:
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i",
                            f"color={color}:s=64x96", "-frames:v", "1", self.job / name], check=True)
        with wave.open(str(self.job / "mix.wav"), "wb") as audio:
            audio.setparams((1, 2, 48000, 0, "NONE", "NONE"))
            audio.writeframes(bytes(96000))
        timeline = self.job / "timeline.json"
        timeline.write_text(self.run_edit())
        out = self.job / "test.mp4"
        subprocess.run([sys.executable, "-B", TOOLS / "compose.py", timeline, out],
                       check=True, capture_output=True, timeout=30)
        result = json.loads(self.run_edit("--check", out.name))
        self.assertEqual(result["frames"], 30)
        self.assertEqual(result["audio_tracks"], 1)
        self.assertEqual(result["sha256"], edit.digest(out))
        for field, wrong in [("width", 96), ("fps", 29), ("frames", 31)]:
            original = self.data[field]
            self.data[field] = wrong
            self.assertIn("Wrong", self.run_edit("--check", out.name, fail=True))
            self.data[field] = original
        for key in ["audio", "words", "caption_ends"]:
            del self.data[key]
        self.data["shots"][1]["at"] = 17
        self.assertIn("tracks", self.run_edit("--check", out.name, fail=True))
        timeline.write_text(self.run_edit())
        silent = self.job / "silent.mp4"
        subprocess.run([sys.executable, "-B", TOOLS / "compose.py", timeline, silent],
                       check=True, capture_output=True, timeout=30)
        self.assertEqual(json.loads(self.run_edit("--check", silent.name))["audio_tracks"], 0)
