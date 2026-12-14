"""Shared fixtures. Everything is synthetic and lives in a temporary folder inside the repository
checkout (ignored by git), because the tools reject paths that pass through symlinks such as /tmp."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
TOOLS = REPO / "skills/faceless-studio/scripts"
sys.path.insert(0, str(TOOLS))
FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def chrome():
    from chrome import find
    return bool(find())


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=REPO)
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)

    def tool(self, name, *args, fail=False, root=None, codes=(0,)):
        cmd = [sys.executable, "-B", str(TOOLS / name)]
        if name == "studio.py":
            cmd += ["--root", str(root or self.base / "data")]
        proc = subprocess.run(cmd + [str(a) for a in args], text=True, capture_output=True, timeout=180)
        if fail:
            self.assertNotEqual(proc.returncode, 0, args)
            self.assertNotIn("Traceback", proc.stderr)
            return proc.stderr + proc.stdout
        self.assertIn(proc.returncode, codes, proc.stderr)
        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError:
            return proc.stdout

    def ff(self, *args):
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *[str(a) for a in args]], check=True)

    def tone(self, path, seconds=2.0, freq=330):
        self.ff("-f", "lavfi", "-i", f"sine=frequency={freq}:duration={seconds}", "-ar", "48000", path)

    def speechlike(self, path, seconds=3.0):
        """Tone bursts: silent for the first 0.3 s of every 0.8 s, so silence detection has something to find."""
        expr = "0.5*sin(2*PI*220*t)*gt(mod(t\\,0.8)\\,0.3)"
        self.ff("-f", "lavfi", "-i", f"aevalsrc={expr}:s=48000:d={seconds}", path)

    def colour(self, path, colour="red", size="64x96"):
        self.ff("-f", "lavfi", "-i", f"color={colour}:s={size}", "-frames:v", "1", path)

    def video(self, path, seconds=2, size="128x72", fps=30, audio=True):
        args = ["-f", "lavfi", "-i", f"testsrc2=s={size}:r={fps}:d={seconds}"]
        if audio:
            args += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}", "-c:a", "aac", "-ar", "48000", "-ac", "2"]
        self.ff(*args, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path)
