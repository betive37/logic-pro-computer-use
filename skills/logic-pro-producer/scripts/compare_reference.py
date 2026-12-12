#!/usr/bin/env python3
"""Compare a mix (A) to a reference (B), optionally export two new level-matched WAVs."""

import argparse
import math
from pathlib import Path

import soundfile as sf
from audio_core import cli, finite, measure, print_json, window_args


def save_excerpt(src, destination, gain_db):
    with (
        sf.SoundFile(src["file"]) as inp,
        sf.SoundFile(
            destination,
            mode="x",
            samplerate=src["sample_rate"],
            channels=src["channels"],
            format="WAV",
            subtype="FLOAT",
        ) as out,
    ):
        inp.seek(round(src["start_s"] * inp.samplerate))
        left = src["frames"]
        scale = 10 ** (gain_db / 20)
        while left:
            x = inp.read(min(left, 65536), always_2d=True)
            if not len(x):
                raise ValueError("input changed during export")
            out.write(x * scale)
            left -= len(x)


def subtract(a, b):
    return None if a is None or b is None else round(a - b, 4)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mix")
    p.add_argument("reference")
    window_args(p)
    p.add_argument(
        "--ref-start", type=finite, help="B offset in seconds, defaults to --start"
    )
    p.add_argument("--ab-dir", type=Path, help="new directory for audition copies")
    a = p.parse_args()
    start_b = a.ref_start if a.ref_start is not None else a.start
    x, y = (
        measure(a.mix, a.start, a.duration),
        measure(a.reference, start_b, a.duration),
    )
    if any(f[k] is None for f in (x, y) for k in ("lufs_i", "true_peak_dbtp")):
        raise ValueError(
            "Both files need measurable integrated loudness and true peak."
        )
    if x["channels"] != y["channels"]:
        raise ValueError(
            "Compare two mono or two stereo files. Channel layouts differ."
        )
    goal = min(f["lufs_i"] - max(0, f["true_peak_dbtp"] + 1) for f in (x, y))
    gains = [round(goal - f["lufs_i"], 5) for f in (x, y)]
    diff = {
        k: subtract(x[k], y[k])
        for k in ("lufs_i", "true_peak_dbtp", "lra_lu", "crest_db")
    }
    diff["band_share_db"] = {
        k: subtract(v, y["band_share_db"][k]) for k, v in x["band_share_db"].items()
    }
    out = {
        "mix_A": x,
        "reference_B": y,
        "A_minus_B": diff,
        "audition_lufs_i": round(goal, 4),
        "audition_gain_db_A_B": gains,
        "warnings": [],
    }
    if abs(x["duration_s"] - y["duration_s"]) > 0.05:
        out["warnings"].append(
            "Unequal excerpt lengths. For the same passage, specify --duration."
        )
    if x["sample_rate"] != y["sample_rate"]:
        out["warnings"].append(
            "Sample rates differ. Check the available high-frequency range."
        )
    if a.ab_dir:
        folder = a.ab_dir.expanduser().resolve()
        folder.mkdir(exist_ok=False)
        renders = []
        for name, src, gain in zip(("A-mix.wav", "B-reference.wav"), (x, y), gains):
            filename = folder / name
            save_excerpt(src, filename, gain)
            result = measure(filename)
            renders.append(
                {k: result[k] for k in ("file", "lufs_i", "true_peak_dbtp", "frames")}
            )
            if result["frames"] != src["frames"]:
                raise ValueError("Audition export length mismatch.")
        delta = subtract(renders[0]["lufs_i"], renders[1]["lufs_i"])
        out.update(
            audition_renders=renders,
            rendered_delta_lu=delta,
            matched=delta is not None and math.isclose(delta, 0, abs_tol=0.1),
        )
        if not out["matched"]:
            out["warnings"].append(
                "Recheck LUFS after gating. The difference exceeds 0.1 LU or is undefined."
            )
    print_json(out)
    if out.get("matched") is False:
        raise SystemExit(2)


if __name__ == "__main__":
    cli(main)
