"""Mixes the "in a mix" demos: the solo bass render with its backing part under it.

    python3 tools/make_backing.py
    python3 tools/mix_demos.py <dir with the solo bass WAVs> <out_dir>

Renders tools/backing/<slug>.mid with FluidSynth and the FluidR3_GM SoundFont (MIT license;
on Ubuntu: apt install fluidsynth fluid-soundfont-gm), sets the backing 6 dB below the bass
(by loudness) so the bass stays in front, and writes <out_dir>/<slug>-mix.wav. Level the WAVs with
ffmpeg afterwards, like the solo demos (see README).
"""
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR = 48000
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
BACKING_DB = -6.0  # backing this much quieter than the bass, by loudness
DARKER = {"lofi-hip-hop-in-f": 4500}  # low-pass the lo-fi backing for a dustier sound


def loudness(x):
    """Integrated loudness in LUFS, measured by ffmpeg's EBU R128 filter (same meter as the levelling)."""
    tmp = "/tmp/_loudness.wav"
    sf.write(tmp, x, SR, subtype="FLOAT")
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", tmp, "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    os.remove(tmp)
    return float(err.rsplit("I:", 1)[1].split("LUFS")[0])


def main():
    solo_dir, out_dir = sys.argv[1], sys.argv[2]
    keep_stems = "--stems" in sys.argv  # also write the levelled backing alone
    backing_dir = os.path.join(os.path.dirname(__file__), "backing")
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(backing_dir)):
        if not name.endswith(".mid"):
            continue
        slug = name[:-4]
        tmp = os.path.join(out_dir, slug + "-backing.wav")
        subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.6", "-r", str(SR), "-F", tmp,
                        SF2, os.path.join(backing_dir, name)], check=True)
        back, sr = sf.read(tmp, dtype="float32")
        assert sr == SR, sr
        bass, sr = sf.read(os.path.join(solo_dir, slug + ".wav"), dtype="float32")
        if slug in DARKER:
            back = sosfilt(butter(2, DARKER[slug], "lowpass", fs=SR, output="sos"), back, axis=0)
        back = back * 10 ** ((loudness(bass) + BACKING_DB - loudness(back)) / 20)
        length = min(max(len(bass), len(back)), len(bass) + SR)  # no long cymbal tail past the bass
        back = back[:length]
        if keep_stems:
            sf.write(os.path.join(out_dir, slug + "-backing.wav"), back, SR, subtype="PCM_24")
        mix = np.zeros((length, 2), dtype=np.float32)
        mix[: len(bass)] += bass
        mix[: len(back)] += back
        fade = min(length, SR // 2)
        mix[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2
        mix *= 0.89 / np.abs(mix).max()
        path = os.path.join(out_dir, slug + "-mix.wav")
        sf.write(path, mix, SR, subtype="PCM_24")
        if not keep_stems:
            os.remove(tmp)
        print(path, round(length / SR, 1), "s")


if __name__ == "__main__":
    main()
