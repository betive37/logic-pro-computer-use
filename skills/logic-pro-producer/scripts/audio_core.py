"""Offline mono/stereo analysis. Stream one decode into the digital meters and FFmpeg."""

import itertools
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf


def db(amp):
    return round(20 * math.log10(amp), 4) if amp > 0 else None


def finite(value):
    x = float(value)
    if not math.isfinite(x):
        raise ValueError("expected a finite number")
    return x


def print_json(data):
    print(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False))


def cli(func):
    try:
        func()
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RuntimeError) as e:
        raise SystemExit(f"Error: {e}") from e


def window_args(p):
    p.add_argument("--start", type=finite, default=0, help="seconds into the input")
    p.add_argument("--duration", type=finite, help="seconds to measure, default to EOF")


class Spectrum:
    """Hann windows with 50% overlap, zero padding at both edges, channel-power averaging."""

    def __init__(self, rate, channels):
        self.size = 2 ** round(math.log2(rate * 0.09))
        self.hop = self.size // 2
        self.window = np.hanning(self.size)[:, None]
        self.buf = np.zeros((self.hop, channels))
        self.power = np.zeros(self.hop + 1)
        self.freq = np.fft.rfftfreq(self.size, 1 / rate)
        self.nyquist = rate / 2

    def add(self, x):
        x = np.concatenate((self.buf, x))
        frames = max(0, len(x) // self.hop - 1)
        if frames:
            view = np.lib.stride_tricks.sliding_window_view(x, self.size, axis=0)[
                :: self.hop
            ]
            y = np.fft.rfft(view * self.window.T, axis=-1)
            self.power += np.sum(np.abs(y) ** 2, axis=(0, 1))
        self.buf = x[frames * self.hop :]

    def finish(self):
        self.add(np.zeros((self.size, self.buf.shape[1])))
        edges = [20, 60, 120, 250, 500, 2000, 5000, 10000, 20000]
        total = self.power[(self.freq >= 20) & (self.freq < 20000)].sum()
        result = {}
        for lo, hi in itertools.pairwise(edges):
            power = self.power[(self.freq >= lo) & (self.freq < hi)].sum()
            result[f"{lo}-{hi}"] = (
                round(10 * math.log10(power / total), 2)
                if hi <= self.nyquist and power > 0 and total > 0
                else None
            )
        return result


def measure(path, start=0, duration=None):
    path = Path(path).expanduser().resolve(strict=True)
    if not path.is_file():
        raise ValueError("a local audio file is required")
    if start < 0 or (duration is not None and duration <= 0):
        raise ValueError("invalid time range")
    ffmpeg = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    with sf.SoundFile(path) as src, tempfile.TemporaryFile() as log:
        rate, ch = src.samplerate, src.channels
        if ch not in (1, 2) or not 8000 <= rate <= 384000:
            raise ValueError("requires mono or stereo, 8–384 kHz")
        first = round(start * rate)
        count = src.frames - first if duration is None else round(duration * rate)
        if count <= 0 or first + count > src.frames:
            raise ValueError(f"range outside file ({src.frames / rate:.4f} s)")
        src.seek(first)
        spec = Spectrum(rate, ch)
        peak = np.zeros(ch)
        sums = np.zeros(ch)
        gram = np.zeros((ch, ch))
        overs = 0
        full_scale = 0
        cmd = [
            ffmpeg,
            "-nostdin",
            "-v",
            "info",
            "-hide_banner",
            "-nostats",
            "-f",
            "f64le",
            "-ar",
            str(rate),
            "-ac",
            str(ch),
            "-i",
            "pipe:0",
            "-af",
            "loudnorm=print_format=json",
            "-f",
            "null",
            "-",
        ]
        # The output stream is discarded. Only loudnorm's input_* readings are used.
        with subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stderr=log, stdout=subprocess.DEVNULL
        ) as p:
            remaining = count
            while remaining:
                x = src.read(min(remaining, 65536), dtype="float64", always_2d=True)
                if not len(x) or not np.isfinite(x).all():
                    raise ValueError("truncated audio or invalid sample")
                p.stdin.write(x.astype("<f8", copy=False).tobytes())
                ax = np.abs(x)
                peak = np.maximum(peak, ax.max(axis=0))
                sums += x.sum(axis=0)
                gram += x.T @ x
                overs += int((ax > 1).sum())
                full_scale += int((ax >= 1).sum())
                spec.add(x)
                remaining -= len(x)
            p.stdin.close()
            p.wait()
        log.seek(0)
        msg = log.read().decode(errors="replace")
        if p.returncode or '"input_i"' not in msg:
            raise RuntimeError("FFmpeg loudness scan failed: " + msg[-350:])
        data, _ = json.JSONDecoder().raw_decode(
            msg[msg.rfind("{", 0, msg.index('"input_i"')) :]
        )

        def reading(key):
            value = float(data[key])
            return value if math.isfinite(value) else None

        lufs = reading("input_i") if count >= 0.4 * rate else None
        tp = reading("input_tp")
        rms = math.sqrt(gram.trace() / (count * ch))
        pk = db(peak.max())
        tp = max(tp, pk) if tp is not None and pk is not None else None
        out = {
            "file": str(path),
            "format": src.format,
            "subtype": src.subtype,
            "sample_rate": rate,
            "channels": ch,
            "start_s": first / rate,
            "frames": count,
            "duration_s": round(count / rate, 7),
            "lufs_i": lufs,
            "true_peak_dbtp": tp,
            "lra_lu": reading("input_lra")
            if lufs is not None and count >= 3 * rate
            else None,
            "sample_peak_dbfs": pk,
            "peak_by_channel_dbfs": [db(a) for a in peak],
            "rms_dbfs": db(rms),
            "crest_db": db(peak.max() / rms) if rms > 0 else None,
            "samples_at_or_over_full_scale": full_scale,
            "samples_above_full_scale": overs,
            "dc_by_channel": (sums / count).round(8).tolist(),
            "band_share_db": spec.finish(),
            "warnings": [],
        }
        if ch == 2:
            ll, lr, rr = gram[0, 0], gram[0, 1], gram[1, 1]
            mid = max(0, ll + rr + 2 * lr)
            side = max(0, ll + rr - 2 * lr)
            out.update(
                lr_correlation=round(float(np.clip(lr / math.sqrt(ll * rr), -1, 1)), 5)
                if ll > 0 and rr > 0
                else None,
                mid_dbfs=db(math.sqrt(mid / (4 * count))),
                side_dbfs=db(math.sqrt(side / (4 * count))),
            )
            if ll + rr > 0 and mid < 0.5 * (ll + rr):
                out["warnings"].append(
                    "Strong cancellation on mono fold-down. Check by ear."
                )
        if lufs is None:
            out["warnings"].append(
                "No gated integrated loudness. Check length, level and silence."
            )
        if full_scale:
            out["warnings"].append(
                "Samples reached digital full scale. Inspect peaks and waveform."
            )
        if tp is not None and tp > 0:
            out["warnings"].append("True peak above 0 dBTP.")
        return out
