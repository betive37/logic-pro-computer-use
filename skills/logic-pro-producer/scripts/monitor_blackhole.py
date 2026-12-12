#!/usr/bin/env python3
"""Capture a short BlackHole 2ch listening copy without changing audio routing."""

import argparse
import json
import re
import subprocess
import tempfile
import wave
from pathlib import Path

DEVICE = "BlackHole 2ch"


def check_device():
    # AVFoundation normally exits nonzero after listing devices. Never select
    # an index (which can change), a default input, or a partial name.
    listing = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-f",
            "avfoundation",
            "-list_devices",
            "true",
            "-i",
            ":" + DEVICE,
        ],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    ).stderr
    audio = listing.partition("AVFoundation audio devices:")[2]
    names = re.findall(r"\[\d+\]\s+([^\r\n]+)", audio)
    matches = [name.strip() for name in names if name.strip().startswith(DEVICE)]
    if matches != [DEVICE]:
        raise ValueError("Expected one unambiguous BlackHole 2ch audio input.")


def capture(seconds, rate):
    if not 1 <= seconds <= 30 or rate <= 0:
        raise ValueError("Specify 1–30 seconds and the native sample rate in Hz.")
    check_device()
    folder = Path(tempfile.mkdtemp(prefix="logic-monitor-"))
    path = folder / "monitor.wav"
    try:
        # Keep the input clock and channels. A real-time timeout also bounds a
        # stalled input, for which FFmpeg's media-time limit alone is insufficient.
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-hide_banner",
                "-loglevel",
                "error",
                "-n",
                "-f",
                "avfoundation",
                "-i",
                ":" + DEVICE,
                "-map",
                "0:a:0",
                "-t",
                str(seconds),
                "-c:a",
                "pcm_s16le",
                str(path),
            ],
            stdin=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=seconds + 5,
            check=True,
        )
        with wave.open(str(path), "rb") as wav:
            if wav.getnchannels() != 2 or wav.getframerate() != rate:
                raise ValueError("Check the stereo output and native sample rate.")
            duration = wav.getnframes() / rate
        if abs(duration - seconds) > max(0.10, seconds * 0.02):
            raise ValueError("Capture duration mismatch. Listen to a Logic bounce.")
        return {"monitor": str(path), "seconds": duration, "rate": rate, "channels": 2}
    except BaseException:
        path.unlink(missing_ok=True)
        folder.rmdir()
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, required=True)
    parser.add_argument("--rate", type=int, required=True, help="Expected native Hz")
    args = parser.parse_args()
    try:
        print(json.dumps(capture(args.seconds, args.rate)))
    except (
        OSError,
        EOFError,
        ValueError,
        wave.Error,
        subprocess.SubprocessError,
    ) as err:
        parser.exit(1, f"Monitor unavailable: {err}\n")
