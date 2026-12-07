#!/usr/bin/env python3
"""music.py - the music of the game (six zones, the title, the end) and the robot's notes, out to src/gen/music.asm for the
player of the intro (intro/src/player.asm; the pattern format, the instruments and the helpers are in
intro/tools/music.py).

Voices 1 and 2 play the zone's music: a loop of 4 bars on the zone's own chords (ZONE_CHORDS) in three sections
that grow with the puzzles solved in that zone (0: a calm bass; 1-2: kick, bass and arpeggios; 3 and more: the
drive with stabs). Then the title (a lead on voice 3) and the end (every zone once more while the robot plays the player's own
solutions, then the title's tune). Voice 3 is free:
the robot plays it. Every instruction it runs is a note on the chord of the moment (ROBOT), so a program always
fits the music, and a loop becomes a riff.
"""
import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "gen", "music.asm")
spec = importlib.util.spec_from_file_location("imusic", os.path.join(ROOT, "intro", "tools", "music.py"))
im = importlib.util.module_from_spec(spec)
spec.loader.exec_module(im)

# the zones (tools/levels.py ZONES): their chords, a bar each, as (root note of the chord in octave 4/5, minor or
# major); the bass plays the root two or three octaves down
ZONE_CHORDS = [
    [("A4", "m"), ("C5", "M"), ("G4", "M"), ("F4", "M")],       # 1 loading bay
    [("D5", "m"), ("A#4", "M"), ("F4", "M"), ("C5", "M")],      # 2 turning engine
    [("E5", "m"), ("C5", "M"), ("G4", "M"), ("D5", "M")],       # 3 sensor hall
    [("C5", "m"), ("G#4", "M"), ("A#4", "M"), ("G4", "M")],     # 4 counting room
    [("B4", "m"), ("G4", "M"), ("D5", "M"), ("A4", "M")],       # 5 heart of the machine
    [("F#4", "m"), ("D5", "M"), ("A4", "M"), ("E5", "M")],      # 6 the control room
]
# per zone: the calm bass, the groove (kick and bass in one voice) - a bar each, R the root, O an octave up
CALM = ["ibassL l4 R O R O", "ibassL l2 R r O r l4 R l2 O O", "ibassL l6 R l2 O l4 R O",
        "ibassL l3 R R l2 O l4 R O", "ibassL l2 R O R O l4 R l2 O R", "ibassL l4 R l2 O R l4 O l2 R O"]
GROOVE = ["ikick l2 E4 ibass l2 R O O ikick l2 E4 ibass l2 R O O",
          "ikick l2 E4 ibass l1 R R l2 O ikick l2 E4 ibass l2 R O ikick l2 E4 ibass l2 O",
          "ikick l2 E4 ibass l2 R isnare l2 C6 ibass l2 O ikick l2 E4 ibass l2 R isnare l2 C6 ibass l2 O",
          "ikick l3 E4 ibass l3 R l2 O ikick l2 E4 ibass l2 R O l2 R",
          "ikick l2 E4 ibass l1 R O O R isnare l2 C6 ibass l2 O ikick l2 E4 ibass l1 R O isnare l2 C6",
          "ikick l2 E4 ibass l2 R R O ikick l2 E4 ibass l2 O isnare l2 C6 ibass l2 R"]
DRIVE = ("ikick l2 E4 ibass l1 R O isnare l2 C6 ibass l1 R O ikick l2 E4 ibass l1 O R isnare l2 C6 "
         "ibass l1 O R")
STAB = ["l2 N r N N l1 N N l2 r N r", "l2 N N r N l2 r N l1 N N l2 N", "l4 N l2 r N l4 N l2 N N",
        "l1 N N l2 r N r l1 N N l2 N r N", "l2 N r N r N N l1 N N l2 N", "l2 N N r N l1 N N l2 N r N"]


def shift(note, octaves):
    return note[:-1] + str(int(note[-1]) + octaves)


def bass_roots(z):
    """the bass: the chord's root, octave 1 or 2"""
    out = []
    for n, _ in ZONE_CHORDS[z]:
        low = shift(n, -3)
        out.append(low if im.midi(low) >= im.midi("E1") else shift(n, -2))
    return out


def arps(z):
    return "iarp " + " ".join("c%s l16 %s" % (q, shift(n, -1)) for n, q in ZONE_CHORDS[z])


def stabs(z):
    return "istab " + " ".join("c%s " % q + STAB[z].replace("N", n) for n, q in ZONE_CHORDS[z])


P = {"rest": "l16 r", "free": "F l16 r"}
NZ = len(ZONE_CHORDS)
for z in range(NZ):
    roots = bass_roots(z)
    P["calm%d" % z] = im.per_chord(CALM[z], roots)
    P["groove%d" % z] = im.per_chord(GROOVE[z], roots)
    P["drive%d" % z] = im.per_chord(DRIVE, roots)
    P["arps%d" % z] = arps(z)
    P["stabs%d" % z] = stabs(z)
