"""Backing parts (drums plus keys or guitar) for the "in a mix" versions of three demos.

Writes tools/backing/<slug>.mid, one General MIDI file per style. They're rendered with
FluidSynth and the FluidR3_GM SoundFont (MIT license, Frank Wen), then mixed under the bass:
see mix_demos.py. The backing is only for the demos: it doesn't come with the plugin, and
these files aren't offered for download.

The parts follow the bass lines in make_midi.py bar for bar: same tempo, same chords, same
ending. They're kept simple and soft so the bass stays in front.
"""
import os
import random

import mido

PPQ = 480
NOTE = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6,
        "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def n(name):
    pitch, octave = name[:-1], int(name[-1])
    return 12 * (octave + 1) + NOTE[pitch]


def chord(names):
    return [n(x) for x in names.split()]


# GM drum keys
KICK, STICK, SNARE, BRUSH_TAP, HAT, PEDAL_HAT, RIDE, SHAKER = 36, 37, 38, 39, 42, 44, 51, 70


class Part:
    def __init__(self, rng):
        self.rng = rng
        self.events = []  # (beat, length, channel, note, velocity)

    def hit(self, beat, note, vel, length=0.1, ch=9, jitter=0.006):
        beat += self.rng.gauss(0, jitter)
        vel = max(1, min(127, round(vel + self.rng.gauss(0, 4))))
        self.events.append((max(0, beat), length, ch, note, vel))

    def strum(self, beat, notes, vel, length, ch=0, spread=0.012):
        for i, p in enumerate(notes):
            self.hit(beat + i * spread, p, vel - i * 2, length, ch, jitter=0.003)


def write(path, title, bpm, part, programs):
    mid = mido.MidiFile(ticks_per_beat=PPQ)
    track = mido.MidiTrack()
    mid.tracks.append(track)
    track.append(mido.MetaMessage("track_name", name=title, time=0))
    track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=0))
    msgs = []
    for ch, prog in programs.items():
        msgs.append((0, 0, mido.Message("program_change", channel=ch, program=prog)))
    for beat, length, ch, note, vel in part.events:
        on = round(beat * PPQ)
        msgs.append((on, 2, mido.Message("note_on", channel=ch, note=note, velocity=vel)))
        msgs.append((max(on + 1, round((beat + length) * PPQ)), 1,
                     mido.Message("note_off", channel=ch, note=note, velocity=0)))
    msgs.sort(key=lambda m: (m[0], m[1]))
    last = 0
    for tick, _, msg in msgs:
        track.append(msg.copy(time=tick - last))
        last = tick
    mid.save(path)


def bossa(rng):
    """Bossa in C, 132 bpm, 16 bars: brushes and a nylon-string guitar."""
    chords = ["F3 A3 C4 E4", "F3 G3 B3 D4", "E3 G3 B3 D4", "E3 G3 B3 D4",
              "G#3 B3 D4 F4", "G3 A3 C#4 E4", "F3 A3 C4 E4", "F3 G3 B3 D4",
              "F3 A3 C4 E4", "F3 G3 B3 D4", "E3 G3 B3 D4", "G3 A3 C#4 E4",
              "F3 A3 C4 E4", "F3 G3 B3 D4", "E3 G3 B3 D4", "E3 G3 B3 D4"]
    p = Part(rng)
    for b, c in enumerate(chords):
        t = b * 4
        for e in range(8):  # brush taps on the eighths, a little louder on the beat
            p.hit(t + e * 0.5, BRUSH_TAP, 46 if e % 2 == 0 else 34)
        for k in (0, 1.5, 2, 3.5):  # kick doubles the bass rhythm, softly
            p.hit(t + k, KICK, 50 if k in (0, 2) else 38)
        clave = (0, 1.5, 3) if b % 2 == 0 else (1, 2.5)  # bossa rim pattern over two bars
        for k in clave:
            p.hit(t + k, STICK, 52)
        for k, l in ((0, 0.9), (1.5, 0.4), (2.5, 0.9)):  # guitar comp
            p.strum(t + k, chord(c), 56, l)
    p.hit(64, KICK, 52)
    p.strum(64, chord("E3 G3 B3 D4"), 58, 3, spread=0.03)
    p.hit(64, BRUSH_TAP, 50, length=1)
    return p, {0: 24, 9: 40}  # nylon guitar, brush kit


def country(rng):
    """Country two-feel in G, 116 bpm, 16 bars: light kit and steel-string guitar on 2 and 4."""
    bars = ["G", "G", "C", "C", "D", "D", "G", "G", "E", "E", "A", "A", "D", "D", "G", "G"]
    shapes = {"G": "G3 B3 D4 G4", "C": "G3 C4 E4 G4", "D": "A3 D4 F#4 A4",
              "E": "G#3 B3 D4 E4", "A": "G3 C#4 E4 A4"}
    p = Part(rng)
    for b, name in enumerate(bars[:-1]):
        t = b * 4
        for beat in range(4):
            p.hit(t + beat, KICK if beat in (0, 2) else STICK, 54 if beat in (0, 2) else 50)
            p.hit(t + beat, HAT, 44)
            p.hit(t + beat + 0.5, HAT, 30)
        for k in (1, 3):  # boom-chick: the bass plays the boom, the guitar the chick
            p.strum(t + k, chord(shapes[name]), 58, 0.45)
    p.hit(60, KICK, 58)
    p.hit(60, 49, 44, length=2)  # soft crash on the last chord
    p.strum(60, chord(shapes["G"]), 60, 2, spread=0.035)
    return p, {0: 25, 9: 0}  # steel guitar, standard kit


def lofi(rng):
    """Lo-fi hip-hop in F, 82 bpm, 8 bars: lazy kit and an electric piano."""
    prog = ["A3 C4 D4 F4", "G3 B3 C4 E4", "F3 A3 Bb3 D4", "E3 G3 A3 C4"]
    p = Part(rng)
    swing = lambda beat: int(beat) + (0.62 if beat % 1 else 0)  # lazy swung eighths
    for b in range(8):
        t = b * 4
        for k in (0, 2.5) if b % 2 == 0 else (0, 2.5, 3.62):  # boom-bap pickup every other bar
            p.hit(t + k, KICK, 70)
        for k in (1, 3):
            p.hit(t + k + 0.03, SNARE, 60)  # snare a touch late
        for e in range(8):
            p.hit(t + swing(e * 0.5), HAT, 40 if e % 2 == 0 else 26)
        c = chord(prog[b % 4])
        p.strum(t, c, 52, 2.4, spread=0.02)
        p.strum(t + swing(3.5) - 1, c, 40, 1.2, spread=0.02)  # small push on the and of 3
    p.hit(32, KICK, 66)
    p.strum(32, chord(prog[0]), 52, 3.5, spread=0.03)
    return p, {0: 4, 9: 0}  # electric piano 1, standard kit


STYLES = [
    ("bossa-nova-in-c", "Bossa nova in C (backing)", 132, bossa),
    ("country-two-feel-in-g", "Country two-feel in G (backing)", 116, country),
    ("lofi-hip-hop-in-f", "Lo-fi hip-hop in F (backing)", 82, lofi),
]


def main():
    out_dir = os.path.join(os.path.dirname(__file__), "backing")
    os.makedirs(out_dir, exist_ok=True)
    for slug, title, bpm, gen in STYLES:
        part, programs = gen(random.Random(slug))
        path = os.path.join(out_dir, slug + ".mid")
        write(path, title, bpm, part, programs)
        print(path, len(part.events), "notes")


if __name__ == "__main__":
    main()
