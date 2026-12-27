"""Renders the example MIDI through the instrument's SFZ, as audio demos for the site.

    python tools/render_demos.py "path/to/Chris Pecoraro Upright Bass.sfz" out_dir

Writes one 48 kHz stereo WAV per file in assets/midi/, plus tools/walking-line.mid (the
page's solo demo), to out_dir. It plays the SFZ the way an SFZ player would with the
preset's default knob settings (set_ccN): each mic group at its default level, round
robins in turn, velocity layers, per-region tune and volume, the default attack and
release, and the global high-pass filter (cutoff_onccN is in cents). The EQ bands sit
at 0 dB by default and are skipped. Encode and level the WAVs with ffmpeg afterwards
(see README). Needs numpy, scipy, soundfile and mido.
"""
import os
import re
import sys

import mido
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR = 48000


def parse_sfz(path):
    text = open(path, encoding="utf-8").read()
    text = re.sub(r"//[^\n]*", "", text)
    control, global_, regions = {}, {}, []
    group = {}
    section = None
    for tok in re.finditer(r"<(\w+)>|(\w+)=([^\s<]+)", text):
        if tok.group(1):
            section = tok.group(1)
            if section == "group":
                group = {}
            elif section == "region":
                regions.append(dict(global_, **group))
            continue
        key, val = tok.group(2), tok.group(3)
        target = {"control": control, "global": global_, "group": group}.get(section)
        if section == "region":
            regions[-1][key] = val
        elif target is not None:
            target[key] = val
    ccs = {int(k[6:]): int(v) for k, v in control.items() if k.startswith("set_cc")}
    return regions, ccs


def active(region, ccs):
    for k, v in region.items():
        m = re.fullmatch(r"(lo|hi)cc(\d+)", k)
        if m:
            cc = ccs.get(int(m.group(2)), 0)
            if m.group(1) == "lo" and cc < int(v):
                return False
            if m.group(1) == "hi" and cc > int(v):
                return False
    return True


def cc_gain(region, ccs):
    """amplitude_onccN = percent at CC 127; regions without one play at 100%."""
    g = 1.0
    for k, v in region.items():
        m = re.fullmatch(r"amplitude_oncc(\d+)", k)
        if m:
            g *= float(v) / 100.0 * ccs.get(int(m.group(1)), 0) / 127.0
    return g


_cache = {}


def load(path):
    if path not in _cache:
        data, sr = sf.read(path, dtype="float32", always_2d=True)
        assert sr == SR, (path, sr)
        if data.shape[1] == 1:
            data = np.repeat(data, 2, axis=1)
        _cache[path] = data
    return _cache[path]


def render(sfz_path, mid_path):
    regions, ccs = parse_sfz(sfz_path)
    base = os.path.dirname(sfz_path)
    regions = [r for r in regions if active(r, ccs)]
    g = regions[0]
    veltrack = (float(g.get("amp_veltrack", 0)) + float(g.get("amp_veltrack_oncc46", 0)) * ccs.get(46, 0) / 127) / 100
    attack = float(g.get("ampeg_attack", 0.002)) + float(g.get("ampeg_attack_oncc44", 0)) * ccs.get(44, 0) / 127
    release = float(g.get("ampeg_release", 0.05)) + float(g.get("ampeg_release_oncc45", 0)) * ccs.get(45, 0) / 127
    seq_length = int(g.get("seq_length", 1))

    # note list from the MIDI file, in seconds
    mid = mido.MidiFile(mid_path)
    t, on, notes = 0.0, {}, []
    for msg in mid:
        t += msg.time
        if msg.type == "note_on" and msg.velocity > 0:
            on[msg.note] = (t, msg.velocity)
        elif msg.type in ("note_off", "note_on") and msg.note in on:
            start, vel = on.pop(msg.note)
            notes.append((start, t, msg.note, vel))
    notes.sort()

    total = int((notes[-1][1] + release + 0.6) * SR)
    out = np.zeros((total, 2), dtype=np.float32)
    seq = {}
    for start, end, key, vel in notes:
        pos = seq.get(key, 0) % seq_length + 1
        seq[key] = seq.get(key, 0) + 1
        amp_vel = (1 - veltrack) + veltrack * (vel / 127) ** 2
        for r in regions:
            if not (int(r.get("lokey", 0)) <= key <= int(r.get("hikey", 127))):
                continue
            if not (int(r.get("lovel", 1)) <= vel <= int(r.get("hivel", 127))):
                continue
            if int(r.get("seq_position", 1)) != pos:
                continue
            data = load(os.path.join(base, r["sample"].replace("\\", "/")))
            cents = (key - int(r.get("pitch_keycenter", key))) * 100 + float(r.get("tune", 0))
            rate = 2 ** (cents / 1200)
            held = end - start
            n_out = int((held + release) * SR)
            idx = np.arange(n_out) * rate
            idx = idx[idx < len(data) - 1]
            seg = np.stack([np.interp(idx, np.arange(len(data)), data[:, c]) for c in (0, 1)], axis=1)
            env = np.ones(len(seg), dtype=np.float32)
            a = min(len(seg), max(1, int(attack * SR)))
            env[:a] = np.linspace(0, 1, a)
            h = int(held * SR)
            if h < len(seg):
                rel = len(seg) - h
                env[h:] *= np.linspace(1, 0, rel) ** 2
            gain = 10 ** (float(r.get("volume", 0)) / 20) * cc_gain(r, ccs) * amp_vel
            s = int(start * SR)
            seg = (seg * env[:, None] * gain).astype(np.float32)
            stop = min(total, s + len(seg))
            out[s:stop] += seg[: stop - s]
    if g.get("fil_type", "").startswith("hpf"):
        cents = sum(float(v) * ccs.get(int(k[11:]), 0) / 127 for k, v in g.items() if k.startswith("cutoff_oncc"))
        hz = float(g.get("cutoff", 20)) * 2 ** (cents / 1200)
        order = 4 if "4p" in g["fil_type"] else 2
        out = sosfilt(butter(order, hz, "highpass", fs=SR, output="sos"), out, axis=0).astype(np.float32)
    peak = np.abs(out).max()
    return out / peak * 0.89 if peak > 0 else out


def main():
    sfz_path, out_dir = sys.argv[1], sys.argv[2]
    midi_dir = os.path.join(os.path.dirname(__file__), "..", "assets", "midi")
    os.makedirs(out_dir, exist_ok=True)
    files = [os.path.join(midi_dir, x) for x in sorted(os.listdir(midi_dir)) if x.endswith(".mid")]
    files.append(os.path.join(os.path.dirname(__file__), "walking-line.mid"))
    for mid_path in files:
        name = os.path.basename(mid_path)
        if True:
            audio = render(sfz_path, mid_path)
            path = os.path.join(out_dir, name[:-4] + ".wav")
            sf.write(path, audio, SR, subtype="PCM_24")
            print(path, round(len(audio) / SR, 1), "s")


if __name__ == "__main__":
    main()
