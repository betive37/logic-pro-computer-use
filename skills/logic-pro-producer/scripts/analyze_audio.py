#!/usr/bin/env python3
"""Print JSON measurements of one or more local files or aligned excerpts."""

import argparse

from audio_core import cli, measure, print_json, window_args


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("audio", nargs="+")
    window_args(p)
    a = p.parse_args()
    print_json([measure(path, a.start, a.duration) for path in a.audio])


if __name__ == "__main__":
    cli(main)
