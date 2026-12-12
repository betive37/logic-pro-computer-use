"""Exercise the monitor with synthetic PCM only. Never open a real input."""

import importlib.util
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "logic-pro-producer" / "scripts" / "monitor_blackhole.py"
spec = importlib.util.spec_from_file_location("monitor_blackhole", SCRIPT)
monitor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(monitor)
run_process = subprocess.run


def listing(*names):
    lines = [
        "AVFoundation video devices:",
        "[0] BlackHole 2ch",
        "AVFoundation audio devices:",
    ]
    lines.extend(f"[{index}] {name}" for index, name in enumerate(names))
    return subprocess.CompletedProcess([], 1, stderr="\n".join(lines))


class MonitorTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.enterContext(patch.object(tempfile, "tempdir", folder.name))
        self.run_ffmpeg = self.enterContext(patch.object(subprocess, "run"))

    def test_no_default_or_ambiguous_input(self):
        for devices in [
            ["Built-in Microphone"],
            ["BlackHole 16ch"],
            ["BlackHole 2ch", "BlackHole 2ch"],
            ["BlackHole 2ch", "BlackHole 2ch copy"],
        ]:
            with self.subTest(devices=devices):
                self.run_ffmpeg.reset_mock()
                self.run_ffmpeg.return_value = listing(*devices)
                with self.assertRaises(ValueError):
                    monitor.capture(2, 44100)
                self.run_ffmpeg.assert_called_once()
                self.assertIn("-list_devices", self.run_ffmpeg.call_args.args[0])
                self.assertEqual(list(self.root.iterdir()), [])

    def test_invalid_bounds_never_open_devices(self):
        for seconds in (0, -1, 31, float("nan")):
            with self.assertRaises(ValueError):
                monitor.capture(seconds, 44100)
        self.run_ffmpeg.assert_not_called()

    def simulate(self, channels=2, rate=44100, seconds=2, stall=False):
        def fake(command, **kwargs):
            if "-list_devices" in command:
                return listing("Built-in Microphone", "BlackHole 2ch")
            self.assertEqual(command[command.index("-i") + 1], ":BlackHole 2ch")
            self.assertEqual(command[command.index("-t") + 1], "2")
            self.assertNotIn("-ar", command)
            self.assertNotIn("-ac", command)
            self.assertIn("-n", command)
            with wave.open(command[-1], "wb") as wav:
                wav.setparams((channels, 2, rate, 0, "NONE", ""))
                wav.writeframes(b"\x00\x01" * (rate * seconds * channels))
            if stall:
                raise subprocess.TimeoutExpired(command, kwargs["timeout"])
            return subprocess.CompletedProcess(command, 0)

        self.run_ffmpeg.side_effect = fake
        return monitor.capture(2, 44100)

    def test_private_stereo_copy(self):
        report = self.simulate()
        path = Path(report["monitor"])
        self.assertTrue(path.is_file())
        self.assertEqual(path.parent.parent, self.root)
        self.assertEqual(path.parent.stat().st_mode & 0o077, 0)
        self.assertEqual(report["seconds"], 2)

    def test_ffmpeg_wav_with_synthetic_input(self):
        # Replace the entire device input. Only FFmpeg's tone generator runs.
        def synthetic(command, **kwargs):
            if "-list_devices" in command:
                return listing("BlackHole 2ch")
            self.assertEqual(command.count("-i"), 1)
            start = command.index("-f")
            self.assertEqual(
                command[start : start + 4],
                [
                    "-f",
                    "avfoundation",
                    "-i",
                    ":BlackHole 2ch",
                ],
            )
            source = (
                "sine=frequency=440:sample_rate=48000:duration=2,pan=stereo|c0=c0|c1=c0"
            )
            command[start : start + 4] = ["-f", "lavfi", "-i", source]
            return run_process(command, **kwargs)

        self.run_ffmpeg.side_effect = synthetic
        report = monitor.capture(2, 48000)
        with wave.open(report["monitor"], "rb") as audio:
            self.assertEqual(audio.getnframes(), 96000)
            self.assertEqual(audio.getnchannels(), 2)
            self.assertTrue(any(audio.readframes(1024)))

    def test_reject_bad_capture_and_remove_only_own_copy(self):
        keep = self.root / "original.wav"
        keep.write_bytes(b"original")
        for params in [
            {"channels": 1},
            {"rate": 48000},
            {"seconds": 1},
            {"stall": True},
        ]:
            with self.subTest(params=params):
                with self.assertRaises((ValueError, subprocess.TimeoutExpired)):
                    self.simulate(**params)
                self.assertEqual(list(self.root.iterdir()), [keep])
                self.assertEqual(keep.read_bytes(), b"original")
