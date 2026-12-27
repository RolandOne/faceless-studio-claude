"""Narration takes: recording against a stand-in service, comparing with the script and patching one line.
No network is used and nothing is paid for."""
import array
import base64
import json
import os
import socket
import struct
import subprocess
import threading
import unittest
from unittest.mock import patch
import wave

from helpers import Case, FFMPEG, TOOLS
import voice
import wire

SCRIPT = "Why is the sea salty? Rivers carry salt from rocks. The water leaves, but the salt stays."


class FakeService(threading.Thread):
    """Speaks just enough of the server side of the protocol to exercise the client."""
    def __init__(self, sock, status="completed", error=None):
        super().__init__(daemon=True)
        self.sock, self.status, self.error, self.got, self.head = sock, status, error, [], b""

    def read(self, n):
        data = b""
        while len(data) < n:
            part = self.sock.recv(n - len(data))
            if not part:
                raise EOFError
            data += part
        return data

    def receive(self):
        size = self.read(2)[1] & 127
        size = struct.unpack(">H", self.read(2))[0] if size == 126 else struct.unpack(">Q", self.read(8))[0] if size == 127 else size
        mask = self.read(4)
        return json.loads(bytes(b ^ mask[i % 4] for i, b in enumerate(self.read(size))))

    def send(self, **event):
        data = json.dumps(event).encode()
        head = bytes([129, len(data)]) if len(data) < 126 else bytes([129, 126]) + struct.pack(">H", len(data))
        self.sock.sendall(head + data)

    def run(self):
        try:
            while b"\r\n\r\n" not in self.head:
                self.head += self.sock.recv(4096)
            self.sock.sendall(b"HTTP/1.1 101 Switching Protocols\r\n\r\n")
            self.send(type="session.created")
            self.got.append(self.receive())
            if self.error:
                self.send(type="error", error=dict(message=self.error))
                return
            self.send(type="session.updated")
            while True:
                self.got.append(self.receive())
                self.sock.sendall(bytes([0x89, 0]))  # a ping in the middle must not break anything
                self.receive_pong()
                for _ in range(3):
                    self.send(type="response.output_audio.delta", delta=base64.b64encode(struct.pack("<h", 900) * 2400).decode())
                self.send(type="response.done", response=dict(status=self.status, usage=dict(output_tokens=6)))
        except (EOFError, OSError):
            pass

    def receive_pong(self):
        self.read(2 + 4)


def heard(text, start=0.0, step=0.4):
    return [dict(display=w, start=round(start + i * step, 3), end=round(start + i * step + 0.3, 3)) for i, w in enumerate(text.split())]


