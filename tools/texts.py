#!/usr/bin/env python3
"""texts.py - the screens of Bytewerk around the puzzles: the logo, the zone cards, the help pages, the end.
Writes src/gen/texts.asm (screen codes, every line padded to its width, so the code can print them blindly).

    python tools/texts.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import levels  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "gen", "texts.asm")
import tiles  # noqa: E402
LOGO0 = tiles.SMALL + 4 + list(tiles.SMALLS).index("LOGO0")   # the logo's blocks: LOGO0 + their neighbours

# the logo: BYTEWERK in blocks, 5 rows of 40 characters (W is 5 wide, the others 4, one column between them).
# The blocks join their neighbours up, down, left and right (tools/tiles.py: logo_block), so the letters have
# no diagonals.
FONT = {
    "B": ["###.", "#..#", "####", "#..#", "####"],
    "Y": ["#..#", "#..#", "####", ".##.", ".##."],
    "T": ["####", ".##.", ".##.", ".##.", ".##."],
    "E": ["####", "#...", "###.", "#...", "####"],
    "W": ["#...#", "#...#", "#.#.#", "#.#.#", "#####"],
    "R": ["###.", "#..#", "####", "#.#.", "#.##"],
    "K": ["#.##", "#.#.", "###.", "#.#.", "#.##"],
}

# the zone cards: what is new in the zone (at most 34 characters a line, 6 lines)
CARDS = [
    ["THE ROBOT DOES WHAT ITS PROGRAM",
     "SAYS, ONE LINE AFTER THE OTHER.",
     "",
     "M MOVE  L TURN LEFT  R TURN RIGHT",
     "G GRAB  D DROP",
     "PUT THE CRATES ON THE LIFTS."],
    ["NEW: J JUMP GOES ON AT ANOTHER",
     "LINE. JUMP BACK, AND THE ROBOT",
     "DOES THE SAME LINES AGAIN: A LOOP.",
     "",
     "+ AND - CHOOSE THE LINE.",
     "SIXTEEN LINES ARE NOT MUCH HERE."],
    ["NEW: S IF SEE - WHAT IS IN FRONT?",
     "NEW: H IF HOLD - WHAT IS IN HAND?",
     "",
     "WHEN IT IS NOT TRUE, THE ROBOT",
     "SKIPS THE NEXT LINE.",
     "+ AND - CHOOSE WHAT TO ASK."],
    ["THE SENSORS ARE OFF IN THIS ROOM.",
     "THE ROBOT MUST COUNT.",
     "",
     "NEW: A ADD AND U SUB CHANGE ITS",
     "COUNT. NEW: Z IF ZERO - IS IT 0?",
     "IF NOT, IT SKIPS THE NEXT LINE."],
    ["TWO ROBOTS, EACH WITH A PROGRAM.",
     "THEY TAKE TURNS: ONE LINE EACH.",
     "CRSR RIGHT SWITCHES THE PROGRAM.",
     "",
     "NEW: W WAIT - LET THE OTHER GO.",
     "IF SEE ROBOT: THE OTHER IN FRONT?"],
]
CARDW, CARDH = 34, 6

# the help pages: 18 lines of at most 38 characters
HELP = [
    ["HOW TO PLAY",
     "",
     "EVERY PUZZLE IS A ROOM WITH CRATES",
     "AND LIFTS. THE TASK AT THE TOP SAYS",
     "WHICH CRATES MUST GO ON A LIFT.",
     "",
     "YOU DO NOT STEER THE ROBOT: YOU WRITE",
     "ITS PROGRAM, AT MOST 16 LINES, ON THE",
     "RIGHT. THEN THE ROBOT RUNS IT, LINE",
     "BY LINE, AND EVERY LINE IS A NOTE IN",
     "THE MUSIC OF THE MACHINE.",
     "",
     "F1 RUN       F3 RUN FAST",
     "F5 ONE STEP  F7 STOP, BACK TO EDITING",
     "",
     "N P   THE NEXT OR PREVIOUS PUZZLE",
     "RUN/STOP  BACK TO THE TITLE",
     ""],
    ["WRITING A PROGRAM",
     "",
     "A LETTER PUTS ITS INSTRUCTION AT THE",
     "CURSOR (THE LINES BELOW MOVE DOWN):",
     "",
     "M MOVE      L TURN LEFT  R TURN RIGHT",
     "G GRAB      D DROP       J JUMP",
     "S IF SEE    H IF HOLD    W WAIT",
     "A ADD       U SUB        Z IF ZERO",
     "",
     "+ AND -       THE LINE'S ARGUMENT",
     "CRSR UP/DOWN  THE CURSOR",
     "DEL           DELETE THE LINE",
     "SHIFT CLR     A NEW PROGRAM",
     "CRSR RIGHT    THE OTHER ROBOT",
     "",
     "THE ZONES OPEN THE INSTRUCTIONS",
     "ONE BY ONE."],
    ["MEDALS",
     "",
     "SOLVED: BRONZE.",
     "AT MOST PAR LINES OR STEPS: SILVER.",
     "BOTH: GOLD.",
     "",
     "THE PAR IS ON THE RIGHT, NEXT TO NOW.",
     "LINES COUNTS BOTH PROGRAMS WHEN TWO",
     "ROBOTS WORK TOGETHER.",
     "",
     "A PUZZLE OPENS WHEN THE ONE BEFORE IT",
     "IS SOLVED - YOU MAY SKIP ONE.",
     "",
     "THE BEST MEDALS ARE SAVED ON THE",
     "DISK AS BYTEWERK.SAV WHEN YOU GO ON",
     "TO ANOTHER PUZZLE.",
     "",
     ""],
    ["THE WORKSHOP",
     "",
     "F5 ON THE TITLE: BUILD A ROOM OF YOUR",
     "OWN, THEN WRITE ITS PROGRAM.",
     "",
     "CRSR          THE CELL (SHIFT: BACK)",
     "W WALL        L LIFT",
     "R RED CRATE   B BLUE CRATE",
     "SPACE         FLOOR",
     "1 ROBOT A     2 ROBOT B",
     "              (AGAIN: IT TURNS)",
     "G             WHICH CRATES MUST GO",
     "              ON A LIFT",
     "",
     "F1 TURNS THE ROOM INTO A PUZZLE WITH",
     "EVERY INSTRUCTION. N OR P IN IT: BACK",
     "TO BUILDING. THE ROOM IS SAVED WITH",
     "YOUR MEDALS. IT HAS NO PAR, NO MEDAL."],
]
HELPW, HELPH = 38, 18

# the end: lines under the zones
END = ["THE MACHINE IS ALIVE.", "", "EVERY ZONE RUNS ON YOUR PROGRAMS.", "THANK YOU, PROGRAMMER."]
ENDW = 38


def code(ch):
    """a character as a screen code (upper case set)"""
    if "A" <= ch <= "Z":
        return ord(ch) - 64
    assert ch in " !\"#$%&'()*+,-./0123456789:;<=>?", ch
    return ord(ch)


def line(text, width, centre=False):
    assert len(text) <= width, (text, len(text), width)
    text = text.center(width) if centre else text.ljust(width)
    return [code(c) for c in text]


def logo_grid():
    grid = []
    for y in range(5):
        r = []
        for i, ch in enumerate("BYTEWERK"):
            if i:
                r.append(0)
            r += [1 if c == "#" else 0 for c in FONT[ch][y]]
        assert len(r) == 40, len(r)
        grid.append(r)
    return grid


def logo():
    g = logo_grid()
    rows = []
    for y in range(5):
        for x in range(40):
            if not g[y][x]:
                rows.append(32)
                continue
            rows.append(LOGO0 + (1 if y > 0 and g[y - 1][x] else 0) + (2 if y < 4 and g[y + 1][x] else 0) +
                        (4 if x > 0 and g[y][x - 1] else 0) + (8 if x < 39 and g[y][x + 1] else 0))
    return rows


def emit(o, label, data):
    o.append("%s:" % label)
    for i in range(0, len(data), 40):
        o.append("        .byte " + ", ".join(str(b) for b in data[i:i + 40]))


def main():
    o = ["// generated by tools/texts.py - do not edit",
         ".label CARDW = %d" % CARDW, ".label CARDH = %d" % CARDH, ".label HELPW = %d" % HELPW,
         ".label HELPH = %d" % HELPH, ".label NHELP = %d" % len(HELP), ".label ENDW = %d" % ENDW,
         ".label NEND = %d" % len(END)]
    emit(o, "logo", logo())
    for z, card in enumerate(CARDS):
        assert len(card) == CARDH, z
        emit(o, "card%d" % z, [b for t in card for b in line(t, CARDW, centre=True)])
    o.append("cardLo: .byte " + ", ".join("<card%d" % z for z in range(len(CARDS))))
    o.append("cardHi: .byte " + ", ".join(">card%d" % z for z in range(len(CARDS))))
    for n, page in enumerate(HELP):
        assert len(page) == HELPH, n
        emit(o, "help%d" % n, line(page[0], HELPW, centre=True) + [b for t in page[1:] for b in line(t, HELPW)])
    o.append("helpLo: .byte " + ", ".join("<help%d" % n for n in range(len(HELP))))
    o.append("helpHi: .byte " + ", ".join(">help%d" % n for n in range(len(HELP))))
    # the zones as a list (the title, the end): "1  LOADING BAY", 24 characters each
    emit(o, "zoneList", [b for z, (name, _) in enumerate(levels.ZONES) for b in line("%d  %s" % (z + 1, name), 24)])
    emit(o, "endText", [b for t in END for b in line(t, ENDW, centre=True)])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write("\n".join(o) + "\n")
    print("texts: the logo, %d zone cards, %d help pages, the end" % (len(CARDS), len(HELP)))


if __name__ == "__main__":
    main()
