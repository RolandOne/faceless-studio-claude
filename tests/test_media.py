"""Word timing, captions, audio, clipping, HTML rendering, verification and the quality ledger.
All media is generated here from test patterns and tones."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from helpers import Case, FFMPEG, REPO, TOOLS, chrome
import captions
import words

PAGE = """<!doctype html><meta charset=utf8><style>html,body{margin:0;background:#123}</style>
<canvas id=c width=160 height=284></canvas><script>
const x=document.getElementById('c').getContext('2d');
window.renderFrame=(f,fps)=>{x.fillStyle='#123';x.fillRect(0,0,160,284);
x.fillStyle='#9cf';x.fillRect(20+f*2,100,60,60);};</script>"""
DRIFT = PAGE.replace("20+f*2", "20+(window.n=(window.n||0)+1)*2")


class Timing(Case):
    def write(self, name, value):
        path = self.base / name
        path.write_text(value if isinstance(value, str) else json.dumps(value))
        return path

    def test_convert_every_supported_source(self):
        whisper_cpp = {"transcription": [
            {"text": "[_BEG_]", "offsets": {"from": 0, "to": 0}},
            {"text": " Why", "offsets": {"from": 50, "to": 240}},
            {"text": " glac", "offsets": {"from": 250, "to": 400}},
            {"text": "iers", "offsets": {"from": 400, "to": 520}},
            {"text": "?", "offsets": {"from": 520, "to": 530}}]}
        self.assertEqual(words.convert(self.write("a.json", whisper_cpp)),
                         [dict(display="Why", start=0.05, end=0.24), dict(display="glaciers?", start=0.25, end=0.53)])
        whisper = {"segments": [{"words": [{"word": " Look", "start": 0.0, "end": 0.3}, {"word": " up.", "start": 0.3, "end": 0.6}]}]}
        self.assertEqual([w["display"] for w in words.convert(self.write("b.json", whisper))], ["Look", "up."])
        edge = "\n".join(json.dumps(e) for e in [
            {"type": "WordBoundary", "offset": 1000000, "duration": 2000000, "text": "Ice"},
            {"type": "SentenceBoundary", "offset": 0, "duration": 9, "text": "Ice floats"},
            {"type": "WordBoundary", "offset": 3500000, "duration": 2500000, "text": "floats"}])
        self.assertEqual(words.convert(self.write("c.jsonl", edge)),
                         [dict(display="Ice", start=0.1, end=0.3), dict(display="floats", start=0.35, end=0.6)])
        srt = "1\n00:00:00,100 --> 00:00:00,300\nIce\n\n2\n00:00:00,350 --> 00:00:00,600\nfloats\n"
        self.assertEqual(words.convert(self.write("d.srt", srt))[1], dict(display="floats", start=0.35, end=0.6))
        vtt = "WEBVTT\n\n00:00.100 --> 00:00.300\nIce\n"
        self.assertEqual(words.convert(self.write("e.vtt", vtt))[0]["end"], 0.3)
        self.assertIn("word timestamps", self.tool("words.py", "convert", self.write("f.json", {"segments": [{"text": "x"}]}), fail=True))

    def test_align_keeps_script_spelling_on_measured_times(self):
        script = self.write("script.txt", "Why do glaciers move 30 metres a year?")
        heard = self.write("heard.json", [dict(word=w, start=i * 0.4, end=i * 0.4 + 0.3) for i, w in
                                          enumerate("why do glaziers move thirty meters a year".split())])
        out, stats = words.align(script, words.convert(heard))
        self.assertEqual([w["display"] for w in out], "Why do glaciers move 30 metres a year?".split())
        self.assertEqual((out[0]["start"], out[1]["start"], out[-1]["end"]), (0.0, 0.4, 3.1))
        self.assertEqual(stats["unmatched"], 3)
        self.assertTrue(out[2].get("estimated") and not out[0].get("estimated"))
        self.assertTrue(all(a["end"] <= b["start"] and a["start"] < a["end"] for a, b in zip(out, out[1:])))

    def test_phrases_and_lint(self):
        timed = [dict(display=w, start=i * 0.3, end=i * 0.3 + 0.25) for i, w in
                 enumerate("Why does ice float? Water gets lighter when it freezes.".split())]
        self.assertEqual(words.phrases(timed), [4, 8, 10])
        self.assertEqual(words.phrases(timed, max_words=2, max_chars=40), [2, 4, 6, 8, 10])
        script = self.write("s.txt", "Why does ice float? " + "and " * 40 + "it floats in 1912.")
        report = self.tool("words.py", "lint", script, "--seconds", "1", "5")
        self.assertEqual((report["first_sentence_words"], report["numbers_to_verify"]), (4, ["1912."]))
        self.assertEqual(len(report["notes"]), 2)

    @unittest.skipUnless(FFMPEG, "needs ffmpeg")
    def test_estimate_uses_only_voiced_time(self):
        audio = self.base / "v.wav"
        self.speechlike(audio, 3.0)
        script = self.write("s.txt", "one two three four five six")
        out = self.tool("words.py", "estimate", script, audio)
        self.assertEqual(len(out), 6)
        self.assertTrue(all(w["estimated"] for w in out))
        self.assertTrue(all(a["end"] <= b["start"] for a, b in zip(out, out[1:])))
        self.assertGreater(out[0]["start"], 0.1)  # the recording starts with a gap
        self.assertLessEqual(out[-1]["end"], 3.01)

    def test_caption_files(self):
        timed = self.write("w.json", [dict(display=w, start=i * 0.5, end=i * 0.5 + 0.4) for i, w in
                                      enumerate("Why does ice float? It expands.".split())])
        ends = self.write("ends.json", [4, 6])
        srt = self.tool("captions.py", "srt", timed, "--ends", ends)
        self.assertIn("1\n00:00:00,000 --> 00:00:01,900\nWhy does ice float?\n", srt)
        self.assertIn("2\n00:00:02,000 --> 00:00:02,900\nIt expands.", srt)
        self.assertTrue(self.tool("captions.py", "vtt", timed, "--ends", ends).startswith("WEBVTT\n\n1\n00:00:00.000 --> "))
        style = self.write("style.json", dict(active="#FF0000", uppercase=True, size=50))
        ass = self.tool("captions.py", "ass", timed, "--width", "1080", "--height", "1920", "--ends", ends, "--style", style)
        events = [l for l in ass.splitlines() if l.startswith("Dialogue")]
        self.assertEqual(len(events), 6)  # one state per word
        self.assertIn("0:00:00.50,0:00:01.00,Cap,WHY {\\c&H000000FF&}DOES{\\c&H00FFFFFF&} ICE FLOAT?", events[1])
        self.assertIn("PlayResY: 1920", ass)
        auto = self.tool("captions.py", "srt", timed)
        self.assertEqual(auto.count("-->"), 2)
        self.assertIn("finish on the last word", self.tool("captions.py", "srt", timed, "--ends", self.write("bad.json", [4, 5]), fail=True))
        self.assertIn("Unknown style key", self.tool("captions.py", "srt", timed, "--style", self.write("x.json", {"glow": 1}), fail=True))


@unittest.skipUnless(FFMPEG, "needs ffmpeg")
class Media(Case):
    def test_audio_measure_normalise_mix_bed(self):
        voice, bed, hit = self.base / "voice.wav", self.base / "bed.wav", self.base / "hit.wav"
        self.speechlike(voice, 4.0)
        self.tone(hit, 0.2, 90)
        made = self.tool("audio.py", "bed", bed, "6")
        self.assertEqual((made["rights"], made["seconds"]), ("original", 6.0))
        self.assertIn("exists", self.tool("audio.py", "bed", bed, "6", fail=True))
        norm = self.tool("audio.py", "normalize", voice, self.base / "norm.wav", "--lufs", "-16")
        self.assertAlmostEqual(norm["after"]["integrated_lufs"], -16, delta=1.0)
        mix = self.tool("audio.py", "mix", voice, self.base / "mix.wav", "--music", bed, "--sfx", f"{hit}@1.5", "--lufs", "-14", "--peak", "-1")
        self.assertAlmostEqual(mix["after"]["integrated_lufs"], -14, delta=1.0)
        self.assertLessEqual(mix["after"]["true_peak_dbtp"], -0.9)
        self.assertTrue(mix["ducked"])
        seconds = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                                 "csv=p=0", self.base / "mix.wav"], text=True))
        self.assertAlmostEqual(seconds, 4.4, delta=0.05)  # voice plus tail, not the longer bed
        pic = self.tool("audio.py", "picture", self.base / "mix.wav", self.base / "mix.png")
        self.assertTrue(Path(pic["output"]).stat().st_size > 1000)
        self.assertIn("file@seconds", self.tool("audio.py", "mix", voice, self.base / "m2.wav", "--sfx", "hit.wav", fail=True))

    def test_clip_needs_permission_and_records_provenance(self):
        src = self.base / "talk.mp4"
        self.video(src, seconds=4, size="320x180")
        self.assertIn("required", self.tool("clip.py", "cut", src, self.base / "c.mp4", "--in", "1", "--out", "3", fail=True))
        self.assertIn("right to use", self.tool("clip.py", "cut", src, self.base / "c.mp4", "--in", "1", "--out", "3",
                                                "--rights", "found-online", "--evidence", "x", fail=True))
        self.assertIn("does not download", self.tool("clip.py", "probe", "https://example.invalid/video.mp4", fail=True))
        self.assertFalse((self.base / "c.mp4").exists())
        out = self.tool("clip.py", "cut", src, self.base / "c.mp4", "--in", "1", "--out", "3", "--rights", "permitted",
                        "--evidence", "written permission, fixture", "--speaker", "Test", "--layout", "fit",
                        "--width", "180", "--height", "320", "--snap")
        info = self.tool("clip.py", "probe", self.base / "c.mp4")
        self.assertEqual((info["width"], info["height"], info["audio"]), (180, 320, 1))
        self.assertAlmostEqual(info["seconds"], out["source_out"] - out["source_in"], delta=0.1)
        book = json.loads((self.base / "clips.json").read_text())
        self.assertEqual((book[0]["rights"], book[0]["layout"], len(book[0]["edges"])), ("permitted", "fit", 2))
        self.assertEqual(book[0]["source_sha256"], out["source_sha256"])
        crop = self.tool("clip.py", "cut", src, self.base / "d.mp4", "--in", "0", "--out", "1", "--rights", "owned",
                         "--evidence", "own recording", "--layout", "crop", "--width", "90", "--height", "160", "--centre", "0.2")
        self.assertEqual(len(json.loads((self.base / "clips.json").read_text())), 2)
        self.assertIn("new MP4", self.tool("clip.py", "cut", src, self.base / "d.mp4", "--in", "0", "--out", "1",
                                          "--rights", "owned", "--evidence", "e", fail=True))
        self.assertIsInstance(self.tool("clip.py", "scenes", src), list)

    def test_snap_finds_the_quiet_point(self):
        src = self.base / "s.wav"
        self.speechlike(src, 3.0)  # silent from 1.6 s to 1.9 s
        out = self.tool("clip.py", "snap", src, "2.0")
        self.assertTrue(out["silent"])
        self.assertTrue(1.6 <= out["snapped"] <= 1.9, out)

    def test_compose_moves_and_clips(self):
        self.colour(self.base / "a.png", "red", "320x180")
        self.video(self.base / "c.mp4", seconds=1, size="64x64", audio=False)
        spec = self.base / "timeline.json"
        spec.write_text(json.dumps(dict(width=96, height=160, fps=20, shots=[
            dict(image="a.png", frames=10, motion="zoom-in"), dict(clip="c.mp4", start=0.2, frames=30),
            dict(image="a.png", seconds=0.5, motion="pan-left")])))
        out = self.tool("compose.py", spec, self.base / "o.mp4")
        self.assertEqual(out["frames"], 50)  # the clip is held on its last frame to fill its span
        check = self.tool("verify.py", "check", self.base / "o.mp4", "--width", "96", "--height", "160", "--fps", "20",
                          "--frames", "50", "--silent", codes=(0, 3))
        self.assertEqual(check["counts"]["fail"], 0, check["rows"])
        spec.write_text(json.dumps(dict(width=96, height=160, fps=20, shots=[dict(image="a.png", frames=5, motion="spin")])))
        self.assertIn("Unknown motion", self.tool("compose.py", spec, self.base / "p.mp4", fail=True))

    def test_export_check_catches_real_faults(self):
        good = self.base / "good.mp4"
        self.video(good, seconds=2, size="128x72")
        ok = self.tool("verify.py", "check", good, "--width", "128", "--height", "72", "--fps", "30",
                       "--min-seconds", "1", "--max-seconds", "3", codes=(0, 3))
        self.assertEqual(ok["counts"]["fail"], 0, ok["rows"])
        self.assertEqual(ok["verdict"], "incomplete")  # codec and loudness targets were not given, so not a pass
        self.assertIn("Nobody has looked", ok["scope"])
        bad = self.tool("verify.py", "check", good, "--preset", "short", "--fps", "25", "--lufs", "-14", "--min-seconds", "30", codes=(1,))
        failed = {r["check"] for r in bad["rows"] if r["result"] == "fail"}
        self.assertTrue({"width", "height", "fps", "duration", "loudness"} <= failed, failed)
        black = self.base / "black.mp4"
        self.ff("-f", "lavfi", "-i", "color=black:s=128x72:r=30:d=2", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", black)
        rows = {r["check"]: r["result"] for r in self.tool("verify.py", "check", black, codes=(1,))["rows"]}
        self.assertEqual((rows["no-black-stretch"], rows["audio-audible"], rows["faststart"]), ("fail", "fail", "fail"))
        silent = self.tool("verify.py", "check", good, codes=(1,), *["--silent"])
        self.assertIn("audio-tracks", {r["check"] for r in silent["rows"] if r["result"] == "fail"})

    def test_seams_finds_a_single_frame_flash(self):
        clean, flash = self.base / "clean.mp4", self.base / "flash.mp4"
        self.ff("-f", "lavfi", "-i", "color=navy:s=64x36:r=30:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", clean)
        self.ff("-f", "lavfi", "-i", "color=navy:s=64x36:r=30:d=2", "-vf",
                "drawbox=enable='eq(n,30)':color=white:t=fill", "-c:v", "libx264", "-pix_fmt", "yuv420p", flash)
        self.assertEqual(self.tool("verify.py", "seams", clean)["single_frame_flashes"], [])
        out = self.tool("verify.py", "seams", flash, codes=(1,))
        self.assertEqual(out["single_frame_flashes"], [1.0])
        self.assertEqual(out["verdict"], "fail")

    def test_brand_previews(self):
        self.colour(self.base / "banner.png", "teal", "2560x1440")
        self.colour(self.base / "avatar.png", "orange", "800x800")
        self.colour(self.base / "thumb.png", "purple", "640x360")
        banner = self.tool("brand.py", "banner", self.base / "banner.png", self.base / "b")
        self.assertEqual(sorted(banner["previews"]), ["desktop", "mobile", "tablet", "tv"])
        avatar = self.tool("brand.py", "avatar", self.base / "avatar.png", self.base / "a")
        self.assertTrue((self.base / "a/avatar-32.png").is_file())
        self.assertEqual(len(avatar["notes"]), 1)
        thumb = self.tool("brand.py", "thumbnail", self.base / "thumb.png", self.base / "t")
        self.assertIn("640x360", thumb["notes"][0])
        self.assertIn("new preview folder", self.tool("brand.py", "avatar", self.base / "avatar.png", self.base / "a", fail=True))

    def test_doctor_reports_without_installing(self):
        report = self.tool("doctor.py")
        self.assertTrue(report["tools"]["ffmpeg"]["found"])
        self.assertTrue(all("fallback" in v for v in report["tools"].values()))
        self.assertIn("owner's recorded approval", report["rule"])
        for engine in ("edge-tts", "say", "piper"):  # nothing may fall back to these
            self.assertIn("only if the owner asks", report["tools"][engine]["needed_for"])
        self.assertFalse([k for k, v in report["tools"].items() if v["fallback"].startswith(("say", "edge-tts", "piper"))])


@unittest.skipUnless(FFMPEG and chrome(), "needs ffmpeg and a local Chrome")
class Rendered(Case):
    def test_html_render_is_frame_exact_and_deterministic(self):
        page = self.base / "page.html"
        page.write_text(PAGE)
        self.tone(self.base / "a.wav", 0.8)
        probe = self.tool("render_html.py", "probe", page, "--width", "160", "--height", "284", "--frames", "30")
        self.assertTrue(probe["deterministic"])
        out = self.tool("render_html.py", "render", page, self.base / "o.mp4", "--width", "160", "--height", "284",
                        "--fps", "30", "--frames", "30", "--audio", self.base / "a.wav")
        self.assertEqual(out["frames"], 30)
        check = self.tool("verify.py", "check", self.base / "o.mp4", "--width", "160", "--height", "284", "--fps", "30",
                          "--frames", "30", codes=(0, 1, 3))
        rows = {r["check"]: r["result"] for r in check["rows"]}
        self.assertEqual([rows[k] for k in ("frame-count", "width", "fps", "audio-sync-length", "faststart")], ["pass"] * 5)
        self.assertIn("new MP4", self.tool("render_html.py", "render", page, self.base / "o.mp4", "--width", "160",
                                          "--height", "284", "--frames", "3", fail=True))
        still = self.tool("render_html.py", "still", page, self.base / "s.png", "--width", "160", "--height", "284", "--frame", "12")
        self.assertEqual(Path(still["output"]).read_bytes()[:4], b"\x89PNG")
        drift = self.base / "drift.html"
        drift.write_text(DRIFT)
        self.assertEqual(self.tool("render_html.py", "probe", drift, "--width", "160", "--height", "284", "--frames", "30",
                                   codes=(1,))["deterministic"], False)
        broken = self.base / "broken.html"
        broken.write_text("<script>window.renderFrame=()=>{throw new Error('boom')}</script>")
        self.assertIn("boom", self.tool("render_html.py", "still", broken, self.base / "b.png", "--width", "64", "--height", "64", fail=True))

    def test_scene_template_renders(self):
        scene = self.base / "scene"
        scene.mkdir()
        template = REPO / "skills/studio-motion-graphics/assets/scene.html"
        (scene / "index.html").write_text(template.read_text())
        (scene / "data.js").write_text("const SCENE=" + json.dumps(dict(width=180, height=320, fps=30, frames=20, words=[],
                                       shots=[dict(at=0, frames=10, kind="title", text="Ice"), dict(at=10, frames=10, text="Floats")])))
        self.assertTrue(self.tool("render_html.py", "probe", scene / "index.html", "--width", "180", "--height", "320",
                                  "--frames", "20")["deterministic"])

    def test_burned_captions_change_the_picture(self):
        self.video(self.base / "v.mp4", seconds=2, size="320x568")
        timed = self.base / "w.json"
        timed.write_text(json.dumps([dict(display=w, start=0.2 + i * 0.4, end=0.5 + i * 0.4) for i, w in enumerate("Ice floats on water".split())]))
        style = self.base / "style.json"
        style.write_text(json.dumps(dict(size=28, stroke_width=4, margin=10)))
        out = self.tool("captions.py", "burn", self.base / "v.mp4", timed, self.base / "c.mp4", "--mode", "chrome", "--style", style)
        self.assertEqual((out["mode"], out["burned"]), ("chrome", True))
        frames = lambda p: subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                                                    "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", p], text=True).strip()
        self.assertEqual(frames(self.base / "c.mp4"), frames(self.base / "v.mp4"))
        def grab(src, at, name):
            self.ff("-ss", at, "-i", src, "-frames:v", "1", "-vf", "crop=320:120:0:290,scale=32:12,format=gray", "-f", "rawvideo", self.base / name)
            return (self.base / name).read_bytes()
        during = sum(abs(a - b) for a, b in zip(grab(self.base / "v.mp4", "0.8", "a.raw"), grab(self.base / "c.mp4", "0.8", "b.raw")))
        before = sum(abs(a - b) for a, b in zip(grab(self.base / "v.mp4", "0.05", "c.raw"), grab(self.base / "c.mp4", "0.05", "d.raw")))
        self.assertGreater(during, 20 * max(before, 50))  # caption pixels appear only while words are spoken
        soft = self.tool("captions.py", "burn", self.base / "v.mp4", timed, self.base / "s.mp4", "--mode", "soft")
        self.assertEqual(soft["burned"], False)
        self.assertIn("not visible pixels", soft["note"])
        streams = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", self.base / "s.mp4"], text=True)
        self.assertIn("subtitle", streams)


@unittest.skipUnless(FFMPEG and chrome(), "needs ffmpeg and a local Chrome")
class Pipeline(Case):
    """A whole synthetic episode: approvals, timing, picture, sound, captions, checks, quality ledger, delivery."""

    def test_synthetic_episode_end_to_end(self):
        s = lambda *a, **k: self.tool("studio.py", *a, **k)
        s("init", "demo")
        name = s("episode", "demo", "ice", "--format", "short")["episode"]
        job = self.base / "data/demo/episodes" / name
        ep = lambda *a: [x for x in ("demo", name, *a)]
        (job / "script.txt").write_text("Why does ice float? Water gets lighter when it freezes.")
        (job / "brief.md").write_text("Done when: the answer is on screen.")
        self.speechlike(job / "voice.wav", 3.0)
        decide = lambda kind, f: s("decide", "demo", kind, "approve", "--episode", name, "--question", "Approve?", "--evidence", "fixture", "--file", f)
        decide("script", "script.txt")
        decide("voice", "voice.wav")
        s("progress", *ep("voice", "done"))
        # timing
        timed = self.tool("words.py", "estimate", job / "script.txt", job / "voice.wav")
        (job / "words.json").write_text(json.dumps(timed))
        ends = self.tool("words.py", "phrases", job / "words.json")
        # sound
        self.tool("audio.py", "bed", job / "assets/bed.wav", "5")
        mix = self.tool("audio.py", "mix", job / "voice.wav", job / "mix.wav", "--music", job / "assets/bed.wav", "--lufs", "-14")
        frames = 102  # 3.4 s of mix at 30 fps
        # plan
        (job / "assets/page.html").write_text(PAGE)
        for f, source in (("assets/bed.wav", "audio.py bed"), ("assets/page.html", "written for this test")):
            s("asset", *ep(f), "--rights", "original", "--source", source, "--evidence", "fixture")
        (job / "edit.json").write_text(json.dumps(dict(
            width=160, height=284, fps=30, frames=frames, audio="mix.wav", words="words.json", caption_ends=ends,
            assets={"mix.wav": dict(rights="original", evidence="assets.json"),
                    "assets/page.html": dict(rights="original", evidence="assets.json")},
            shots=[dict(at=0, visual="Question", uses=["assets/page.html"]), dict(at="word:5", visual="Answer", uses=["assets/page.html"])])))
        plan = self.tool("edit.py", job / "edit.json")
        (job / "timeline.json").write_text(json.dumps(plan))
        self.assertEqual(sum(shot["frames"] for shot in plan["shots"]), frames)
        srt = self.tool("edit.py", job / "edit.json", "--srt")
        self.assertEqual(srt.count("-->"), len(ends))
        # picture, captions
        self.tool("render_html.py", "render", job / "assets/page.html", job / "picture.mp4", "--width", "160", "--height", "284",
                  "--frames", frames, "--audio", job / "mix.wav")
        style = job / "caption-style.json"
        style.write_text(json.dumps(dict(size=16, stroke_width=3, margin=6)))
        self.tool("captions.py", "burn", job / "picture.mp4", job / "words.json", job / "master.mp4", "--mode", "chrome", "--style", style)
        # the render matches the plan
        checked = self.tool("edit.py", job / "edit.json", "--check", "master.mp4")
        self.assertEqual((checked["frames"], checked["audio_tracks"]), (frames, 1))
        # quality ledger
        target = ["--width", "160", "--height", "284", "--fps", "30", "--frames", frames, "--lufs", "-14",
                  "--spec", self.spec(job)]
        qa = self.tool("verify.py", "qa", "init", job, "master.mp4", *target, codes=(3,))
        self.assertEqual(qa["verdict"], "incomplete")
        self.assertNotIn("export", qa["unchecked"])  # measured and passed
        self.assertEqual(len(qa["unchecked"]), 15)   # everything a person must judge is still open
        self.assertIn("unchecked", (job / "quality-report.md").read_text())
        sheet = self.tool("verify.py", "sheet", job / "master.mp4", job / "review-1", "--count", "6", "--timeline", job / "timeline.json",
                          "--safe", "10", "40", "6", "20")
        self.assertTrue((job / "review-1/contact-sheet.jpg").stat().st_size > 2000)
        self.assertTrue(any(f["near_cut"] for f in sheet["frames"]))
        judge = lambda item, status, *extra, **k: self.tool("verify.py", "qa", "judge", job, item, status, "--evidence", "fixture evidence", *extra, **k)
        self.assertIn("needs at least one --frame", judge("composition", "pass", fail=True))
        self.assertIn("not in that frame index", judge("composition", "pass", "--frame", "review-1/frame-99.jpg", fail=True))
        self.assertIn("only measurements", judge("export", "pass", fail=True))
        self.assertIn("listening pass needs", judge("audio-mix", "pass", fail=True))
        self.assertIn("fresh transcript", judge("narration", "pass", "--heard-by", "transcript", fail=True))
        self.assertIn("Give the fix", judge("hook", "fix", fail=True))
        out = judge("hook", "fix", "--frame", "review-1/frame-01.jpg", "--fix", "visuals: add the question to frame one", codes=(1,))
        self.assertEqual(out["to_fix"], ["hook"])
        for item in ("hook", "retention", "visual-quality", "animation", "composition", "caption-timing", "mobile-readability", "brand"):
            judge(item, "pass", "--frame", "review-1/frame-02.jpg", codes=(0, 3))
        for item in ("script", "facts", "originality", "brief", "rights"):
            judge(item, "pass", codes=(0, 3))
        out = judge("narration", "pass", "--heard-by", "owner", codes=(3,))
        self.assertEqual(out["unchecked"], ["audio-mix"])  # still honest about what nobody heard
        self.assertEqual(judge("audio-mix", "pass", "--heard-by", "owner")["verdict"], "pass")
        # delivery gates
        s("progress", *ep("qa", "done"))
        self.assertEqual(s("progress", *ep("delivered", "done"))["stages"]["delivered"], "done")
        # a new cut voids the old evidence
        (job / "master.mp4").write_bytes((job / "master.mp4").read_bytes() + b"\0")
        self.assertIn("master changed", judge("brand", "pass", "--frame", "review-1/frame-02.jpg", fail=True))

    def spec(self, job):
        path = job / "targets.json"
        path.write_text(json.dumps(dict(video_codec="h264", pix_fmt="yuv420p", sample_rate=48000, channels=2,
                                        min_seconds=3, max_seconds=4, lufs_tolerance=1.5)))
        return path


if __name__ == "__main__":
    unittest.main()
