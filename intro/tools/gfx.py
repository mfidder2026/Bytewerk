#!/usr/bin/env python3
"""gfx.py - all graphics of the Bytewerk intro, drawn here as pixel art: src/gen/gfx.asm + build/preview_*.png

Charset A (the city, multicolor):  . = $d021 (black)  g = $d022 (dark grey)  w = $d023 (light grey)
                                    c = colour RAM (the sky, a window, the energy in a pipe)
Charset B (terminal, robot room, logo): characters 0-63 are the ROM font (copied at run time),
64-79 quarter blocks (hires), the rest multicolor pieces as above.
Sprites: multicolor  . = transparent  a = $d025  b = the sprite's colour  c = $d026;  hires  # = on.
"""
import math
import os
import random

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "src", "gen")
BUILD = os.path.join(ROOT, "build")
random.seed(1985)

PAL = [(0, 0, 0), (255, 255, 255), (104, 55, 43), (112, 164, 178), (111, 61, 134), (88, 141, 67), (53, 40, 121),
       (184, 199, 111), (111, 79, 37), (67, 57, 0), (154, 103, 89), (68, 68, 68), (108, 108, 108), (154, 210, 132),
       (108, 94, 181), (149, 149, 149)]
MCV = {".": 0, "g": 1, "w": 2, "c": 3}


def mchar(rows):
    assert len(rows) == 8, rows
    out = []
    for r in rows:
        assert len(r) == 4, r
        b = 0
        for i, ch in enumerate(r):
            b |= MCV[ch] << (6 - 2 * i)
        out.append(b)
    return out


def hchar(rows):
    assert len(rows) == 8
    out = []
    for r in rows:
        assert len(r) == 8, r
        out.append(sum(1 << (7 - i) for i, ch in enumerate(r) if ch == "#"))
    return out


class Charset:
    def __init__(self, first=0):
        self.data = [[0] * 8 for _ in range(256)]
        self.names = {}
        self.cls = {}
        self.next = first

    def add(self, name, rows, cls="other", hires=False):
        i = self.next
        self.next += 1
        assert i < 256
        self.data[i] = hchar(rows) if hires else mchar(rows)
        self.names[name] = i
        self.cls[i] = cls
        return i

    def __getitem__(self, name):
        return self.names[name]


def grid(w, h, fill="c"):
    return [[fill] * w for _ in range(h)]


