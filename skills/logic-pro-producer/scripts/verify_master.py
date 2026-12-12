#!/usr/bin/env python3
"""Verify an entire master against explicit delivery requirements. Exit 2 on check failures."""

import argparse

from audio_core import cli, finite, measure, print_json


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("master")
    p.add_argument("--ceiling", type=finite, help="max true peak in dBTP")
    p.add_argument("--lufs", type=finite, help="optional integrated loudness target")
    p.add_argument("--tolerance", type=finite, default=0.5, help="allowed LU deviation")
    p.add_argument("--rate", type=int)
    p.add_argument("--channels", type=int, choices=[1, 2])
    p.add_argument("--subtype", help="e.g. PCM_24 or FLOAT")
    p.add_argument("--format", help="e.g. WAV, AIFF, FLAC")
    p.add_argument("--seconds", type=finite)
    p.add_argument("--time-tolerance", type=finite, default=0.05)
    a = p.parse_args()
    if a.tolerance < 0 or a.time_tolerance < 0:
        p.error("Tolerances must be non-negative.")
    r = measure(a.master)
    checks = {
        "integrated_loudness_measurable": r["lufs_i"] is not None,
        "true_peak_measurable": r["true_peak_dbtp"] is not None,
        "no_samples_above_full_scale": r["samples_above_full_scale"] == 0,
    }
    spec = {}
    for k, value in (
        ("sample_rate", a.rate),
        ("channels", a.channels),
        ("subtype", a.subtype),
        ("format", a.format),
    ):
        if value is not None:
            spec[k] = value.upper() if isinstance(value, str) else value
            checks[k] = r[k] == spec[k]
    if a.ceiling is not None:
        spec["max_dbtp"] = a.ceiling
        checks["true_peak_ceiling"] = (
            r["true_peak_dbtp"] is not None and r["true_peak_dbtp"] <= a.ceiling
        )
    if a.lufs is not None:
        spec.update(lufs_i=a.lufs, tolerance_lu=a.tolerance)
        checks["integrated_loudness"] = (
            r["lufs_i"] is not None and abs(r["lufs_i"] - a.lufs) <= a.tolerance + 1e-8
        )
    if a.seconds is not None:
        spec.update(seconds=a.seconds, tolerance_s=a.time_tolerance)
        checks["duration"] = abs(r["duration_s"] - a.seconds) <= a.time_tolerance + 1e-8
    if not spec:
        r["warnings"].append("Basic checks only. No delivery specification supplied.")
    passed = all(checks.values())
    print_json(
        {"spec": spec, "measurements": r, "checks": checks, "passed_checks": passed}
    )
    if not passed:
        raise SystemExit(2)


if __name__ == "__main__":
    cli(main)
