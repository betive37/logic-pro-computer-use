"""Offline tests. All audio is synthesized in temporary storage."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import mido
import numpy as np
import soundfile as sf

SKILL = Path(__file__).resolve().parents[1] / "skills" / "logic-pro-producer"


class ToolTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def tool(self, name, *args, status=0):
        result = subprocess.run(
            [sys.executable, SKILL / "scripts" / f"{name}.py", *args],
            cwd=self.root,
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, status, result.stderr or result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        if result.stdout:
            return json.loads(result.stdout)

    def tone(self, name, level, polarity=1):
        rate = 48000
        wave = level * np.sin(2 * np.pi * 1000 * np.arange(rate * 4) / rate)
        # Quantize once so the inverted channel is the exact PCM24 negative.
        wave = np.rint(wave * 2**23) / 2**23
        path = self.root / name
        sf.write(path, np.column_stack((wave, wave * polarity)), rate, subtype="PCM_24")
        return path

    def test_midi_roundtrip_and_no_overwrite(self):
        example = SKILL / "assets" / "two-bars.json"
        path = self.root / "example.mid"
        report = self.tool("generate_midi", example, path)
        mid = mido.MidiFile(path, charset="utf-8")
        self.assertEqual(report["notes"], 22)
        self.assertEqual(len(mid.tracks), 4)
        self.assertEqual((mid.type, mid.ticks_per_beat), (1, 960))
        self.assertAlmostEqual(mid.length, 5)
        saved = path.read_bytes()
        self.tool("generate_midi", example, path, status=1)
        self.assertEqual(saved, path.read_bytes())

    def test_compound_meter_without_tempo(self):
        score = {
            "meter": [6, 8],
            "length": 6,
            "tracks": [
                {
                    "name": "건반",
                    "channel": 1,
                    "notes": [[0, 3, "C4", 90], [3, 3, 60, 88]],
                }
            ],
        }
        (self.root / "part.json").write_text(json.dumps(score))
        self.tool("generate_midi", "part.json", "part.mid")
        mid = mido.MidiFile(self.root / "part.mid", charset="utf-8")
        self.assertEqual(mid.tracks[1].name, "건반")
        self.assertFalse(any(m.type == "set_tempo" for t in mid.tracks for m in t))
        meter = next(m for m in mid.tracks[0] if m.type == "time_signature")
        self.assertEqual(meter.clocks_per_click, 36)
        self.assertEqual(sum(m.time for m in mid.tracks[1]), 5760)

    def test_antiphase_and_silence(self):
        tone = self.tone("anti.wav", 0.25, -1)
        silent = self.tone("silent.wav", 0.0)
        a, b = self.tool("analyze_audio", tone, silent)
        self.assertAlmostEqual(a["lr_correlation"], -1)
        self.assertIsNone(a["mid_dbfs"])
        self.assertGreater(a["band_share_db"]["500-2000"], -0.1)
        self.assertIsNone(b["lufs_i"])
        self.tool("compare_reference", tone, silent, status=1)

    def test_matched_copies_preserve_inputs(self):
        a = self.tone("A.wav", 0.25)
        b = self.tone("B.wav", 0.125)
        originals = (a.read_bytes(), b.read_bytes())
        report = self.tool(
            "compare_reference", a, b, "--duration", "3", "--ab-dir", "ab"
        )
        self.assertTrue(report["matched"])
        self.assertAlmostEqual(report["A_minus_B"]["lufs_i"], 6.02, delta=0.1)
        self.assertLessEqual(abs(report["rendered_delta_lu"]), 0.1)
        files = list((self.root / "ab").glob("*.wav"))
        self.assertEqual(len(files), 2)
        for output in files:
            self.assertEqual(sf.info(output).frames, 144000)
        self.tool("compare_reference", a, b, "--ab-dir", "ab", status=1)
        self.assertEqual(originals, (a.read_bytes(), b.read_bytes()))

    def test_master_constraints(self):
        source = self.tone("master.wav", 0.25)
        good = self.tool(
            "verify_master",
            source,
            "--subtype",
            "PCM_24",
            "--channels",
            "2",
            "--format",
            "WAV",
            "--rate",
            "48000",
            "--ceiling",
            "-1",
        )
        self.assertTrue(good["passed_checks"])
        bad = self.tool("verify_master", source, "--rate", "44100", status=2)
        self.assertFalse(bad["checks"]["sample_rate"])


if __name__ == "__main__":
    unittest.main()
