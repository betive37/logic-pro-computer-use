#!/usr/bin/env python3
"""Write a validated type-1 SMF from arrangement JSON. Positions use quarter notes from zero."""

import argparse
import json
import re
from fractions import Fraction
from io import BytesIO
from pathlib import Path

import mido

PPQ = 960


def check(ok, message):
    if not ok:
        raise ValueError(message)


def integer(x, lo, hi):
    check(type(x) is int and lo <= x <= hi, f"expected integer {lo}..{hi}, got {x!r}")
    return x


def pitch(v):
    if isinstance(v, str):
        m = re.fullmatch(r"([A-Ga-g])([#b]?)(-?\d+)", v)
        check(m, f"invalid note {v!r}")
        name, accidental, octave = m.groups()
        v = (
            (int(octave) + 1) * 12
            + {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[name.upper()]
            + {"#": 1, "b": -1, "": 0}[accidental]
        )
    return integer(v, 0, 127)


def q(value):
    number = Fraction(str(value))
    check(number >= 0, "negative position or length")
    return number


def tick(value):
    return integer(round(q(value) * PPQ), 0, 0x0FFFFFFF)


def labeled(s):
    check(
        isinstance(s, str) and s.strip() and all(c.isprintable() for c in s),
        "invalid track/marker name",
    )
    return s


def fields(obj, keys):
    check(isinstance(obj, dict), "expected JSON object")
    check(not set(obj).difference(keys), f"unknown keys {set(obj).difference(keys)}")


def arrange(score):
    fields(
        score,
        {
            "tracks",
            "bpm",
            "meter",
            "key",
            "markers",
            "length",
            "tempo_map",
            "clocks_per_click",
        },
    )
    tracks = score["tracks"]
    check(isinstance(tracks, list) and tracks, "include at least one track")
    midi = mido.MidiFile(type=1, ticks_per_beat=PPQ, charset="utf-8")
    conductor = [(0, 0, mido.MetaMessage("track_name", name="Conductor"))]
    check(
        "meter" in score or "clocks_per_click" not in score,
        "clocks_per_click requires meter",
    )
    if "meter" in score:
        num, den = score["meter"]
        integer(num, 1, 255)
        check(integer(den, 1, 64) in (1, 2, 4, 8, 16, 32, 64), "invalid denominator")
        default_click = 36 if den == 8 and num in (6, 9, 12) else 24
        click = integer(score.get("clocks_per_click", default_click), 1, 255)
        conductor.append(
            (
                0,
                1,
                mido.MetaMessage(
                    "time_signature",
                    numerator=num,
                    denominator=den,
                    clocks_per_click=click,
                ),
            )
        )
    if "key" in score:
        conductor.append((0, 1, mido.MetaMessage("key_signature", key=score["key"])))
    tempos = list(score.get("tempo_map", []))
    if "bpm" in score:
        tempos.insert(0, [0, score["bpm"]])
    prev = -1
    for t, bpm in tempos:
        pos = tick(t)
        check(
            pos > prev and (prev >= 0 or pos == 0),
            "tempo map must start at 0 and increase",
        )
        check(type(bpm) in (int, float) and 4 <= bpm <= 999, "invalid quarter-note bpm")
        conductor.append(
            (pos, 2, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
        )
        prev = pos
    for t, marker in score.get("markers", []):
        conductor.append((tick(t), 3, mido.MetaMessage("marker", text=labeled(marker))))
    parts = [conductor]
    names = set()
    channels = set()
    controlled = set()
    timeline = []
    note_count = 0
    for tr in tracks:
        fields(tr, {"name", "channel", "program", "notes", "cc", "bend"})
        ch = integer(tr["channel"], 1, 16) - 1
        name = labeled(tr["name"])
        check(name not in names, "use distinct part names")
        names.add(name)
        events = [(0, 0, mido.MetaMessage("track_name", name=name))]
        if "program" in tr:
            events.append(
                (
                    0,
                    1,
                    mido.Message(
                        "program_change",
                        channel=ch,
                        program=integer(tr["program"], 0, 127),
                    ),
                )
            )
        if ch in channels:
            check(
                not any(k in tr for k in ("program", "cc", "bend"))
                and ch not in controlled,
                "use separate channels when sending program, CC or pitch bend",
            )
        else:
            channels.add(ch)
        if any(k in tr for k in ("program", "cc", "bend")):
            controlled.add(ch)
        for start, dur, keys, vel in tr["notes"]:
            t = tick(start)
            end = tick(q(start) + q(dur))
            check(end > t, f"{name}: note shorter than one tick")
            integer(vel, 1, 127)
            keys = keys if isinstance(keys, list) else [keys]
            check(keys, "empty chord")
            for note in keys:
                n = pitch(note)
                events.append(
                    (t, 4, mido.Message("note_on", channel=ch, note=n, velocity=vel))
                )
                events.append(
                    (end, 2, mido.Message("note_off", channel=ch, note=n, velocity=0))
                )
                timeline.append((t, end, ch, n, name))
                note_count += 1
        for t, cc, val in tr.get("cc", []):
            events.append(
                (
                    tick(t),
                    3,
                    mido.Message(
                        "control_change",
                        channel=ch,
                        control=integer(cc, 0, 119),
                        value=integer(val, 0, 127),
                    ),
                )
            )
        for t, bend in tr.get("bend", []):
            events.append(
                (
                    tick(t),
                    3,
                    mido.Message(
                        "pitchwheel", channel=ch, pitch=integer(bend, -8192, 8191)
                    ),
                )
            )
        check(tr["notes"], f"{name}: no notes")
        parts.append(events)
    release = {}
    for start, finish, channel, pitch_num, part in sorted(timeline):
        key = channel, pitch_num
        check(
            start >= release.get(key, 0),
            f"{part}: same channel and pitch overlap at tick {start}",
        )
        release[key] = finish
    last = max(t for events in parts for t, _, _ in events)
    end_at = tick(score["length"]) if "length" in score else last
    check(end_at >= last, "events extend beyond requested length")
    for events in parts:
        track = mido.MidiTrack()
        midi.tracks.append(track)
        prev = 0
        for pos, priority, msg in sorted(events, key=lambda e: e[:2]):
            track.append(msg.copy(time=pos - prev))
            prev = pos
        track.append(mido.MetaMessage("end_of_track", time=end_at - prev))
    buf = BytesIO()
    midi.save(file=buf)
    raw = buf.getvalue()
    reread = mido.MidiFile(file=BytesIO(raw), charset="utf-8")
    check(reread.tracks == midi.tracks, "MIDI round trip failed")
    return raw, {
        "parts": [t.name for t in reread.tracks[1:]],
        "notes": note_count,
        "ticks_per_quarter": PPQ,
        "end_ticks": end_at,
        "quarter_notes": end_at / PPQ,
        "tempo_events": len(tempos),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("score", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    check(args.output.suffix.lower() in (".midi", ".mid"), "use .mid or .midi")
    raw, report = arrange(json.loads(args.score.read_text(encoding="utf-8")))
    with args.output.open("xb") as f:
        f.write(raw)
    print(
        json.dumps(
            dict(output=str(args.output.resolve()), **report),
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        TypeError,
        KeyError,
        OSError,
        OverflowError,
        ZeroDivisionError,
        mido.midifiles.meta.KeySignatureError,
    ) as exc:
        raise SystemExit(f"Error: {exc}") from exc