class Voice(Case):
    def setUp(self):
        super().setUp()
        self.data = self.base / "data"
        self.tool("studio.py", "init", "alpha")
        self.job = self.episode("sea")
        env = patch.dict(os.environ, OPENAI_API_KEY="synthetic-key-value")
        env.start()
        self.addCleanup(env.stop)
        self.services = []

    def episode(self, name):
        self.tool("studio.py", "episode", "alpha", name)
        job = self.data / f"alpha/episodes/{name}-v1"
        (job / "script.txt").write_text(SCRIPT)
        return job

    def decide(self, kind, answer="approve", *extra):
        self.tool("studio.py", "decide", "alpha", kind, answer, "--question", "Synthetic?", "--evidence", "fixture", *extra)

    def allow(self, limit=1):
        self.decide("voice-engine", "approve", "--option", "Send scripts to OpenAI")
        self.decide("script", "approve", "--episode", "sea-v1", "--file", "script.txt")
        self.decide("spend", "approve", "--limit", limit)

    def record(self, *extra, job=None, pick="cedar", **service):
        def connect(model, key, timeout):
            ours, theirs = socket.socketpair()
            fake = FakeService(theirs, **service)
            fake.start()
            self.services.append(fake)
            return wire.Link(ours, "example.invalid", f"/{model}", {"Authorization": f"Bearer {key}"}, name="Fake")
        args = ["voice.py", "record", str(job or self.job), *(["--voice", pick] if pick else []), "--estimate", "0.1", *map(str, extra)]
        with patch.object(voice, "connect", connect), patch("sys.argv", args), patch("builtins.print") as out:
            voice.main()
        return json.loads(out.call_args[0][0])

    def costs(self):
        path = self.data / "alpha/costs.json"
        return json.loads(path.read_text()) if path.exists() else []

    def test_nothing_is_sent_without_every_permission(self):
        steps = [("No recorded owner decision for voice-engine", lambda: self.decide("voice-engine", "approve", "--option", "Yes")),
                 ("No recorded owner decision for script", lambda: self.decide("script", "approve", "--episode", "sea-v1", "--file", "script.txt")),
                 ("No approved spending limit", lambda: self.decide("spend", "approve", "--limit", "0.05")),
                 ("Over the approved limit", lambda: self.decide("spend", "approve", "--limit", "1"))]
        for message, fix in steps:
            with self.assertRaisesRegex(ValueError, message):
                self.record()
            self.assertEqual(self.services, [])
            fix()
        with patch.dict(os.environ, OPENAI_API_KEY=""), self.assertRaisesRegex(ValueError, "OPENAI_API_KEY"):
            self.record()
        (self.job / "script.txt").write_text(SCRIPT + " Changed.")
        with self.assertRaisesRegex(ValueError, "changed after the script approval"):
            self.record()
        self.assertEqual((self.services, self.costs()), ([], []))

    def test_two_takes_carry_only_the_script_and_no_key(self):
        self.allow()
        result = self.record()
        self.assertEqual([t["file"] for t in result["takes"]], ["voice/take-1.wav", "voice/take-2.wav"])
        with wave.open(str(self.job / "voice/take-1.wav")) as w:
            self.assertEqual((w.getframerate(), w.getnchannels(), w.getnframes()), (24000, 1, 7200))
        setup, ask = self.services[0].got
        self.assertEqual(setup["session"]["audio"]["output"]["voice"], "cedar")
        self.assertEqual(ask["response"]["input"][0]["content"], [dict(type="input_text", text=SCRIPT)])
        self.assertEqual(ask["response"]["conversation"], "none")
        self.assertIn(b"Bearer synthetic-key-value", self.services[0].head)
        for path in self.data.rglob("*"):
            if path.is_file():
                self.assertNotIn(b"synthetic-key-value", path.read_bytes(), path)
        self.assertEqual([c["amount"] for c in self.costs()], [0.1])
        with self.assertRaisesRegex(ValueError, "never overwritten"):
            self.record()
        self.assertEqual(len(self.costs()), 1)

    def test_one_line_and_failures(self):
        self.allow()
        self.record("--line", 2, "--takes", 1, "--name", "line2")
        self.assertEqual(self.services[0].got[1]["response"]["input"][0]["content"][0]["text"], "Rivers carry salt from rocks.")
        with self.assertRaisesRegex(ValueError, "stopped early"):
            self.record("--name", "cut-off", status="incomplete")
        self.assertFalse((self.job / "voice/cut-off-1.wav").exists())
        with self.assertRaises(ValueError) as caught:
            self.record("--name", "bad", error="Incorrect API key provided: sk-abcdef123")
        self.assertNotIn("sk-abcdef123", str(caught.exception))
        self.assertEqual(len(self.costs()), 3)  # booked before sending, so a failed call still counts

    def test_a_second_episode_waits_for_the_voiced_sample(self):
        self.allow()
        self.record()
        second = self.episode("tide")
        self.decide("script", "approve", "--episode", "tide-v1", "--file", "script.txt")
        with self.assertRaisesRegex(ValueError, "one voiced sample first"):
            self.record(job=second)
        self.decide("voice-sample", "approve", "--file", "episodes/sea-v1/voice/take-1.wav")
        self.record(job=second)

    def test_openai_alloy_is_the_default_and_the_channel_voice_wins(self):
        self.allow()
        profile = self.data / "alpha/profile.json"

        def own(value):
            profile.write_text(json.dumps(dict(json.loads(profile.read_text()), voice=value)))

        def used():
            return self.services[-1].got[0]["session"]["audio"]["output"]["voice"]
        self.assertEqual(self.record("--name", "a", pick=None)["voice"], "alloy")
        self.assertEqual(used(), "alloy")
        own(dict(engine="openai-realtime", voice="coral"))
        self.record("--name", "b", pick=None)
        self.assertEqual(used(), "coral")
        self.record("--name", "c")
        self.assertEqual(used(), "cedar")
        own("en-PH-JamesNeural")
        with self.assertRaisesRegex(ValueError, "not one OpenAI voice"):
            self.record("--name", "d", pick=None)
        self.assertEqual((len(self.services), len(self.costs())), (6, 3))

    def test_long_scripts_split_between_sentences(self):
        text = " ".join(f"Sentence number {i} is here." for i in range(200))
        parts = voice.pieces(text)
        self.assertGreater(len(parts), 3)
        self.assertEqual(" ".join(parts), text)
        self.assertTrue(all(len(p) <= voice.PIECE and p.endswith(".") for p in parts))

    def listen(self, name, text):
        (self.job / name).write_text(json.dumps(heard(text)))
        return name

    def test_check_separates_a_dropped_line_from_one_mishearing(self):
        (self.job / "voice").mkdir()
        for n in (1, 2):
            (self.job / f"voice/take-{n}.wav").write_bytes(b"take %d" % n)
        dropped = "Why is the sea salty? Rivers carry salt from rocks."
        a, b = self.listen("a.json", dropped), self.listen("b.json", dropped.replace("sea", "see"))
        out = self.tool("voice.py", "check", self.job, "voice/take-1.wav", "--heard", a, "--heard", b, codes=(1,))
        self.assertEqual((out["redo"], out["listen"]), ([3], [1]))
        c = self.listen("c.json", SCRIPT.replace("salty", "salt y"))  # the same letters split differently
        out = self.tool("voice.py", "check", self.job, "voice/take-2.wav", "--heard", c)
        self.assertEqual((out["redo"], out["listen"]), ([], []))
        self.assertIn("Nobody has judged tone", out["scope"])
        out = self.tool("voice.py", "compare", self.job, "voice/take-1.wav", "voice/take-2.wav")
        self.assertEqual(out["fewest_faults"], ["voice/take-2.wav"])
        (self.job / "voice/take-2.wav").write_bytes(b"another take")
        self.assertIn("changed after its check", self.tool("voice.py", "compare", self.job, "voice/take-1.wav", "voice/take-2.wav", fail=True))

    def test_an_added_word_is_a_fault(self):
        lines = voice.sentences(SCRIPT)
        self.assertEqual(set(voice.faults(lines, heard(SCRIPT.replace("salt from", "salt um from")))), {2})
        self.assertEqual(set(voice.faults(lines, heard(SCRIPT + " Thanks for watching"))), {3})

    def tones(self, path, spans, seconds):
        rate = 48000
        data = array.array("h", bytes(2 * int(seconds * rate)))
        for a, b, level in spans:
            for i in range(int(a * rate), int(b * rate)):
                data[i] = level if (i // 100) % 2 else -level
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(data.tobytes())

    @unittest.skipUnless(FFMPEG, "needs ffmpeg")
    def test_patch_replaces_only_the_named_line(self):
        (self.job / "script.txt").write_text("One two. Three four. Five six.")
        (self.job / "voice").mkdir()
        spans = [(0.0, 0.9, 8000), (1.2, 2.1, 8000), (2.4, 3.3, 8000)]
        self.tones(self.job / "voice/take-1.wav", spans, 3.5)
        self.tones(self.job / "voice/line2-1.wav", [(0.5, 2.0, 4000)], 2.5)
        words = [("One", 0, .4), ("two.", .5, .9), ("Three", 1.2, 1.6), ("four.", 1.7, 2.1), ("Five", 2.4, 2.8), ("six.", 2.9, 3.3)]
        (self.job / "heard.json").write_text(json.dumps([dict(display=w, start=a, end=b) for w, a, b in words]))
        args = ("voice.py", "patch", self.job, "voice/take-1.wav", "voice/line2-1.wav", "voice/fixed.wav", "--line", 2, "--heard", "heard.json")
        out = self.tool(*args)
        self.assertTrue(0.9 <= out["replaced"][0] <= 1.2 and 2.1 <= out["replaced"][1] <= 2.4, out)
        with wave.open(str(self.job / "voice/fixed.wav")) as w:
            data = array.array("h", w.readframes(w.getnframes()))
        loud = [max(map(abs, data[i:i + 480])) > 1500 for i in range(0, len(data) - 480, 480)]
        runs = sum(b and not a for a, b in zip([False] + loud, loud))
        self.assertEqual(runs, 3)
        self.assertAlmostEqual(sum(loud) / 100, 0.9 + 1.5 + 0.9, delta=0.06)
        self.tool(*args, fail=True)
        # the voice skipped the line completely
        (self.job / "gap.json").write_text(json.dumps([dict(display=w, start=a, end=b) for w, a, b in words[:2] + words[4:]]))
        self.tones(self.job / "voice/take-2.wav", [spans[0], spans[2]], 3.5)
        out = self.tool("voice.py", "patch", self.job, "voice/take-2.wav", "voice/line2-1.wav", "voice/fixed-2.wav", "--line", 2, "--heard", "gap.json")
        self.assertTrue(0.9 <= out["replaced"][0] <= out["replaced"][1] <= 2.4, out)

    @unittest.skipUnless(FFMPEG, "needs ffmpeg")
    def test_hear_uses_only_a_local_model(self):
        (self.job / "voice").mkdir()
        self.tone(self.job / "voice/take-1.wav", 1)
        self.assertIn("does not download", self.tool("voice.py", "hear", self.job, "voice/take-1.wav", "--tool", "whisper", "--model", "small", fail=True))
        folder = self.base / "bin"
        folder.mkdir()
        (folder / "whisper-cli").write_text('#!/bin/sh\nwhile [ $# -gt 0 ]; do [ "$1" = -of ] && out=$2; shift; done\n'
            'echo \'{"transcription":[{"text":" Hello","offsets":{"from":0,"to":400}}]}\' > "$out.json"\n')
        (folder / "whisper-cli").chmod(0o755)
        (self.base / "tiny.bin").write_bytes(b"model")
        with patch.dict(os.environ, PATH=f"{folder}{os.pathsep}{os.environ['PATH']}"):
            out = self.tool("voice.py", "hear", self.job, "voice/take-1.wav", "--tool", "whisper-cli", "--model", self.base / "tiny.bin")
        self.assertEqual(json.loads((self.job / out["transcript"]).read_text())[0]["display"], "Hello")

    def test_the_only_address_is_the_named_service(self):
        text = (TOOLS / "voice.py").read_text()
        self.assertEqual(voice.HOST, "api.openai.com")
        self.assertEqual(text.count("create_connection"), 1)


if __name__ == "__main__":
    unittest.main()
