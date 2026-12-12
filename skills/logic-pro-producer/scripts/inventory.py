#!/usr/bin/env python3
"""Read app and AUv2 manifests only, without launching Logic or loading plug-ins."""

import argparse
import json
import plistlib
import shutil
import sys
from importlib.util import find_spec
from pathlib import Path


def manifest(bundle, errors):
    try:
        with (bundle / "Contents" / "Info.plist").open("rb") as fp:
            return plistlib.load(fp)
    except (OSError, plistlib.InvalidFileException, ValueError) as e:
        errors.append({"bundle": bundle.name, "error": str(e)})
        return {}


def scan():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--filter", default="", help="case insensitive AU name or bundle substring"
    )
    p.add_argument("--all", action="store_true", help="show all AUv2 components")
    a = p.parse_args()
    apps, aus, errors = [], [], []
    for root in (Path("/"), Path.home()):
        for app in sorted((root / "Applications").glob("Logic*.app")):
            meta = manifest(app, errors)
            bid = meta.get("CFBundleIdentifier")
            if bid in {"com.apple.mobilelogic", "com.apple.logic10"}:
                apps.append(
                    {
                        "path": str(app),
                        "id": bid,
                        "version": meta.get("CFBundleShortVersionString"),
                    }
                )
        for bundle in sorted(
            (root / "Library/Audio/Plug-Ins/Components").glob("*.component")
        ):
            meta = manifest(bundle, errors)
            for au in meta.get("AudioComponents") or [{}]:
                name = au.get("name", bundle.stem)
                aus.append(
                    {
                        "name": name,
                        "version": meta.get("CFBundleShortVersionString"),
                        "type": au.get("type"),
                        "bundle": bundle.name,
                        "source": "system" if root == Path("/") else "user",
                    }
                )
    out = {
        "logic": apps,
        "au_bundles": len({(r["source"], r["bundle"]) for r in aus}),
        "manifest_entries": len(aus),
        "errors": errors,
        "python": sys.executable,
        "libraries": {s: bool(find_spec(s)) for s in ("mido", "numpy", "soundfile")},
        "ffmpeg": shutil.which("ffmpeg")
        or (
            "/opt/homebrew/bin/ffmpeg"
            if Path("/opt/homebrew/bin/ffmpeg").exists()
            else None
        ),
        "evidence": "Manifest only. Confirm licensing, validation and UI access in Logic.",
    }
    if a.all or a.filter:
        out["audio_units"] = [
            r
            for r in aus
            if a.filter.casefold() in (r["name"] + " " + r["bundle"]).casefold()
        ]
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    scan()
