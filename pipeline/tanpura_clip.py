#!/usr/bin/env python3
"""Per-clip śruti mix: the same drone, tonic, level and loudness target as tanpura.py, for one short clip.

    python3 pipeline/tanpura_clip.py OUT.mp3 CLIP.mp3 [CLIP.mp3 ...] [--gap 0.8]

Several clips are joined with --gap s of silence first (e.g. Gītā 1.21: half-verse + uvāca + verse). The drone
(retuned like tanpura.py) fades in over --lead s before the voice and out over --tail s after it, with no
whole-cycle padding. Level: --below dB under the chant's active RMS, then a two-pass loudnorm to --lufs
(-14, TP -1.5), encoded as mono MP3 at --sr Hz and --kbps. tanpura.py and the chapter mixes are untouched.
"""
import argparse, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf, librosa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import FFMPEG, DRONE                                            # noqa: E402
from tanpura import active_rms_db, loop_drone                               # noqa: E402
import json, re


def norm_wav(src, dst, lufs):
    af = f"loudnorm=I={lufs}:TP=-1.5:LRA=11"
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", src, "-af", af + ":print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr).group(0))
    af2 = (af + f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
           f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    return af2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("clips", nargs="+")
    ap.add_argument("--gap", type=float, default=0.8)
    ap.add_argument("--lead", type=float, default=0.4); ap.add_argument("--tail", type=float, default=1.0)
    ap.add_argument("--below", type=float, default=20)
    ap.add_argument("--drone", default=DRONE)
    ap.add_argument("--drone_sa", type=float, default=174.45); ap.add_argument("--sa", type=float, default=172.85)
    ap.add_argument("--lufs", type=float, default=-14)
    ap.add_argument("--sr", type=int, default=24000); ap.add_argument("--kbps", type=int, default=64)
    a = ap.parse_args()
    parts = []
    for i, f in enumerate(a.clips):
        y, sr = librosa.load(f, sr=None, mono=True)
        if i: parts.append(np.zeros(int(a.gap * sr), dtype=np.float32))
        parts.append(y)
    chant = np.concatenate(parts)
    lead, tail = int(a.lead * sr), int(a.tail * sr); n = lead + len(chant) + tail
    ratio = a.drone_sa / a.sa; info = sf.info(a.drone); dsr = info.samplerate
    need = int((n / sr + 5) / ratio * dsr) + dsr
    drone, _ = sf.read(a.drone, frames=min(need, info.frames), dtype="float32", always_2d=True)
    drone = librosa.resample(drone.mean(axis=1), orig_sr=dsr, target_sr=round(sr * ratio))
    dr = loop_drone(drone, sr, n)
    dr *= 10 ** ((active_rms_db(chant, sr) - a.below - active_rms_db(drone, sr)) / 20)
    env = np.ones(n); env[:lead] = np.linspace(0, 1, lead) ** 2; env[-tail:] = np.linspace(1, 0, tail) ** 2
    out = dr * env; out[lead:lead + len(chant)] += chant
    out /= max(1.0, np.abs(out).max() / 0.98)
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        sf.write(tmp.name, out.astype(np.float32), sr)
        af2 = norm_wav(tmp.name, None, a.lufs)
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        subprocess.run([FFMPEG, "-loglevel", "error", "-y", "-i", tmp.name, "-af", af2, "-ar", str(a.sr), "-ac", "1",
                        "-c:a", "libmp3lame", "-b:a", f"{a.kbps}k", a.out], check=True)
    print(f"{a.out}  {n/sr:.2f}s  {os.path.getsize(a.out)} bytes")


if __name__ == "__main__":
    main()
