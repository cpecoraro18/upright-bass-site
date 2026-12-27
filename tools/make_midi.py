"""Writes the example bass-line MIDI files to assets/midi/.

Run from the repo root:  python tools/make_midi.py
No packages needed. Note numbers use C4 = 60, so E1 = 28 is the open E string
(Decent Sampler labels the same key "E0"). Every line stays between E1 and A2,
inside the instrument's playable range.
"""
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


def human(rng, notes, t=0.012, v=6):
    out = []
    for s, l, p, vel in notes:
        out.append((max(0, s + rng.uniform(-t, t)), l, p, max(1, min(127, vel + rng.randint(-v, v)))))
    return out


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
        notes += [(t, 1.35, n(root), 84), (t + 1.5, 0.4, n(root), 62),
                  (t + 2, 1.35, n(fifth), 76), (t + 3.5, 0.4, n(fifth), 60)]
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
            notes.append((t, beats * 0.7, n(name), vel))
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
    """Lo-fi hip-hop: lazy, swung sixteenths, room left for the drums."""
    chords = [("F1", "C2"), ("E1", "B1"), ("D2", "A1"), ("C2", "G1")]
    roots = [n(c[0]) for c in chords]
    notes = []
    sw = 0.06  # sixteenth swing, in beats
    for b in range(8):
        root, fifth = chords[b % 4]
        nxt = roots[(b + 1) % 4]
        t = b * 4
        notes += [
            (t, 1.2, n(root), 90),
            (t + 1.75 + sw, 0.22, n(root), 58),
            (t + 2.5, 0.7, n(fifth), 78),
            (t + 3.5, 0.4, nxt - 1 if b % 2 else nxt + 1, 70),
        ]
        if b % 4 == 3:
            notes.append((t + 3.25 + sw, 0.2, n(root), 55))
    notes.append((32, 3, n("F1"), 88))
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


# Not a download: the MIDI behind the page's "Solo, dry" walking-line demo.
DEMO = ("walking-line", "Walking line demo, blues in Bb", 132, walking_demo, True)

LINES = [
    # file slug, title, bpm, generator, swing eighths
    ("jazz-walking-blues-in-f", "Jazz: walking blues in F", 168, jazz_walking, True),
    ("jazz-ballad-in-g-minor", "Jazz ballad in G minor", 84, ballad, True),
    ("bossa-nova-in-c", "Bossa nova in C", 132, bossa, False),
    ("afro-cuban-tumbao-in-c-minor", "Afro-Cuban tumbao in C minor", 184, tumbao, False),
    ("country-two-feel-in-g", "Country two-feel in G", 116, country, False),
    ("blues-shuffle-in-e", "Blues shuffle in E", 128, blues_shuffle, False),
    ("lofi-hip-hop-in-f", "Lo-fi hip-hop in F", 82, lofi, False),
]


def main():
    out_dir = os.path.join(os.path.dirname(__file__), "..", "assets", "midi")
    os.makedirs(out_dir, exist_ok=True)
    for slug, title, bpm, gen, swung in LINES:
        rng = random.Random(slug)  # same "human" feel every run
        notes = gen()
        if swung:
            notes = [(swing(s), l, p, v) for s, l, p, v in notes]
        notes = human(rng, notes)
        lo = min(p for _, _, p, _ in notes)
        hi = max(p for _, _, p, _ in notes)
        assert 28 <= lo and hi <= 57, (slug, lo, hi)
        path = os.path.join(out_dir, f"{slug}.mid")
        write_midi(path, title, bpm, notes)
        print(f"{path}  {bpm} bpm  notes {lo}-{hi}  {len(notes)} events")

    slug, title, bpm, gen, swung = DEMO
    notes = human(random.Random(slug), [(swing(s), l, p, v) for s, l, p, v in gen()])
    path = os.path.join(os.path.dirname(__file__), f"{slug}.mid")
    write_midi(path, title, bpm, notes)
    print(path)

    zip_path = os.path.join(out_dir, "upright-bass-example-midi.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for slug, *_ in LINES:
            z.write(os.path.join(out_dir, f"{slug}.mid"), f"{slug}.mid")
    print(zip_path)


if __name__ == "__main__":
    main()
