#!/usr/bin/env python3
"""music.py - the music and the sound effects of the Bytewerk intro, written here as text, out to src/gen/music.asm
for the player in src/player.asm.

An original piece in A minor in the manner of the mid-80s C64 game music: a driving pulse bass in octaves with
the drums in the same voice, chords played as fast arpeggios, a singing lead with delayed vibrato and slides,
pulse width sweeping up and down, drums that start with a burst of noise.

Pattern text: iN instrument, lN length in rows (a row is ROWF frames, a bar 16 rows), A4 / C#5 a note, r a rest,
~ glide into the next note, cm / cM / co / c4 / c7 / cP / c0 the chord for the arpeggio (minor, major, octave,
sus4, minor 7, power, none), F free (until the next pattern, a rest does not cut a sound the intro plays itself on
this voice).
Byte code: $00 rest, $01-$5f note (midi - 11), $60-$7f length (rows = b - $5f), $80-$8f instrument,
$90-$97 chord, $98 free, $99 glide, $ff end. Order lists: a pattern number, $fe i = go on at entry i.
The sections follow the scenes (src/intro.asm): their bar counts must match the scenes there.
Sound effects: a table of frames (control register, frequency high byte), played on voice 3 (see SFX).
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "gen", "music.asm")
ROWF = 6

NAMES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def midi(name):
    n, o = name[:-1], int(name[-1])
    return 12 * (o + 1) + NAMES[n]


# instruments:
#   wave, AD, SR, pulse width (12 bit), pitch drop per frame (high byte), gate off frames before the end,
#   flags (1 arpeggio, 2 pulse sweep, 4 bright filter (voice 1), 8 hard restart),
#   vibrato (0 = none, else depth: a semitone >> n), vibrato speed (frames per half swing, >= 2), vibrato delay,
#   first frame waveform (0 = none) and its frequency high byte (the drums), pulse sweep step
INS = {
    "bass":  (0x41, 0x08, 0x88, 0x300, 0, 2, 2 | 4 | 8, 0, 2, 0, 0, 0, 0x28),
    "bassL": (0x41, 0x0a, 0xa9, 0x500, 0, 3, 2, 0, 2, 0, 0, 0, 0x10),
    "arp":   (0x41, 0x06, 0xa8, 0x400, 0, 3, 1 | 2, 0, 2, 0, 0, 0, 0x30),
    "lead":  (0x41, 0x09, 0xa9, 0x600, 0, 2, 2, 3, 3, 14, 0, 0, 0x18),
    "kick":  (0x11, 0x08, 0x00, 0x000, 2, 1, 0, 0, 2, 0, 0x81, 0x30, 0),
    "snare": (0x81, 0x08, 0x00, 0x000, 1, 1, 0, 0, 2, 0, 0x41, 0x0c, 0),
    "hat":   (0x81, 0x02, 0x00, 0x000, 0, 1, 0, 0, 2, 0, 0, 0, 0),
    "ping":  (0x11, 0x0a, 0x0a, 0x000, 0, 1, 0, 4, 2, 8, 0, 0, 0),
    "heart": (0x11, 0x09, 0x00, 0x000, 1, 1, 0, 0, 2, 0, 0x81, 0x06, 0),
    "blip":  (0x41, 0x08, 0x48, 0x800, 0, 2, 0, 0, 2, 0, 0, 0, 0),
    "stab":  (0x41, 0x05, 0x64, 0x300, 0, 1, 1 | 2, 0, 2, 0, 0, 0, 0x40),
    "drone": (0x11, 0x99, 0xa8, 0x000, 0, 6, 0, 3, 7, 24, 0, 0, 0),
}
INSN = list(INS)
CHORDS = {"c0": 0, "cm": 1, "cM": 2, "co": 3, "c4": 4, "c7": 5, "cP": 6}
ARP = [(0, 0, 0), (0, 3, 7), (0, 4, 7), (0, 12, 0), (0, 5, 7), (0, 3, 10), (0, 7, 12), (0, 0, 0)]


def pat(text):
    out = []
    for t in text.split():
        if t[0] == "i":
            out.append(0x80 + INSN.index(t[1:]))
        elif t[0] == "l":
            n = int(t[1:])
            assert 1 <= n <= 32
            out.append(0x5f + n)
        elif t == "r":
            out.append(0)
        elif t in CHORDS:
            out.append(0x90 + CHORDS[t])
        elif t == "F":
            out.append(0x98)
        elif t[0] == "~":
            out.append(0x99)
            out += pat(t[1:])[:-1]
        else:
            n = midi(t) - 11
            assert 1 <= n <= 0x5f, t
            out.append(n)
    return out + [0xff]


def rows(text):
    """the length of a pattern in rows (a check)"""
    n, cur = 0, 0
    for t in text.split():
        t = t.lstrip("~")
        if t[0] == "l":
            cur = int(t[1:])
        elif t[0] in "ABCDEFG" or t == "r":
            n += cur
    return n


def per_chord(template, roots):
    """a bar per chord: R = the root (low), O = an octave up, H = two octaves up"""
    out = []
    for r in roots:
        n, o = r[:-1], int(r[-1])
        out.append(template.replace("R", r).replace("O", n + str(o + 1)).replace("H", n + str(o + 2)))
    return " ".join(out)


ROOTS = ["A1", "F1", "C2", "G1"]
ROOTS_T = ["A1", "F1", "G1", "E1"]
P = {
    "rest": "l16 r",
    "free": "F l16 r",
    # scene 0: a heart beats in the dark, a far sound swells
    "heart": "iheart l3 A2 l13 A2",
    "drone": "idrone l16 A4 l8 G4 E4 l16 A4 l8 C5 B4",
    # scene 1: the night; octave bass, chords as arpeggios, bells (the stars)
    "bassNight": per_chord("ibassL l4 R O R O", ROOTS),
    "arps": "iarp cm l16 A3 cM F3 cM C4 cM G3",
    "bells": "iping l4 E6 l12 r l6 A5 l2 C6 l8 r l4 G5 l12 r l2 B5 l2 D6 l12 r",
    # scene 2: the technician walks; a walking bass, hats, then the terminal (free)
    "bassWalk": per_chord("ibass l2 R O R O R O R O", ROOTS),
    "hats": " ".join(["ihat l2 C7 l1 C7 C7"] * 8),          # two bars
    # scene 3: the program (voice 3 free)
    "bassCalm": "ibassL l8 A1 A2 F1 F2 C2 C3 G1 G2",
    "arpsHalf": "iarp cm l16 A3 cM F3",
    "bassHalf": "ibassL l8 A1 A2 F1 F2",
    # scene 4: the robot; kick and bass, the riff
    "groove": per_chord("ikick l2 E4 ibass l2 R O O ikick l2 E4 ibass l2 R O O", ROOTS),
    "riff": "iblip l2 A4 C5 E5 A5 G5 E5 l4 r",
    "stabs": per_chord("istab cP l2 O O r O l1 O O l2 r O O", ROOTS),
    # scenes 5 and 6: the drive; 16th bass in octaves with kick and snare in the same voice
    "drive": per_chord("ikick l2 E4 ibass l1 R O isnare l2 C6 ibass l1 R O ikick l2 E4 ibass l1 O R isnare l2 C6 "
                       "ibass l1 O R", ROOTS),
    "driveT": per_chord("ikick l2 E4 ibass l1 R O isnare l2 C6 ibass l1 R O ikick l2 E4 ibass l1 O R isnare l2 C6 "
                        "ibass l1 O H", ROOTS_T),
    "chords": "istab " + " ".join(c + " l2 N N r N l1 N N l2 r N N".replace("N", n)
                                  for c, n in (("cm", "A4"), ("cM", "F4"), ("cM", "C5"), ("cM", "G4"))),
    "chordsT": "istab " + " ".join(c + " l2 N N r N l1 N N l2 r N N".replace("N", n)
                                   for c, n in (("cm", "A4"), ("cM", "F4"), ("cM", "G4"), ("cM", "E4"))),
    "leadA1": "ilead l4 E5 l2 A5 B5 l6 C6 l1 B5 A5 l8 A5 l2 G5 F5 l4 E5 "
              "l2 E5 G5 l4 C6 l2 B5 C6 l4 D6 l12 B5 l2 A5 G5",
    "leadA2": "ilead l2 A5 C6 E6 l4 D6 l2 C6 l4 B5 l6 C6 l2 A5 l8 F5 "
              "l2 G5 A5 l4 G5 l2 E5 G5 l4 C6 l8 ~D6 l4 B5 G5",
    "leadB": "ilead l4 E6 l2 D6 C6 l4 B5 l2 C6 A5 l12 ~C6 l2 A5 C6 "
             "l4 D6 l2 E6 D6 l4 B5 l2 G5 B5 l8 ~G#5 l4 B5 l2 D6 E6",
}
for name in ("drone", "bassNight", "arps", "bells", "bassWalk", "bassCalm", "groove", "stabs", "drive",
             "driveT", "chords", "chordsT", "leadA1", "leadA2", "leadB"):
    assert rows(P[name]) == 64, (name, rows(P[name]))
assert rows(P["heart"]) == 16 and rows(P["riff"]) == 16
assert rows(P["arpsHalf"]) == 32 and rows(P["hats"]) == 32 and rows(P["bassHalf"]) == 32

# the sections (scenes): bars, and per voice the order entries
SECTIONS = [
    # bars, voice 1, voice 2, voice 3
    (4, ["heart"] * 4, ["drone"], ["rest"] * 4),
    (8, ["bassNight"] * 2, ["arps"] * 2, ["bells"] * 2),
    (4, ["bassWalk"], ["arps"], ["hats", ("free", 2)]),
    (6, ["bassCalm", "bassHalf"], ["arps", "arpsHalf"], [("free", 6)]),
    (4, ["groove"], ["stabs"], [("free", 1), "riff", "riff", "riff"]),
    (8, ["drive"] * 2, ["chords"] * 2, ["leadA1", "leadA2"]),
    (8, ["driveT", "drive"], ["chordsT", "chords"], ["leadB", "leadA1"]),
]
PATN = list(P)

# sound effects on voice 3: AD, SR, then per frame (control, frequency high byte); control 0 ends it
SFX = {
    "click": (0x00, 0x00, [(0x81, 0xe0), (0x81, 0x90), (0x80, 0x90)]),
    "boot": (0x08, 0x80, [(0x11, 0x30)] * 6 + [(0x11, 0x48)] * 6 + [(0x11, 0x60)] * 10 + [(0x10, 0x60)] * 2),
    "power": (0x0c, 0xa0, [(0x41, 2 + i * 3 // 2) for i in range(44)]
              + [(0x41 if i % 4 < 2 else 0x11, 0x50) for i in range(12)] + [(0x40, 0x50)] * 2),
}
SFXN = list(SFX)


def main():
    o = ["// generated by tools/music.py - do not edit", ".const ROWF = %d" % ROWF, ".const NSECT = %d" % len(SECTIONS), ""]
    for clock, tag in ((985248, "P"), (1022727, "N")):
        lo, hi = [0], [0]
        for n in range(1, 0x61):
            f = 440.0 * 2 ** ((n + 11 - 69) / 12.0)
            v = min(0xffff, int(round(f * 16777216 / clock)))
            lo.append(v & 255)
            hi.append(v >> 8)
        o.append("freqLo%s: .byte %s" % (tag, ", ".join(map(str, lo))))
        o.append("freqHi%s: .byte %s" % (tag, ", ".join(map(str, hi))))
    cols = list(zip(*INS.values()))
    names = ("insWave", "insAD", "insSR", None, "insDrop", "insGate", "insFlags", "insVib", "insVibS", "insVibD",
             "insW1", "insF1", "insPwS")
    for name, col in zip(names, cols):
        if name is None:
            o.append("insPWLo: .byte %s" % ", ".join(str(v & 255) for v in col))
            o.append("insPWHi: .byte %s" % ", ".join(str(v >> 8) for v in col))
        else:
            o.append("%s: .byte %s" % (name, ", ".join("$%02x" % v for v in col)))
    for i, name in enumerate(INSN):
        o.append(".const I_%s = %d" % (name.upper(), i))
    o.append("arpTab: .byte " + ", ".join(str(v) for a in ARP for v in a))
    o.append("")
    for i, name in enumerate(PATN):
        o.append("pat_%s: .byte %s" % (name, ", ".join("$%02x" % b for b in pat(P[name]))))
    o.append("patLo: .byte " + ", ".join("<pat_%s" % n for n in PATN))
    o.append("patHi: .byte " + ", ".join(">pat_%s" % n for n in PATN))
    secidx = []
    for v in range(3):
        order, starts = [], []
        for sec in SECTIONS:
            starts.append(len(order))
            for e in sec[v + 1]:
                if isinstance(e, tuple) and e[0] == "free":
                    order += [PATN.index("free")] * e[1]
                else:
                    order.append(PATN.index(e))
        order += [0xfe, starts[-1]]           # the last section (the title) loops
        o.append("order%d: .byte %s" % (v, ", ".join(map(str, order))))
        secidx.append(starts)
    for v in range(3):
        o.append("secOrd%d: .byte %s" % (v, ", ".join(map(str, secidx[v]))))
    o.append("secBars: .byte %s" % ", ".join(str(s[0]) for s in SECTIONS))
    for i, name in enumerate(SFXN):
        o.append(".const SFX_%s = %d" % (name.upper(), i))
        ad, sr, frames = SFX[name]
        o.append("sfx_%s: .byte $%02x, $%02x, %s, 0" % (name, ad, sr, ", ".join("$%02x, $%02x" % f for f in frames)))
    o.append("sfxLo: .byte " + ", ".join("<sfx_%s" % n for n in SFXN))
    o.append("sfxHi: .byte " + ", ".join(">sfx_%s" % n for n in SFXN))
    open(OUT, "w").write("\n".join(o) + "\n")
    print("music: %d patterns, %d instruments, %d sections, %d bars before the title, %d sound effects"
          % (len(PATN), len(INSN), len(SECTIONS), sum(s[0] for s in SECTIONS[:-1]), len(SFXN)))


if __name__ == "__main__":
    main()