def cells(px, cw, ch):
    """a pixel grid (multicolor: 4 wide per char) -> list of rows of 8-row char patterns"""
    h, w = len(px), len(px[0])
    out = []
    for cy in range(h // 8):
        row = []
        for cx in range(w // cw):
            row.append(["".join(px[cy * 8 + y][cx * cw:(cx + 1) * cw]) for y in range(8)])
        out.append(row)
    return out


# =====================================================================
# charset A: the city
# =====================================================================
A = Charset()
A.add("SKY", ["cccc"] * 8, "sky")
STARS = []
for n, (x, y) in enumerate([(1, 2), (2, 5), (0, 6), (3, 1)]):
    rows = ["cccc"] * 8
    rows[y] = rows[y][:x] + "w" + rows[y][x + 1:]
    STARS.append(A.add("STAR%d" % n, rows, "sky"))
A.add("STARX", ["cccc", "cwcc", "wwwc", "cwcc", "cccc", "cccc", "cccc", "cccc"], "sky")

# the moon: a disc of 8 x 16 multicolor pixels
moon = grid(8, 16)
for y in range(16):
    for x in range(8):
        dx, dy = (x - 3.5) * 2, y - 7.5
        if dx * dx + dy * dy <= 7.2 ** 2:
            moon[y][x] = "w"
for (x, y) in [(2, 4), (5, 9), (3, 11), (4, 5)]:
    moon[y][x] = "g"
for cy, row in enumerate(cells(moon, 4, 8)):
    for cx, pat in enumerate(row):
        A.add("MOON%d%d" % (cy, cx), pat, "sky")

A.add("WALL", ["gggg"] * 8)
A.add("WINA", ["gggg", "gccg", "gccg", "g..g", "gggg", "gccg", "gccg", "g..g"], "win")
A.add("WINB", ["gggg", "gccg", "gccg", "gccg", "gccg", "gccg", "g..g", "gggg"], "win")
A.add("VENT", ["gggg", "....", "gggg", "....", "gggg", "....", "gggg", "gggg"])
A.add("PANL", ["wggg"] * 8)
A.add("PANR", ["ggg."] * 8)
A.add("DOOR", ["gwwg", "g..g", "g..g", "g..g", "g.wg", "g..g", "g..g", "g..g"])
A.add("ROOF", ["cccc"] * 5 + ["wwww", "gggg", "gggg"], "sky")
A.add("ROOFA", ["cwcc", "cwcc", "cwcc", "cwcc", "cwcc", "wwww", "gggg", "gggg"], "sky")
A.add("DOMEL", ["cccc", "cccc", "ccww", "cwgg", "cwgg", "wggg", "wggg", "gggg"], "sky")
A.add("DOMER", ["cccc", "cccc", "wwcc", "ggwc", "ggwc", "gggw", "gggw", "gggg"], "sky")
A.add("CHIMT", ["cccc", "cccc", "cccc", "wwww", "cggc", "cggc", "cggc", "cggc"], "sky")
A.add("CHIM", ["cggc"] * 8, "sky")
A.add("CRANET", ["wccw", "cwwc", "cwwc", "wccw", "wccw", "cwwc", "cwwc", "wccw"], "sky")
A.add("CRANEA", ["wwww", "cwcw", "wcwc", "wwww", "cccc", "cccc", "cccc", "cccc"], "sky")
A.add("CRANEC", ["cwcc"] * 8, "sky")
A.add("CRANEH", ["cwcc", "cwcc", "wwwc", "wcwc", "cwwc", "cccc", "cccc", "cccc"], "sky")
A.add("FARW", [".g.g", "g.g."] * 4)
A.add("FARWIN", [".g.g", "gccg", ".g.g", "g.g.", ".g.g", "gccg", ".g.g", "g.g."], "far")
A.add("FARR", ["cccc"] * 6 + [".g.g", "g.g."], "sky")
A.add("CATWALK", ["wwww", "g.g.", "g.g.", "g.g.", "wwww", "gggg", "....", "...."])
A.add("PIPE", ["....", "wwww", "gggg", "cccc", "cccc", "gggg", "....", "...."], "pipe")
A.add("BLACK", ["...."] * 8)
A.add("TERMTL", ["....", "wwww", "w...", "w.cc", "w.cc", "w.cc", "w.cc", "w..."], "term")
A.add("TERMTR", ["....", "wwww", "...w", "cc.w", "cc.w", "cc.w", "cc.w", "...w"], "term")
A.add("TERMBL", ["wwww", "w.gg", "w.gw", "w.gg", "w.gw", "w.gg", "w.gg", "wwww"])
A.add("TERMBR", ["wwww", "gg.w", "wg.w", "gg.w", "wg.w", "gg.w", "gg.w", "wwww"])


def gear(rot):
    px = grid(12, 24)
    for y in range(24):
        for x in range(12):
            dx, dy = (x + 0.5 - 6) * 2, y + 0.5 - 12
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx) - rot
            tooth = (a % (2 * math.pi / 8)) < (math.pi / 8)
            hole = (a % (math.pi / 2)) < (math.pi / 4)
            if r <= 2.5:
                px[y][x] = "."
            elif r <= 4:
                px[y][x] = "w"
            elif r <= 7 and hole:
                px[y][x] = "c"
            elif r <= 7.6:
                px[y][x] = "g"
            elif r <= 8.6:
                px[y][x] = "w"
            elif r <= 11.2 and tooth:
                px[y][x] = "g"
    return px


GEARF = []
for k in range(4):
    g = cells(gear(k * (2 * math.pi / 8) / 4), 4, 8)
    GEARF.append([mchar(g[y][x]) for y in range(3) for x in range(3)])
GEAR0 = None
for y in range(3):
    for x in range(3):
        i = A.add("GEAR%d%d" % (y, x), ["cccc"] * 8, "sky")
        A.data[i] = GEARF[0][y * 3 + x]
        GEAR0 = GEAR0 if GEAR0 is not None else i

# ---------------------------------------------------------------------
# the city map: 80 x 25, the view of the still scenes is columns 40-79
W, H = 80, 25
city = [[A["SKY"]] * W for _ in range(H)]
for y in range(0, 11):
    for x in range(W):
        if random.random() < 0.10:
            city[y][x] = random.choice(STARS)
city[3][30] = city[1][66] = city[6][7] = A["STARX"]
MOONX, MOONY = 52, 1
for cy in range(2):
    city[MOONY + cy][MOONX] = A["MOON%d0" % cy]
    city[MOONY + cy][MOONX + 1] = A["MOON%d1" % cy]


def sky_at(x, y):
    return A.cls[city[y][x]] == "sky" and city[y][x] not in (A["ROOF"], A["ROOFA"])


# far buildings
x = 0
while x < W:
    w = random.randint(3, 6)
    top = random.randint(8, 12)
    for xx in range(x, min(W, x + w)):
        city[top][xx] = A["FARR"]
        for yy in range(top + 1, 20):
            city[yy][xx] = A["FARWIN"] if random.random() < 0.3 else A["FARW"]
    x += w + random.randint(0, 1)

# the crane (left part, seen in the pan)
for yy in range(4, 20):
    city[yy][12] = A["CRANET"]
for xx in range(7, 18):
    city[4][xx] = A["CRANEA"]
for yy in range(5, 9):
    city[yy][16] = A["CRANEC"]
city[9][16] = A["CRANEH"]

CHIMNEYS = []


def building(x, w, top, style):
    for xx in range(x, x + w):
        city[top][xx] = A["ROOF"]
        for yy in range(top + 1, 20):
            if xx == x:
                city[yy][xx] = A["PANL"]
            elif xx == x + w - 1:
                city[yy][xx] = A["PANR"]
            elif style == "vent" and (yy - top) % 4 == 2:
                city[yy][xx] = A["VENT"]
            elif style == "a" or (style == "b" and (xx - x) % 2 == 1):
                city[yy][xx] = A["WINA"] if style == "a" else A["WINB"]
            else:
                city[yy][xx] = A["WALL"]
    if w >= 3:
        city[19][x + w // 2] = A["DOOR"]
    r = random.random()
    if r < 0.25 and w >= 3:
        c = x + random.randint(1, w - 2)
        city[top][c] = A["ROOFA"]
    elif r < 0.5 and w >= 4 and top >= 3:
        c = x + 1
        city[top - 1][c] = A["DOMEL"]
        city[top - 1][c + 1] = A["DOMER"]
    elif r < 0.85 and top >= 4:
        c = x + random.randint(1, w - 2)
        hgt = random.randint(2, 3)
        city[top - hgt][c] = A["CHIMT"]
        for yy in range(top - hgt + 1, top):
            city[yy][c] = A["CHIM"]
        CHIMNEYS.append((c, top - hgt))


x = 1
while x < W - 2:
    if 10 <= x <= 14:            # leave the crane free
        x = 15
        continue
    w = random.randint(3, 7)
    if x + w > W:
        w = W - x
    if 55 <= x + w and x <= 61:  # the gear factory
        if x < 55:
            w = 55 - x
            if w < 3:
                x = 55
                continue
        else:
            x = 62
            continue
    top = random.randint(6, 13)
    building(x, w, top, random.choice(["a", "a", "b", "b", "vent"]))
    x += w + random.randint(1, 2)

# the gear factory: a hall with a big gear on its roof
building(55, 7, 11, "b")
GEARX, GEARY = 57, 8
for y in range(3):
    for xx in range(3):
        city[GEARY + y][GEARX + xx] = GEAR0 + y * 3 + xx
# the terminal on the walkway
TERMX = 72
for y, names in ((18, ("TERMTL", "TERMTR")), (19, ("TERMBL", "TERMBR"))):
    city[y][TERMX] = A[names[0]]
    city[y][TERMX + 1] = A[names[1]]
for xx in range(W):
    city[20][xx] = A["CATWALK"]
    city[21][xx] = A["PIPE"]
    for yy in range(22, 25):
        city[yy][xx] = A["BLACK"]

VIEW = 40
# the dawn (scene 6), per sky row, in 4 stages: night, blue, purple below, red at the horizon
DAWN = [[0] * 22, [6] * 22, [6] * 5 + [4] * 17, [6] * 5 + [4] * 5 + [2] * 12]
win_cells, sky_cells, term_cells = [], [], []
for y in range(22):
    for xx in range(VIEW, VIEW + 40):
        c = A.cls[city[y][xx]]
        off = y * 40 + xx - VIEW
        if c == "win":
            win_cells.append((off, random.choice([7, 7, 7, 7, 1, 3])))
        elif c == "far":
            win_cells.append((off, random.choice([2, 4, 4, 6])))
        elif c == "sky":
            sky_cells.append((off, y))
        elif c == "term":
            term_cells.append(off)
random.shuffle(win_cells)
smoke = [((c - VIEW), r) for (c, r) in CHIMNEYS if VIEW <= c < VIEW + 40][:3]

# =====================================================================
# charset B: terminal, robot room, logo
# =====================================================================
B = Charset(64)
for q in range(16):
    rows = []
    for y in range(8):
        left = "####" if (q & (1 if y < 4 else 4)) else "...."
        right = "####" if (q & (2 if y < 4 else 8)) else "...."
        rows.append(left + right)
    B.add("Q%d" % q, rows, hires=True)
B.add("BZTL", ["....", ".www", ".wgg", ".wgg", ".wgg", ".wgg", ".wgg", ".wgg"])
B.add("BZT", ["....", "wwww", "gggg", "gggg", "gggg", "gggg", "gggg", "...."])
B.add("BZTR", ["....", "www.", "ggg.", "ggg.", "ggg.", "ggg.", "ggg.", "ggg."])
B.add("BZL", [".wgg", ".wgg", ".wgg", ".wg.", ".wg.", ".wgg", ".wgg", ".wgg"])
B.add("BZR", ["gg..", "gg..", "gg..", ".g..", ".g..", "gg..", "gg..", "gg.."])
B.add("BZBL", [".wgg", ".wgg", ".wgg", ".wgg", ".ggg", ".ggg", "....", "...."])
B.add("BZB", ["....", "gggg", "gggg", "gggg", "gggg", "gggg", "....", "...."])
B.add("BZBR", ["gg..", "gg..", "gg..", "gg..", "gg..", "gg..", "....", "...."])
B.add("SCTL", ["##......", "#.......", "........", "........", "........", "........", "........", "........"], hires=True)
B.add("SCTR", ["......##", ".......#", "........", "........", "........", "........", "........", "........"], hires=True)
B.add("SCBL", ["........", "........", "........", "........", "........", "........", "#.......", "##......"], hires=True)
B.add("SCBR", ["........", "........", "........", "........", "........", "........", ".......#", "......##"], hires=True)
B.add("WALLD", [".g..", "....", "..g.", "...."] * 2)
B.add("WALLP", ["wwww", "gggg", "....", "....", ".g..", "....", "..g.", "...."])
B.add("PIPEV", [".wg.", ".wg.", ".wg.", "gwgg", "gwgg", ".wg.", ".wg.", ".wg."])
B.add("WALLB", ["wwww", "gggg", "gggg", "g.g.", "....", "....", "....", "...."])
B.add("FLOOR", ["wggg", "gggg", "gggg", "gggg", "wggg", "gggg", "gggg", "gggg"])
B.add("FLOOR2", ["wwww", "gggg", "gggg", "gggg", "gggg", "gggg", "gggg", "gggg"])
B.add("CABLE", ["....", "....", "gggg", "cccc", "cccc", "gggg", "....", "...."], "pipe")
B.add("PLUG", ["....", ".ww.", "wggg", "wgcc", "wgcc", "wggg", ".gg.", "...."], "pipe")
B.add("DESK", ["wwww", "gggg", "gggg", "gggg", "....", "....", "....", "...."])
B.add("KEY", ["....", "wwg.", "wgg.", "ggg.", "....", "wwg.", "wgg.", "ggg."])
B.add("NOTE", ["....##..", "....###.", "....#.##", "....#..#", "....#...", "..###...", ".####...", "..##...."], hires=True)
B.add("BLANKB", ["...."] * 8)

# the terminal (scene 4)
SP = 32  # the space of the font
term = [[B["WALLD"]] * 40 for _ in range(25)]
tcol = [[8 + 0] * 40 for _ in range(25)]
L, R, T, BT = 2, 37, 1, 19
for y in range(T, BT + 1):
    for x in range(L, R + 1):
        if y == T:
            term[y][x] = B["BZTL"] if x == L else B["BZTR"] if x == R else B["BZT"]
        elif y == BT:
            term[y][x] = B["BZBL"] if x == L else B["BZBR"] if x == R else B["BZB"]
        elif x == L:
            term[y][x] = B["BZL"]
        elif x == R:
            term[y][x] = B["BZR"]
        else:
            term[y][x] = SP
            tcol[y][x] = 5
term[T + 1][L + 1], term[T + 1][R - 1] = B["SCTL"], B["SCTR"]
term[BT - 1][L + 1], term[BT - 1][R - 1] = B["SCBL"], B["SCBR"]
for (x, y) in ((L + 1, T + 1), (R - 1, T + 1), (L + 1, BT - 1), (R - 1, BT - 1)):
    tcol[y][x] = 11
for x in range(40):
    term[20][x] = B["DESK"]
    term[21][x] = B["BLANKB"]
for y in (22, 23):
    for x in range(6, 34):
        term[y][x] = B["KEY"]
    for x in list(range(0, 6)) + list(range(34, 40)):
        term[y][x] = B["BLANKB"]
term[24] = [B["BLANKB"]] * 40

# the robot room (scene 5)
room = [[B["WALLD"]] * 40 for _ in range(25)]
rcol = [[8 + 0] * 40 for _ in range(25)]
for y in range(15):
    if y % 5 == 0:
        room[y] = [B["WALLP"]] * 40
    for x in (4, 35):
        room[y][x] = B["PIPEV"]
room[15] = [B["WALLB"]] * 40
for y in range(16, 25):
    room[y] = [B["FLOOR2"] if y == 16 else B["FLOOR"]] * 40
CABLEY = 21
room[CABLEY][23] = B["PLUG"]
for x in range(24, 40):
    room[CABLEY][x] = B["CABLE"]

# the logo (scene 7): rows 0-8 over the city
LETTERS = {
    "B": ["######..", "##...##.", "##...##.", "##..##..", "######..", "##...##.", "##....##", "##....##", "##...##.", "######.."],
    "Y": ["##....##", "##....##", ".##..##.", ".##..##.", "..####..", "...##...", "...##...", "...##...", "...##...", "...##..."],
    "T": ["########", "########"] + ["...##..."] * 8,
    "E": ["########", "##......", "##......", "##......", "######..", "##......", "##......", "##......", "##......", "########"],
    "W": ["##....##", "##....##", "##....##", "##....##", "##.##.##", "##.##.##", "########", "###..###", "##....##", "#......#"],
    "R": ["######..", "##...##.", "##....##", "##...##.", "######..", "##.##...", "##..##..", "##...##.", "##....##", "##....##"],
    "K": ["##....##", "##...##.", "##..##..", "##.##...", "####....", "####....", "##.##...", "##..##..", "##...##.", "##....##"],
}
logo = [[SP] * 40 for _ in range(9)]
lcol = [[1] * 40 for _ in range(9)]
GRAD = [1, 1, 7, 7, 7]
logo_cells = []
for n, ch in enumerate("BYTEWERK"):
    pat = LETTERS[ch]
    for cy in range(5):
        for cx in range(4):
            q = 0
            for (bx, by, bit) in ((0, 0, 1), (1, 0, 2), (0, 1, 4), (1, 1, 8)):
                if pat[cy * 2 + by][cx * 2 + bx] == "#":
                    q |= bit
            x, y = n * 5 + cx, 2 + cy
            lcol[y][x] = GRAD[cy]
            if q:
                logo[y][x] = B["Q%d" % q]
                logo_cells.append((y * 40 + x, x))
SUB = "A GAME ABOUT CODE THAT SINGS"
for i, ch in enumerate(SUB):
    x = (40 - len(SUB)) // 2 + i
    logo[8][x] = SP if ch == " " else (ord(ch) - 64 if "A" <= ch <= "Z" else ord(ch))
    lcol[8][x] = 3
# the order in which the logo is built: left to right, a little shuffled
logo_cells.sort(key=lambda c: c[1] + random.random() * 6)


# =====================================================================
# sprites
# =====================================================================
SPR = []          # (name, 64 bytes)
SPRMC = {"." : 0, "a": 1, "b": 2, "c": 3}


def sprite_mc(name, rows):
    rows = [r.ljust(12, ".")[:12] for r in rows] + ["." * 12] * (21 - len(rows))
    data = []
    for r in rows[:21]:
        v = 0
        for ch in r:
            v = (v << 2) | SPRMC[ch]
        data += [(v >> 16) & 255, (v >> 8) & 255, v & 255]
    SPR.append((name, data + [0]))


def sprite_hi(name, rows):
    rows = [r.ljust(24, ".")[:24] for r in rows] + ["." * 24] * (21 - len(rows))
    data = []
    for r in rows[:21]:
        v = 0
        for ch in r:
            v = (v << 1) | (ch == "#")
        data += [(v >> 16) & 255, (v >> 8) & 255, v & 255]
    SPR.append((name, data + [0]))


def circle_rows(r_in, r_out, cx=11.5, cy=10, dither=False):
    rows = []
    for y in range(21):
        s = ""
        for x in range(24):
            d = math.hypot(x - cx, (y - cy))
            on = r_in <= d <= r_out and (not dither or (x + y) % 2 == 0)
            s += "#" if on else "."
        rows.append(s)
    return rows


def merge(*layers):
    layers = [[r.ljust(24, ".")[:24] for r in l] + ["." * 24] * (21 - len(l)) for l in layers]
    return ["".join("#" if any(l[y][x] == "#" for l in layers) else "." for x in range(24)) for y in range(21)]


sprite_hi("EMPTY", [])
sprite_hi("LED0", circle_rows(0, 1.6))
sprite_hi("LED1", merge(circle_rows(0, 1.6), circle_rows(3.5, 5.5, dither=True)))

head = ["....bbbb....", "...bbbbbb...", "...bbbbbbb..", "...bbaaccc..", "...baaaaa...", "....aaaa....",
        "...bbbbbb...", "..bbbbbbbb..", "..bbbbbbbbb.", "..bbbbbbbab.", "..bbbbbbb...", "..bbbbbbb...",
        "..bbcccbb...", "...bbbbbb..."]
legs = {
    "stand": ["...cc.cc....", "...cc.cc....", "...cc.cc....", "...cc.cc....", "...cc.cc....", "..ccc.ccc...", "............"],
    "midA": ["...cc.cc....", "...cc..cc...", "..cc...cc...", "..cc....cc..", ".cc.....cc..", ".ccc....ccc.", "............"],
    "wide": ["...cc..cc...", "..cc....cc..", "..cc....cc..", ".cc......cc.", ".cc......cc.", "ccc......ccc", "............"],
    "midB": ["...cc.cc....", "...ccc.c....", "...cc..c....", "..cc...cc...", "..cc...cc...", ".ccc..ccc...", "............"],
}
for n, k in enumerate(["stand", "midA", "wide", "midB"]):
    sprite_mc("TECH%d" % n, head + legs[k])
lantern_body = ["........................"] * 7 + ["...........##..........", "..........####.........",
                                                  "..........#..#.........", "..........####.........",
                                                  "...........##.........."] + ["........................"] * 9
sprite_hi("LANT0", merge(lantern_body, circle_rows(4.5, 6.0, cx=11.5, cy=9, dither=True)))
sprite_hi("LANT1", merge(lantern_body, circle_rows(5.5, 7.0, cx=11.5, cy=9, dither=True)))

ROBOT = [
    "...........cc...........",
    "...........cc...........",
    "...........aa...........",
    "......cccccccccccc......",
    ".....cbbbbbbbbbbbbc.....",
    "....cbbbbbbbbbbbbbbc....",
    "....cbaaaaaaaaaaaabc....",
    "....cbaccccccccccabc....",
    "....cbaccccccccccabc....",
    "....cbaaaaaaaaaaaabc....",
    "....cbbbbbbbbbbbbbbc....",
    "....cbbbbaaaaaabbbbc....",
    "....cbbbbacacacbbbbc....",
    ".....cbbbbbbbbbbbbc.....",
    "......cccccccccccc......",
    "..........aaaa..........",
    "..........aaaa..........",
    "....cccccccccccccccc....",
    "..c.cbbbbbbbbbbbbbbc.c..",
    ".cbccbbbbbbbbbbbbbbccbc.",
    ".cbccbbaaaaaaaaaabbccbc.",
    ".cbccbbaccaccaccabbccbc.",
    ".cbccbbaaaaaaaaaabbccbc.",
    ".cbccbbbbbbbbbbbbbbccbc.",
    ".cbccbbbbbbbbbbbbbbccbc.",
    ".cbccbbbbaaaaaabbbbccbc.",
    ".cacc.bbbbbbbbbbbbb.cac.",
    ".cacc.bbbbbbbbbbbbb.cac.",
    ".cbbc.bbbbbbbbbbbbb.cbbc",
    "..cc..bbbbbbbbbbbbb..cc.",
    "......cbbbbbbbbbbbc.....",
    "......caaaaaaaaaaac.....",
    "......cccccccccccc......",
    "....cccccccccccccccc....",
    "...caaaaaaaaaaaaaaaac...",
    "..cacacacacacacacacacc..",
    "..caaaaaaaaaaaaaaaaaac..",
    "...cccccccccccccccccc...",
    "........................",
    "........................",
    "........................",
    "........................",
]
ROBOT = [r.ljust(24, ".")[:24] for r in ROBOT]
assert len(ROBOT) == 42
for name, (x0, y0) in (("ROBTL", (0, 0)), ("ROBTR", (12, 0)), ("ROBBL", (0, 21)), ("ROBBR", (12, 21))):
    sprite_mc(name, [ROBOT[y][x0:x0 + 12] for y in range(y0, y0 + 21)])
eye = ["." * 24] * 21
eye = [list(r) for r in eye]
for y in (7, 8):
    for x in list(range(2, 7)) + list(range(13, 18)):
        eye[y][x] = "#"
sprite_hi("EYE", ["".join(r) for r in eye])
ant = [list("." * 24) for _ in range(21)]
for y in (0, 1):
    for x in (20, 21, 22, 23):
        ant[y][x] = "#"
sprite_hi("ANT", ["".join(r) for r in ant])
sprite_hi("SMOKE0", merge(circle_rows(0, 2.5, cx=8, cy=16), circle_rows(0, 1.8, cx=11, cy=12)))
sprite_hi("SMOKE1", merge(circle_rows(0, 3.5, cx=9, cy=10, dither=True), circle_rows(0, 2.5, cx=13, cy=5, dither=True)))
mini_top = ["....cccc....", "...cbbbbc...", "...cbaabc...", "...cbbbbc...", "....cccc....", "...cbbbbc...",
            "..cbbbbbbc..", "..cbbaabbc..", "..cbbbbbbc..", "...cbbbbc..."]
sprite_mc("MINI0", mini_top + ["...cc..cc...", "...cc..cc...", "..ccc..ccc.."])
sprite_mc("MINI1", mini_top + ["...cc.cc....", "....cc.cc...", "...ccc.ccc.."])

SPRBASE = 0x5a00   # after the 8 band sprites at $5800
spr_ptr = {name: (SPRBASE - 0x4000) // 64 + i for i, (name, _) in enumerate(SPR)}


# =====================================================================
# output
# =====================================================================
def bytes_lines(data, per=16):
    return "\n".join("        .byte " + ", ".join("$%02x" % b for b in data[i:i + per]) for i in range(0, len(data), per))


def main():
    os.makedirs(GEN, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    o = ["// generated by tools/gfx.py - do not edit", ""]
    for name, i in sorted(A.names.items(), key=lambda t: t[1]):
        o.append(".const CA_%s = %d" % (name, i))
    for name, i in sorted(B.names.items(), key=lambda t: t[1]):
        o.append(".const CB_%s = %d" % (name, i))
    for name, p in spr_ptr.items():
        o.append(".const SP_%s = $%02x" % (name, p))
    o += [".const STAR0 = %d" % STARS[0], ".const GEAR0 = %d" % GEAR0,
          ".const NWIN = %d" % len(win_cells), ".const NSKY = %d" % len(sky_cells),
          ".const NTERM = %d" % len(term_cells), ".const NLOGO = %d" % len(logo_cells),
          ".const NSMOKE = %d" % len(smoke), ".const CABLEY = %d" % CABLEY, ""]
    o.append("// charset A (2 KB, goes to $4000)\n.macro CharsetA() {")
    o.append(bytes_lines([b for ch in A.data for b in ch]))
    o.append("}")
    o.append("// charset B, characters 64-255 (the font 0-63 comes from the ROM)\n.macro CharsetB() {")
    o.append(bytes_lines([b for ch in B.data[64:] for b in ch]))
    o.append("}")
    o.append("// the sprites, from $%04x\n.macro Sprites() {" % SPRBASE)
    o.append(bytes_lines([b for _, d in SPR for b in d]))
    o.append("}")
    o.append("gearFrames:\n" + bytes_lines([b for f in GEARF for ch in f for b in ch]))
    o.append("cityMap:     // 80 x 25\n" + bytes_lines([c for row in city for c in row], 40))
    o.append("termMap:\n" + bytes_lines([c for row in term for c in row], 40))
    o.append("termCol:\n" + bytes_lines([c for row in tcol for c in row], 40))
    o.append("roomMap:\n" + bytes_lines([c for row in room for c in row], 40))
    o.append("roomCol:\n" + bytes_lines([c for row in rcol for c in row], 40))
    o.append("logoMap:\n" + bytes_lines([c for row in logo for c in row], 40))
    o.append("logoCol:\n" + bytes_lines([c for row in lcol for c in row], 40))
    o.append("winLo:  .byte " + ", ".join("<%d" % (0xd800 + off) for off, _ in win_cells))
    o.append("winHi:  .byte " + ", ".join(">%d" % (0xd800 + off) for off, _ in win_cells))
    o.append("winCol: .byte " + ", ".join(str(8 + c) for _, c in win_cells))
    o.append("skyLo:  .byte " + ", ".join("<%d" % (0xd800 + off) for off, _ in sky_cells))
    o.append("skyHi:  .byte " + ", ".join(">%d" % (0xd800 + off) for off, _ in sky_cells))
    o.append("skyRow: .byte " + ", ".join(str(r) for _, r in sky_cells))
    o.append("termOff: .word " + ", ".join(str(0xd800 + t) for t in term_cells))
    o.append("logoLo: .byte " + ", ".join("<%d" % off for off, _ in logo_cells))
    o.append("logoHi: .byte " + ", ".join(">%d" % off for off, _ in logo_cells))
    o.append("dawnTab: .byte " + ", ".join(str(8 + c) for st in DAWN for c in st))
    o.append("smokeX: .byte " + ", ".join(str(24 + c * 8 - 4) for c, _ in smoke))
    o.append("smokeY: .byte " + ", ".join(str(51 + r * 8 - 21) for _, r in smoke))
    open(os.path.join(GEN, "gfx.asm"), "w").write("\n".join(o) + "\n")
    previews()
    print("gfx: charset A %d, B %d chars; %d sprites; %d windows, %d sky cells, %d logo cells, chimneys in view %s"
          % (A.next, B.next - 64, len(SPR), len(win_cells), len(sky_cells), len(logo_cells), smoke))


# ---------------------------------------------------------------------
def render(cs, cmap, cols, d022=11, d023=15, w=None, bg=0):
    h = len(cmap)
    w = w or len(cmap[0])
    im = Image.new("RGB", (w * 8, h * 8))
    px = im.load()
    for cy in range(h):
        for cx in range(w):
            code = cmap[cy][cx]
            col = cols[cy][cx] if isinstance(cols, list) else cols
            data = cs[code]
            for y in range(8):
                b = data[y]
                if col >= 8:
                    for x in range(4):
                        v = (b >> (6 - 2 * x)) & 3
                        c = (bg, d022, d023, col & 7)[v]
                        px[cx * 8 + x * 2, cy * 8 + y] = PAL[c]
                        px[cx * 8 + x * 2 + 1, cy * 8 + y] = PAL[c]
                else:
                    for x in range(8):
                        px[cx * 8 + x, cy * 8 + y] = PAL[col if (b >> (7 - x)) & 1 else bg]
    return im


def rom_font():
    """a rough stand-in for the ROM font in the previews (blocks)"""
    return [[0x7e, 0x42, 0x42, 0x42, 0x42, 0x42, 0x7e, 0] if 1 <= i <= 63 and i != 32 else [0] * 8 for i in range(64)]


def previews():
    night = [[8] * W for _ in range(H)]
    render(A.data, city, night, d023=12).resize((W * 16, H * 16), Image.NEAREST).save(os.path.join(BUILD, "preview_city_night.png"))
    dawn = [row[:] for row in night]
    for y in range(22):
        for x in range(W):
            if A.cls[city[y][x]] == "sky":
                dawn[y][x] = 8 + DAWN[3][y]
            elif A.cls[city[y][x]] in ("win",):
                dawn[y][x] = 8 + 7
            elif A.cls[city[y][x]] == "far":
                dawn[y][x] = 8 + 4
            elif A.cls[city[y][x]] == "pipe":
                dawn[y][x] = 8 + 3
    view = [row[VIEW:VIEW + 40] for row in city]
    vcol = [row[VIEW:VIEW + 40] for row in dawn]
    for i, row in enumerate(logo):
        view[i] = row
        vcol[i] = lcol[i]
    csb = rom_font() + B.data[64:]
    a = render(A.data, view, vcol)
    b = render(csb, view[:9], vcol[:9], bg=6)
    a.paste(b.crop((0, 0, 320, 72)), (0, 0))
    a.resize((640, 400), Image.NEAREST).save(os.path.join(BUILD, "preview_title.png"))
    render(csb, term, tcol, 11, 12).resize((640, 400), Image.NEAREST).save(os.path.join(BUILD, "preview_term.png"))
    render(csb, room, rcol, 11, 12).resize((640, 400), Image.NEAREST).save(os.path.join(BUILD, "preview_room.png"))
    sheet = Image.new("RGB", (len(SPR) * 26, 23), (40, 40, 60))
    for n, (name, d) in enumerate(SPR):
        mc = name.startswith(("TECH", "ROB", "MINI"))
        for y in range(21):
            v = (d[y * 3] << 16) | (d[y * 3 + 1] << 8) | d[y * 3 + 2]
            for x in range(24):
                if mc:
                    p = (v >> (22 - (x // 2) * 2)) & 3
                    c = (None, 11, 15 if name.startswith("ROB") else 8, 0)[p]
                else:
                    c = 1 if (v >> (23 - x)) & 1 else None
                if c is not None:
                    sheet.putpixel((n * 26 + 1 + x, 1 + y), PAL[c])
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(os.path.join(BUILD, "preview_sprites.png"))


if __name__ == "__main__":
    main()
