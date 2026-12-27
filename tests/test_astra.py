"""The Astra step, run against a stand-in for Codex. No network and no real model is used."""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from helpers import Case, FFMPEG, TOOLS
import astra

FAKE = '''#!{python}
import json, os, pathlib, sys
args = sys.argv[1:]
here = pathlib.Path(args[args.index("-C") + 1])
plan = json.loads(pathlib.Path({plan!r}).read_text())
pathlib.Path({seen!r}).write_text(json.dumps(dict(args=args, files=sorted(p.name for p in here.iterdir()),
    key="OPENAI_API_KEY" in os.environ or "CODEX_API_KEY" in os.environ)))
if plan.get("exit"):
    print(json.dumps(dict(type="turn.failed", error=dict(message="usage limit reached"))))
    sys.exit(plan["exit"])
for modes in plan["reads"]:
    a, b = plan["heard"]
    content = [dict(type="text", text=json.dumps(dict(audio_status="present" if b else "pending")))]
    if "frames" in modes:
        content += [dict(type="text", text="Frame at 0.0 seconds."), dict(type="image", data="x")]
    if "audio" in modes and b:
        content += [dict(type="text", text=f"Audio [{{a:.3f}}s, {{b:.3f}}s]"), dict(type="audio", data="x")]
    print(json.dumps(dict(type="item.completed", item=dict(type="mcp_tool_call", server="codex_apps", status="completed",
        tool="video_understanding.video_view", arguments=dict(source_ref="x", modalities=modes), result=dict(content=content)))))
print(json.dumps(dict(type="turn.completed", usage=dict(input_tokens=5))))
pathlib.Path(args[args.index("-o") + 1]).write_text(json.dumps(plan["answer"]))
'''


def note(**kw):
    return dict(dict(at=1.0, kind="caption", problem="late", suggestion="move", target=1.05, confidence="high"), **kw)


