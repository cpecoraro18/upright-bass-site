"""Writes the example bass-line MIDI files to assets/midi/.

Run from the repo root:  python tools/make_midi.py
No packages needed. Note numbers use C4 = 60, so E1 = 28 is the open E string
(Decent Sampler labels the same key "E0"). Every line stays between E1 and A2,
inside the instrument's playable range.
"""
import math
import os
import random
import struct
import zipfile

PPQ = 480
NOTE = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6,
        "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def n(name):
    """'F#1' -> 30 (C4 = 60)."""
    pitch, octave = name[:-1], int(name[-1])
    return 12 * (octave + 1) + NOTE[pitch]


def vlq(x):
    out = [x & 0x7F]
    x >>= 7
    while x:
        out.append((x & 0x7F) | 0x80)
        x >>= 7
    return bytes(reversed(out))


def write_midi(path, title, bpm, notes, numerator=4):
    """notes: list of (start_beat, length_beats, midi_note, velocity)."""
    events = []
    for start, length, note, vel in notes:
        on = round(start * PPQ)
        off = max(on + 1, round((start + length) * PPQ))
        events.append((on, 1, bytes([0x90, note, vel])))
        events.append((off, 0, bytes([0x80, note, 0])))
    events.sort(key=lambda e: (e[0], e[1]))

    tempo = round(60_000_000 / bpm)
    track = b""
    track += vlq(0) + b"\xff\x03" + vlq(len(title)) + title.encode()
    track += vlq(0) + b"\xff\x51\x03" + tempo.to_bytes(3, "big")
    track += vlq(0) + b"\xff\x58\x04" + bytes([numerator, 2, 24, 8])
    last = 0
    for tick, _, data in events:
        track += vlq(tick - last) + data
        last = tick
    track += vlq(0) + b"\xff\x2f\x00"

    with open(path, "wb") as f:
        f.write(b"MThd" + struct.pack(">IHHH", 6, 0, 1, PPQ))
        f.write(b"MTrk" + struct.pack(">I", len(track)) + track)


def swing(beat, amount=2 / 3):
    """Push off-beat eighths late (2/3 = triplet swing)."""
    whole = int(beat)
    frac = beat - whole
    if abs(frac - 0.5) < 1e-6:
        return whole + amount
    return beat


GHOST_KEYS = {"E": 62, "A": 64, "D": 65, "G": 67}  # the instrument's ghost-note keys, one per string
STRINGS = "EADG"
HITS = {"snap": 69, "slap": 71, "thump": 72, "tap": 74}  # A4 string snap, B4 palm slap, C5 low body thump, D5 high body tap


def string_of(key):
    return "E" if key <= 32 else "A" if key <= 37 else "D" if key <= 42 else "G"