# the title: a lead over the loading bay's chords (8 bars)
P["titleA"] = ("ilead l4 E5 l2 A5 C6 l4 B5 A5 l6 G5 l2 E5 l8 C5 l2 D5 G5 B5 D6 l4 C6 B5 l12 A5 l4 r")
P["titleB"] = ("ilead l2 A5 C6 E6 C6 l8 D6 l4 C6 l2 B5 G5 l8 E5 l4 D5 G5 l2 B5 A5 l4 G5 l4 F5 A5 C6 B5")
for name, text in P.items():
    if name not in ("rest", "free"):
        assert im.rows(text) == 64, (name, im.rows(text))

SECTIONS = []
for z in range(NZ):
    # bars, voice 1, voice 2, voice 3 (each section loops)
    SECTIONS += [
        (4, ["calm%d" % z], ["rest"] * 4, ["free"] * 4),
        (4, ["groove%d" % z], ["arps%d" % z], ["free"] * 4),
        (4, ["drive%d" % z], ["stabs%d" % z], ["free"] * 4),
    ]
SEC_TITLE = len(SECTIONS)
SECTIONS.append((8, ["drive0"] * 2, ["stabs0"] * 2, ["titleA", "titleB"]))
SEC_END = len(SECTIONS)
# the end: every zone once more, 12 bars each (calm, groove, drive); voice 3 is free: the robot plays the player's own
# solutions, 2 bars for each puzzle (src/bytewerk.asm, endNote); then the title's tune over the drive
END_ZONE_BARS = 12
v1, v2, v3 = [], [], []
for z in range(NZ):
    v1 += ["calm%d" % z, "groove%d" % z, "drive%d" % z]
    v2 += ["rest"] * 4 + ["arps%d" % z, "stabs%d" % z]
    v3 += ["free"] * 12
SECTIONS.append((NZ * END_ZONE_BARS + 8, v1 + ["drive0"] * 2, v2 + ["stabs0"] * 2, v3 + ["titleA", "titleB"]))

# the robot's sounds (src/bytewerk.asm, SND_...): interval from the chord's root (T = + the third), instrument,
# gate frames
ROBOT = [
    ("none", 0, None, 0),
    ("move", 0, "blip", 8),
    ("bump", -12, "bass", 4),       # MOVE, GRAB or DROP that could not
    ("turnL", -5, "blip", 6),
    ("turnR", 7, "blip", 6),
    ("grab", "T", "ping", 8),
    ("drop", 12, "ping", 8),
    ("yes", 19, "blip", 2),         # IF true
    ("no", -17, "blip", 2),         # IF false
    ("add", "T", "blip", 4),
    ("sub", "T-12", "blip", 4),
]


import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vm  # noqa: E402
assert [r[0] for r in ROBOT] == vm.SOUNDS, "ROBOT and vm.SOUNDS must have the same order"


def fhi(name):
    """the frequency high byte (PAL) of a note"""
    f = 440.0 * 2 ** ((im.midi(name) - 69) / 12.0)
    return int(round(f * 16777216 / 985248)) >> 8


# sound effects on voice 3: AD, SR, then per frame (control, frequency high byte); control $11 triangle, $21 saw,
# $41 pulse (50 %), $81 noise; the gate bit off releases the note
def tones(wave, notes, frames):
    return [(wave, fhi(n)) for n in notes for _ in range(frames)]


SFX = {
    # a solution (bronze, silver): a rising A minor chord
    "solved": (0x09, 0xa0, tones(0x41, ("A4", "C5", "E5", "A5", "C6", "E6"), 4)
               + [(0x41, fhi("A6"))] * 16 + [(0x40, fhi("A6"))] * 2),
    # gold: the same chord quicker, then a trill on the top
    "gold": (0x09, 0xa0, tones(0x41, ("A4", "C5", "E5", "A5", "C6", "E6"), 3)
             + tones(0x41, ("A6", "E6") * 6, 2) + [(0x41, fhi("A6"))] * 12 + [(0x40, fhi("A6"))] * 2),
    # the program ended but the task is not done (or too many steps): three falling steps, the last one long
    "fail": (0x0a, 0x90, tones(0x41, ("E4", "D#4", "D4"), 8) + [(0x41, fhi("C#4"))] * 24 + [(0x40, fhi("C#4"))] * 2),
    # a value changed (+, -): a tick
    "tick": (0x00, 0x90, tones(0x11, ("C6",), 2) + [(0x10, fhi("C6"))]),
    # a line deleted: down a fifth
    "del": (0x00, 0x90, tones(0x11, ("G5", "C5"), 2) + [(0x10, fhi("C5"))]),
    # a key that does nothing here (an instruction of a later zone, a full program): a low buzz
    "err": (0x00, 0xa0, tones(0x21, ("C3",), 6) + [(0x20, fhi("C3"))]),
    # back to the program (F7): down an octave
    "stop": (0x00, 0x90, tones(0x11, ("C6", "G5", "C5"), 2) + [(0x10, fhi("C5"))]),
    # a zone's card: a rising whoosh of noise
    "card": (0x0a, 0x00, [(0x81, h) for h in range(0x08, 0x48, 4)] + [(0x80, 0x48)] * 2),
    # a help page: a short swish
    "page": (0x08, 0x00, [(0x81, h) for h in (0x50, 0x40, 0x30, 0x20)] + [(0x80, 0x20)]),
}


