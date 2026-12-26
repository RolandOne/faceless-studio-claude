from pathlib import Path
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
CLI = REPO / "skills/faceless-studio/scripts/narration.py"
spec = importlib.util.spec_from_file_location("narration", CLI)
narration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(narration)


class Narration(unittest.TestCase):
    def test_reports_exact_staccato_ending_without_changing_copy(self):
        with tempfile.TemporaryDirectory(dir=REPO) as folder:
            path = Path(folder) / "script.txt"
            original = "The door will open when the light changes. Pull here. Wait. Now go!"
            path.write_text(original)
            result = subprocess.check_output([sys.executable, "-B", CLI, path], text=True)
            report = json.loads(result)["scripts"][str(path)]
            self.assertEqual(report["read_aloud"][0]["excerpt"], "Pull here. Wait. Now go!")
            self.assertEqual(path.read_text(), original)

    def test_single_short_cue_and_decimal(self):
        result = narration.inspect_script("It’s 3.5 miles to the next stop. “Ready?”")
        self.assertEqual(len(result["sentence_lengths"]), 2)
        self.assertEqual(result["read_aloud"], [])

    def test_batch_shows_suspect_lines_side_by_side(self):
        data = {"a": "A long crossing. Yes, then stop!",
                "b": "Another trip. Yes, and turn.",
                "c": "An open door. Wait for the light."}
        shared = narration.compare(data)["compare_aloud"]
        self.assertEqual(len(shared), 1)
        self.assertEqual(shared[0]["examples"], {"a": "Yes, then stop!", "b": "Yes, and turn."})

    def test_stock_opening_and_empty_copy(self):
        report = narration.inspect_script("In this video, we’re going to paint a fence.")
        self.assertEqual(report["read_aloud"][0]["check"], "stock wording")
        with self.assertRaises(ValueError):
            narration.inspect_script("   ... ")