def loosen(rng, notes, bpm, accent_24=True, ghosts=(0, 0), keep_long=1.5):
    """Plays the written line like a person (the recipe behind the walking-line preview Chris liked).

    Timing drifts slowly instead of jittering (drift = 0.8 * drift + gauss(0, 3.5 ms)), sits
    12 ms behind the beat, with beats 2 and 4 4 ms earlier. Velocity follows a 4-bar phrase
    arc and the pitch, keeps a little of the written accents, and stays in 50..112, so
    neighbouring notes rarely jump far. Lengths vary between 90 and 100 % of the written
    length (notes longer than keep_long beats keep theirs). ghosts=(lo, hi) adds a ghost note
    every lo..hi beats on the last triplet of a beat (0 = none).
    """
    sec = 60.0 / bpm
    ms = lambda x: x / 1000.0 / sec  # milliseconds -> beats
    written = [v for *_, v in notes]
    mean_v = sum(written) / len(written)
    out, drift, last_phrase = [], 0.0, -1
    for s, l, p, vel in sorted(notes):
        drift = 0.8 * drift + rng.gauss(0, 3.5)
        beat_in_bar = int(round(s)) % 4
        on_24 = abs(s - round(s)) < 0.05 and beat_in_bar in (1, 3)
        shift = 12 + drift - (4 if on_24 else 0)
        pos = (s % 16) / 16.0
        phrase = int(s // 16)
        v = (82 + 9 * math.sin(math.pi * min(1.0, pos * 1.15))
             + 0.35 * (p - 37) + 0.6 * (vel - mean_v) + rng.gauss(0, 2.5))
        if accent_24 and on_24:
            v += 6
        if phrase != last_phrase:
            v += 4
            last_phrase = phrase
        if l > keep_long:
            length = l
        elif 0.85 <= l <= 1.0:  # quarter notes: 90 to 100 % of the beat
            length = rng.uniform(0.9, 1.0)
        else:
            length = l * rng.uniform(0.93, 1.03)
        out.append((max(0.0, s + ms(shift)), length, p, int(max(50, min(112, round(v))))))
    # the ending comes down gently
    end = max(s for s, *_ in out)
    out = [(s, l, p, v - 6 if s >= end - 0.01 else v) for s, l, p, v in out]
    if ghosts[0]:
        nxt = rng.randint(*ghosts)
        written_starts = sorted(notes)
        for i, (s, l, p, vel) in enumerate(written_starts[:-1]):
            if s < nxt or abs(s - round(s)) > 0.05:
                continue
            following = written_starts[i + 1][0]
            if following - s < 0.99:  # only between notes a beat or more apart
                continue
            st = string_of(p)
            if rng.random() < 0.3:
                st = STRINGS[max(0, min(3, STRINGS.index(st) + rng.choice((-1, 1))))]
            t = round(s) + 2 / 3 + ms(10 + rng.uniform(-4, 4))
            out.append((t, 0.1 / sec, GHOST_KEYS[st], rng.randint(46, 62)))
            nxt = s + rng.randint(*ghosts)
    return sorted(out)


def quarters(bars, start_bar=0, vel=(96, 82, 90, 82), length=0.92):
    """bars: list of 'C2 Bb1 G1 Gb1' strings -> walking quarter notes."""
    out = []
    for b, bar in enumerate(bars):
        for i, name in enumerate(bar.split()):
            out.append(((start_bar + b) * 4 + i, length, n(name), vel[i % 4]))
    return out


# ---------------------------------------------------------------- the lines

def jazz_walking():
    """12-bar blues in F, walking quarters, then one more chorus and a final F."""
    chorus = [
        "F1 G1 A1 C2", "Bb1 D2 F2 E2", "Eb2 C2 A1 F1", "C2 Eb2 F2 A1",
        "Bb1 D2 F2 Ab2", "G2 F2 D2 B1", "C2 D2 Eb2 E2", "D2 F#2 A2 Ab2",
        "G2 F2 D2 Bb1", "C2 E2 G2 Gb2", "F2 C2 D2 A1", "G1 Bb1 C2 E2",
    ]
    chorus2 = [
        "F1 A1 C2 Eb2", "D2 Bb1 Ab1 A1", "Bb1 B1 C2 E1", "F1 C2 Eb2 A1",
        "Bb1 F1 Ab1 A1", "B1 D2 F2 E2", "Eb2 C2 A1 G1", "F#1 A1 C2 Ab1",
        "G1 A1 Bb1 B1", "C2 Bb1 G1 Gb1", "F1 A1 D2 F#1", "G1 Bb1 C2 E1",
    ]
    notes = quarters(chorus) + quarters(chorus2, start_bar=12)
    notes.append((24 * 4, 3.5, n("F1"), 100))
    return notes


def ballad():
    """Ballad changes in G minor: two-feel first, then walking."""
    two = [("C2", "G1"), ("F1", "C2"), ("Bb1", "F1"), ("Eb2", "Bb1"),
           ("A1", "Eb2"), ("D2", "A1"), ("G1", "D2"), ("G1", "Bb1")]
    notes = []
    for b, (a, c) in enumerate(two):
        notes.append((b * 4, 1.9, n(a), 86))
        notes.append((b * 4 + 2, 1.9, n(c), 72))
    walk = ["C2 Bb1 G1 Gb1", "F1 A1 C2 B1", "Bb1 D2 F2 E2", "Eb2 D2 C2 Bb1",
            "A1 C2 Eb2 C#2", "D2 F#2 A1 Ab1", "G1 Bb1 D2 F2", "G2 D2 Bb1 A1"]
    notes += quarters(walk, start_bar=8, vel=(88, 74, 80, 74), length=0.95)
    notes.append((16 * 4, 3.8, n("G1"), 84))
    return notes


def bossa():
    """Bossa nova: root and fifth with the classic dotted rhythm, straight eighths."""
    chords = [("D2", "A1"), ("G1", "D2"), ("C2", "G1"), ("C2", "G1"),
              ("E1", "B1"), ("A1", "E2"), ("D2", "A1"), ("G1", "D2"),
              ("D2", "A1"), ("G1", "D2"), ("C2", "G1"), ("A1", "E2"),
              ("D2", "A1"), ("G1", "D2"), ("C2", "G1"), ("C2", "G1")]
    notes = []
    for b, (root, fifth) in enumerate(chords):
        t = b * 4
        notes += [(t, 1.45, n(root), 84), (t + 1.5, 0.45, n(root), 62),
                  (t + 2, 1.45, n(fifth), 76), (t + 3.5, 0.45, n(fifth), 60)]
    notes.append((16 * 4, 3, n("C2"), 80))
    return notes


def tumbao():
    """Afro-Cuban tumbao: the fifth on the and of 2, the next root anticipated on 4."""
    prog = ["C2", "F1", "C2", "F1", "Ab1", "G1", "C2", "G1"] * 2
    fifth = {"C2": "G1", "F1": "C2", "Ab1": "Eb2", "G1": "D2"}
    notes = [(0, 1.4, n("C2"), 104)]
    for b, root in enumerate(prog):
        nxt = prog[b + 1] if b + 1 < len(prog) else "C2"
        t = b * 4
        notes.append((t + 1.5, 1.4, n(fifth[root]), 92))
        notes.append((t + 3, 2.4, n(nxt), 108))
    return notes


def country():
    """Country two-feel in G with walk-ups between the chords."""
    form = [
        [("G1", 2), ("D2", 2)], [("D2", 1), ("G1", 1), ("A1", 1), ("B1", 1)],
        [("C2", 2), ("G1", 2)], [("C2", 1), ("G1", 1), ("B1", 1), ("C#2", 1)],
        [("D2", 2), ("A1", 2)], [("D2", 1), ("C2", 1), ("B1", 1), ("A1", 1)],
        [("G1", 2), ("D2", 2)], [("G1", 1), ("D2", 1), ("F#1", 1), ("F1", 1)],
        [("E1", 2), ("B1", 2)], [("E1", 1), ("F#1", 1), ("G#1", 1), ("A1", 1)],
        [("A1", 2), ("E1", 2)], [("A1", 1), ("B1", 1), ("C#2", 1), ("C2", 1)],
        [("D2", 2), ("A1", 2)], [("D2", 1), ("A1", 1), ("F#1", 1), ("D2", 1)],
        [("G1", 2), ("D2", 2)], [("G1", 2)],
    ]
    notes = []
    for b, bar in enumerate(form):
        t = b * 4
        for i, (name, beats) in enumerate(bar):
            vel = 98 if i == 0 else 86
            notes.append((t, beats * 0.88, n(name), vel))  # let each note ring most of its length
            t += beats
    return notes


def blues_shuffle():
    """12-bar shuffle in E: up-and-down boogie line, swung pickups into each chord."""
    up = {"E": "E1 G#1 B1 C#2", "A": "A1 C#2 E2 F#2", "B": "B1 D#2 F#2 G#2"}
    down = {"E": "D2 C#2 B1 G#1", "A": "G2 F#2 E2 C#2"}
    bars = [up["E"], down["E"], up["E"], down["E"], up["A"], down["A"],
            up["E"], down["E"], up["B"], up["A"], up["E"], up["B"]]
    notes = quarters(bars, vel=(104, 86, 94, 86), length=0.8)
    # swung "and of 4" ghost note into every bar after the first
    for b in range(1, 12):
        prev_root = notes[(b - 1) * 4][2]
        notes.append((swing(b * 4 - 0.5), 0.25, prev_root, 64))
    notes.append((12 * 4, 2, n("E1"), 108))
    return notes


def lofi():
    """Lo-fi hip-hop in F: long, low notes walking down Bbmaj7, Am7, Gm7, Fmaj7, room for the drums."""
    prog = [("Bb1", "F2"), ("A1", "E2"), ("G1", "D2"), ("F1", "C2")]
    notes = []
    for b in range(8):
        root, fifth = prog[b % 4]
        t = b * 4
        notes += [(t, 2.9, n(root), 86), (t + 3.5, 0.45, n(fifth), 70)]
    notes.append((32, 3.5, n("Bb1"), 82))
    return notes


def slap_and_hits():
    """Rockabilly slap in E at a moderate swing: the slaps carry the groove the whole way,
    in quarter notes and swung eighths only (no 16ths or bursts), one hit at a time.
    Plucks on 1 and 3, the string snap on 2 and 4, the palm slap on some 4s, a swung
    pickup snap before some bars, and a two-bar break on the body thump and tap."""
    roots = [("E1", "B1"), ("E1", "B1"), ("A1", "E2"), ("A1", "E2"),
             ("E1", "B1"), ("E1", "B1"), ("B1", "F#1"), ("A1", "E2")]
    notes = []
    for b, (root, fifth) in enumerate(roots):
        t = b * 4
        notes += [(t, 0.75, n(root), 98), (t + 2, 0.75, n(fifth), 90)]
        notes.append((t + 1, 0.2, HITS["snap"], 96))
        notes.append((t + 3, 0.2, HITS["slap" if b % 2 == 0 and b >= 4 else "snap"], 96))
        if b % 2 == 1:
            notes.append((t + 3.5, 0.2, HITS["snap"], 80))  # swung pickup into the next bar
    t = 32  # break: the body, quarter notes and one swung pickup per bar
    for beat, hit, vel in [(0, "thump", 100), (1, "tap", 92), (2, "thump", 96), (3, "tap", 92),
                           (3.5, "slap", 82), (4, "thump", 100), (5, "tap", 92), (6, "thump", 96),
                           (7, "slap", 96), (7.5, "snap", 82)]:
        notes.append((t + beat, 0.2, HITS[hit], vel))
    for b, (root, fifth) in enumerate([("E1", "B1"), ("B1", "F#1")]):  # back in
        t = 40 + b * 4
        notes += [(t, 0.75, n(root), 98), (t + 2, 0.75, n(fifth), 90)]
        notes += [(t + 1, 0.2, HITS["snap"], 96), (t + 3, 0.2, HITS["slap"], 96)]
    notes.append((48, 2.5, n("E1"), 100))
    return notes


def walking_demo():
    """The page's solo demo: 12-bar blues in Bb, starting quiet and building."""
    bars = [
        "Bb1 D2 F2 Ab2", "Eb2 G2 Bb1 B1", "C2 D2 F2 E2", "F2 D2 Bb1 Ab1",
        "G1 Bb1 Eb2 E1", "F1 G1 Ab1 A1", "Bb1 F1 G1 Ab1", "A1 C2 G1 Gb1",
        "F1 A1 C2 Eb2", "F2 Eb2 C2 A1", "Bb1 G1 C2 F1", "Bb1 Ab1 G1 F#1",
    ]
    notes = []
    for b, bar in enumerate(bars):
        base = 48 + b * 5  # soft at the top, full by the last bars
        for i, name in enumerate(bar.split()):
            accent = 8 if i in (0, 2) else 0
            notes.append((b * 4 + i, 0.92, n(name), min(118, base + accent)))
    notes.append((48, 3.5, n("G1"), 104))
    notes.append((52, 3.5, n("Bb1"), 92))
    return notes



LINES = [
    # file slug, title, bpm, generator, swing eighths, loosen() options for the style
    ("jazz-walking-blues-in-f", "Jazz: walking blues in F", 168, jazz_walking, True, dict(ghosts=(4, 8))),
    ("jazz-ballad-in-g-minor", "Jazz ballad in G minor", 84, ballad, True, dict(accent_24=False, ghosts=(8, 12))),
    ("bossa-nova-in-c", "Bossa nova in C", 132, bossa, False, dict(accent_24=False)),
    ("afro-cuban-tumbao-in-c-minor", "Afro-Cuban tumbao in C minor", 184, tumbao, False, dict(accent_24=False)),
    ("country-two-feel-in-g", "Country two-feel in G", 116, country, False, dict(accent_24=False)),
    ("blues-shuffle-in-e", "Blues shuffle in E", 128, blues_shuffle, False, dict()),
    ("lofi-hip-hop-in-f", "Lo-fi hip-hop in F", 82, lofi, False, dict(accent_24=False, seed="lofi-a-long-notes")),  # the take Chris picked
    ("slap-and-body-hits-in-e", "Slap and body hits in E", 132, slap_and_hits, True, dict(accent_24=False)),
]


def main():
    out_dir = os.path.join(os.path.dirname(__file__), "..", "assets", "midi")
    os.makedirs(out_dir, exist_ok=True)
    for slug, title, bpm, gen, swung, feel in LINES:
        feel = dict(feel)
        rng = random.Random(feel.pop("seed", slug))  # same "human" feel every run
        notes = gen()
        if swung:
            notes = [(swing(s), l, p, v) for s, l, p, v in notes]
        notes = loosen(rng, notes, bpm, **feel)
        played = [p for _, _, p, _ in notes if p not in GHOST_KEYS.values() and p not in HITS.values()]
        lo, hi = min(played), max(played)
        assert 28 <= lo and hi <= 57, (slug, lo, hi)
        path = os.path.join(out_dir, f"{slug}.mid")
        write_midi(path, title, bpm, notes)
        ghosts = sum(1 for _, _, p, _ in notes if p in GHOST_KEYS.values())
        print(f"{path}  {bpm} bpm  notes {lo}-{hi}  {len(notes)} notes, {ghosts} ghost")

    # tools/walking-line.mid (the page's "Solo, dry" demo) is not made here any more: it is the
    # exact walking-line performance Chris picked in Dec 2026 ("Everything, played like a person").

    zip_path = os.path.join(out_dir, "upright-bass-example-midi.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for slug, *_ in LINES:
            z.write(os.path.join(out_dir, f"{slug}.mid"), f"{slug}.mid")
    print(zip_path)


if __name__ == "__main__":
    main()