@unittest.skipUnless(FFMPEG, "needs ffmpeg")
class Astra(Case):
    def setUp(self):
        super().setUp()
        self.data = self.base / "data"
        self.tool("studio.py", "init", "alpha")
        self.tool("studio.py", "episode", "alpha", "ice")
        self.job = self.data / "alpha/episodes/ice-v1"
        self.video(self.job / "cut.mp4")
        (self.job / "words.json").write_text(json.dumps([dict(display="Ice", start=0.2, end=0.5),
                                                         dict(display="floats", start=1.0, end=1.4)]))
        self.plan, self.seen = self.base / "plan.json", self.base / "seen.json"
        folder = self.base / "bin"
        folder.mkdir()
        (folder / "codex").write_text(FAKE.format(python=sys.executable, plan=str(self.plan), seen=str(self.seen)))
        (folder / "codex").chmod(0o755)
        env = patch.dict(os.environ, PATH=f"{folder}{os.pathsep}{os.environ['PATH']}", OPENAI_API_KEY="synthetic")
        env.start()
        self.addCleanup(env.stop)
        self.reply()

    def reply(self, reads=(("frames", "audio"),), notes=(), watched=True, listened=True, heard=(0, 2.1), **kw):
        self.plan.write_text(json.dumps(dict(reads=[list(r) for r in reads], heard=heard, answer=dict(
            watched_all=watched, listened_all=listened, summary="ok", notes=list(notes)), **kw)))

    def allow(self):
        self.tool("studio.py", "decide", "alpha", "astra", "approve", "--question", "May Astra listen?", "--option", "Yes", "--evidence", "test")

    def ask(self, *args, mode="draft", media="cut.mp4", **kw):
        return self.tool("astra.py", mode, self.job, media, *args, **kw)

    def test_needs_the_owners_yes_before_anything_is_sent(self):
        self.ask(fail=True)
        self.assertFalse(self.seen.exists())

    def test_notes_line_up_with_words_and_nothing_else_changes(self):
        self.allow()
        self.reply(notes=[note(), note(target=2.0), note(target=None)])
        cut = (self.job / "cut.mp4").read_bytes()
        out = self.ask("--words", "words.json")
        self.assertEqual((out["status"], out["watched"], out["heard"], out["report"]), ("checked", True, True, "astra/draft-1.json"))
        close, far, none = out["notes"]
        self.assertEqual((close["cue"], close["frame"], close["nearest_word"]["off_by"]), ("word:2", 32, 0.05))
        self.assertIsNone(far["cue"])
        self.assertNotIn("frame", none)
        seen = json.loads(self.seen.read_text())
        self.assertFalse(seen["key"])  # plan allowance only, never an API key
        self.assertIn("words.json", seen["files"])
        self.assertEqual((self.job / "cut.mp4").read_bytes(), cut)
        self.assertEqual(list((self.job / "scratch").iterdir()), [])
        self.ask("--words", "words.json", "--blind")
        self.assertNotIn("words.json", json.loads(self.seen.read_text())["files"])

    def test_two_draft_rounds_then_ask(self):
        self.allow()
        self.ask()
        self.ask()
        self.assertIn("2 draft rounds", self.ask(fail=True))
        self.assertEqual(self.ask("--extra-round", "chat")["round"], 3)

    def test_the_models_word_is_not_enough(self):
        self.allow()
        self.reply(reads=[["frames"]])
        out = self.ask(codes=(3,))
        self.assertEqual((out["status"], out["heard"]), ("not checked", False))
        self.reply(listened=False)
        self.assertFalse(self.ask(codes=(3,))["heard"])

    def test_pending_or_partial_sound_is_not_heard(self):
        self.allow()
        self.reply(heard=(0, 0))  # asked for, never returned
        out = self.ask(codes=(3,))
        self.assertEqual((out["heard"], out["evidence"]["audio_requests"], out["evidence"]["audio_reads"]), (False, 1, 0))
        self.reply(heard=(0, 1))
        out = self.ask(codes=(3,))
        self.assertIn("50%", out["reason"])
        self.assertEqual(astra.covered([(0, 1), (0.5, 1.5), (3, 9)], 4), 0.625)

    def test_usage_limit_or_missing_codex_is_not_checked(self):
        self.allow()
        self.reply(exit=1)
        out = self.ask(codes=(3,))
        self.assertIn("usage limit", out["reason"])
        self.assertFalse((self.job / "astra").exists())
        with patch.object(astra.shutil, "which", return_value=None):
            self.assertIsNone(astra.tools()["codex"])

    def test_paths_stay_inside_the_episode(self):
        self.allow()
        self.ask(media="../../profile.json", fail=True)
        self.assertFalse(self.seen.exists())

    def test_voice_review_gets_a_blank_picture(self):
        self.allow()
        self.tone(self.job / "take.wav")
        self.reply(reads=[["audio"]], watched=False)
        self.assertEqual(self.ask(mode="voice", media="take.wav")["status"], "checked")
        self.assertIn("review.mp4", json.loads(self.seen.read_text())["files"])

    def test_only_a_matching_heard_report_passes_listening(self):
        self.allow()
        self.video(self.job / "master.mp4", size="96x54")  # not the same file as cut.mp4
        self.tool("verify.py", "qa", "init", self.job, "master.mp4", codes=(0, 1, 3))
        def judge(item, report, **kw):
            return self.tool("verify.py", "qa", "judge", self.job, item, "pass", "--heard-by", "astra",
                             "--review", report, "--evidence", "listened", codes=(0, 1, 3), **kw)
        self.ask()  # a review of another file
        self.assertIn("different cut", judge("narration", "astra/draft-1.json", fail=True))
        self.reply(notes=[note(kind="sound-effect", problem="hit is late")])
        self.ask(mode="final", media="master.mp4")
        self.assertIn("hit is late", judge("audio-mix", "astra/final-1.json", fail=True))
        self.assertNotIn("narration", judge("narration", "astra/final-1.json")["unchecked"])
        self.reply(reads=[["frames"]])
        self.ask(mode="final", media="master.mp4", codes=(3,))
        self.assertIn("did not hear", judge("narration", "astra/final-2.json", fail=True))


if __name__ == "__main__":
    unittest.main()