def main():
    o = ["// generated by tools/music.py - do not edit", ".label ROWF = %d" % im.ROWF, ".label NSECT = %d" % len(SECTIONS),
         ".label SEC_TITLE = %d" % SEC_TITLE, ".label SEC_END = %d" % SEC_END,
         ".label END_ZONE_BARS = %d" % END_ZONE_BARS, ""]
    for clock, tag in ((985248, "P"), (1022727, "N")):
        lo, hi = [0], [0]
        for n in range(1, 0x61):
            f = 440.0 * 2 ** ((n + 11 - 69) / 12.0)
            v = min(0xffff, int(round(f * 16777216 / clock)))
            lo.append(v & 255)
            hi.append(v >> 8)
        o.append("freqLo%s: .byte %s" % (tag, ", ".join(map(str, lo))))
        o.append("freqHi%s: .byte %s" % (tag, ", ".join(map(str, hi))))
    cols = list(zip(*im.INS.values()))
    names = ("insWave", "insAD", "insSR", None, "insDrop", "insGate", "insFlags", "insVib", "insVibS", "insVibD",
             "insW1", "insF1", "insPwS")
    for name, col in zip(names, cols):
        if name is None:
            o.append("insPWLo: .byte %s" % ", ".join(str(v & 255) for v in col))
            o.append("insPWHi: .byte %s" % ", ".join(str(v >> 8) for v in col))
        else:
            o.append("%s: .byte %s" % (name, ", ".join("$%02x" % v for v in col)))
    for i, name in enumerate(im.INSN):
        o.append(".label I_%s = %d" % (name.upper(), i))
    o.append("arpTab: .byte " + ", ".join(str(v) for a in im.ARP for v in a))
    patn = list(P)
    for name in patn:
        o.append("pat_%s: .byte %s" % (name, ", ".join("$%02x" % b for b in im.pat(P[name]))))
    o.append("patLo: .byte " + ", ".join("<pat_%s" % n for n in patn))
    o.append("patHi: .byte " + ", ".join(">pat_%s" % n for n in patn))
    secidx = []
    for v in range(3):
        order, starts = [], []
        for sec in SECTIONS:
            starts.append(len(order))
            order += [patn.index(e) for e in sec[v + 1]]
            order += [0xfe, starts[-1]]               # every section loops
        o.append("order%d: .byte %s" % (v, ", ".join(map(str, order))))
        secidx.append(starts)
    for v in range(3):
        o.append("secOrd%d: .byte %s" % (v, ", ".join(map(str, secidx[v]))))
    o.append("secBars: .byte %s" % ", ".join(str(s[0]) for s in SECTIONS))
    o.append("sfxLo: .byte " + ", ".join("<sfx_%s" % n for n in SFX))
    o.append("sfxHi: .byte " + ", ".join(">sfx_%s" % n for n in SFX))
    for i, name in enumerate(SFX):
        o.append(".label SFX_%s = %d" % (name.upper(), i))
        ad, sr, frames = SFX[name]
        o.append("sfx_%s: .byte $%02x, $%02x, %s, 0" % (name, ad, sr, ", ".join("$%02x, $%02x" % f for f in frames)))
    # the robot
    o.append("chordRoot: .byte " + ", ".join(str(im.midi(n) - 11) for z in ZONE_CHORDS for n, _ in z)
             + "   // per zone, per bar")
    o.append("chordThird: .byte " + ", ".join("3" if q == "m" else "4" for z in ZONE_CHORDS for _, q in z))
    for i, (name, *_r) in enumerate(ROBOT):
        o.append(".label SND_%s = %d" % (name.upper(), i))
    iv, tf, ins, gate = [], [], [], []
    for name, step, inst, g in ROBOT:
        third = isinstance(step, str)
        step = {"T": 0, "T-12": -12}.get(step, step) if third else step
        iv.append(step & 255)
        tf.append(1 if third else 0)
        ins.append(im.INSN.index(inst) if inst else 0)
        gate.append(g)
    o.append("sndStep: .byte " + ", ".join(map(str, iv)))
    o.append("sndThird: .byte " + ", ".join(map(str, tf)))
    o.append("sndIns: .byte " + ", ".join(map(str, ins)))
    o.append("sndGate: .byte " + ", ".join(map(str, gate)))
    open(OUT, "w").write("\n".join(o) + "\n")
    print("music: %d patterns, %d sections, %d robot sounds, %d sound effects" % (len(patn), len(SECTIONS), len(ROBOT),
                                                                              len(SFX)))


if __name__ == "__main__":
    main()
