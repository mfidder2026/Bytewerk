#!/usr/bin/env python3
"""gfx.py - all graphics of the Bytewerk intro, drawn here as pixel art: src/gen/gfx.asm + build/preview_*.png

Every scene is drawn as one picture of multicolor pixels (a Canvas, 4 x 8 pixels per character), then cut into
characters; equal characters are shared. Colours of a multicolor character:
    . = $d021 (black)   g = $d022 (dark grey)   w = $d023 (light grey)   c = colour RAM (per character)
Each character cell also has a role: what its colour RAM means (sky, a window, the energy in a pipe ...).

Charset A ($4000): the city. Charset B ($4800): characters 0-63 are the ROM font (copied at run time); the
characters from 64 are loaded per scene: the terminal, the robot hall or the logo (gen: charsTerm, charsRoom,
charsLogo, 1536 bytes each).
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
BLANK = tuple(["cccc"] * 8)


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
    """characters from `first` on; add() always makes a new one, get() shares equal multicolor patterns"""

    def __init__(self, first=0, limit=256):
        self.data = [[0] * 8 for _ in range(256)]
        self.names = {}
        self.pats = {}
        self.first = first
        self.next = first
        self.limit = limit

    def add(self, name, rows, hires=False, share=True):
        i = self.next
        self.next += 1
        assert i < self.limit, "charset full"
        self.data[i] = hchar(rows) if hires else mchar(rows)
        if name:
            self.names[name] = i
        if not hires and share:
            self.pats.setdefault(tuple(rows), i)
        return i

    def get(self, rows):
        rows = tuple(rows)
        if rows not in self.pats:
            self.add(None, list(rows))
        return self.pats[rows]

    def __getitem__(self, name):
        return self.names[name]


class Canvas:
    """multicolor pixels, cw x ch characters; role per character; forced character codes"""

    def __init__(self, cw, ch, fill="c", role="sky"):
        self.cw, self.ch = cw, ch
        self.w, self.h = cw * 4, ch * 8
        self.px = [[fill] * self.w for _ in range(self.h)]
        self.role = [[role] * cw for _ in range(ch)]
        self.code = [[None] * cw for _ in range(ch)]

    def set(self, x, y, c):
        if c and c != " " and 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = c

    def get(self, x, y):
        return self.px[y][x] if 0 <= x < self.w and 0 <= y < self.h else None

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.set(x, y, c)

    def stamp(self, x0, y0, rows):
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                self.set(x0 + x, y0 + y, c)

    def fill_fn(self, x0, y0, x1, y1, fn):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.set(x, y, fn(x - x0, y - y0))

    def cell(self, cx, cy):
        return tuple("".join(self.px[cy * 8 + y][cx * 4:cx * 4 + 4]) for y in range(8))

    def has(self, cx, cy, c):
        return any(c in r for r in self.cell(cx, cy))

    def to_map(self, cs):
        return [[self.code[cy][cx] if self.code[cy][cx] is not None else cs.get(self.cell(cx, cy))
                 for cx in range(self.cw)] for cy in range(self.ch)]


def disc(cv, cx, cy, r, c, aspect=2.0):
    """a filled disc; cx, cy in multicolor pixels (one is two screen pixels wide)"""
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r / aspect) - 1, int(cx + r / aspect) + 2):
            if ((x + 0.5 - cx) * aspect) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                cv.set(x, y, c)


# =====================================================================
# charset A: the city
# =====================================================================
A = Charset()
A.add("SKY", list(BLANK))
STARS = []
for n, (x, y, c) in enumerate([(1, 2, "w"), (2, 5, "g"), (0, 6, "w"), (3, 1, "g")]):
    rows = list(BLANK)
    rows[y] = rows[y][:x] + c + rows[y][x + 1:]
    STARS.append(A.add("STAR%d" % n, rows, share=False))
A.add("STARX", ["cccc", "cwcc", "wwwc", "cwcc", "cccc", "cccc", "cccc", "cccc"], share=False)


def gear(rot):
    px = [["c"] * 12 for _ in range(24)]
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
                px[y][x] = "w" if dx + dy < 4 else "g"
            elif r <= 11.2 and tooth:
                px[y][x] = "g"
    return px


GEARF = []
for k in range(4):
    g = gear(k * (2 * math.pi / 8) / 4)
    GEARF.append([mchar(["".join(g[cy * 8 + y][cx * 4:cx * 4 + 4]) for y in range(8)])
                  for cy in range(3) for cx in range(3)])
GEAR0 = A.next
for i in range(9):
    A.data[A.add("GEAR%d" % i, list(BLANK), share=False)] = GEARF[0][i]

# ---------------------------------------------------------------------
# the city: 80 x 25 characters, the view of the still scenes is columns 40-79
W, H = 80, 25
VIEW = 40
GROUND = 20                     # the catwalk row; buildings stand on row 19
city = Canvas(W, H)
CHIMNEYS = []
BUILDINGS = []


def chimney(c, top, hgt):
    city.fill_fn(c * 4, (top - hgt) * 8, c * 4 + 4, top * 8,
                 lambda u, v: "w" if v == 0 else ("g" if v == 1 else ("wgg."[u] if v % 6 != 3 else "gwg."[u])))
    for r in range(top - hgt, top):
        city.role[r][c] = "wall"
    CHIMNEYS.append((c, top - hgt))


def far_layer():
    """the far city: dithered dark blocks, a few dim windows, antennas"""
    x = 0
    while x < W:
        w = random.randint(2, 5)
        top = random.randint(9, 13)
        for xx in range(x, min(W, x + w)):
            for yy in range(top, GROUND):
                win = yy > top and random.random() < 0.28

                def f(u, v, win=win, edge=(xx == x), roof=(yy == top)):
                    if roof and v == 0:
                        return "g"
                    if win and 2 <= v <= 4 and u in (1, 2):
                        return "c"
                    if edge and u == 0:
                        return "g"
                    return "g" if (u + v) % 2 == 0 else "."
                city.fill_fn(xx * 4, yy * 8, xx * 4 + 4, yy * 8 + 8, f)
                city.role[yy][xx] = "far" if win else "wall"
        if w >= 3 and random.random() < 0.4:
            ax = x * 4 + random.randint(2, w * 4 - 3)
            for yy in range(top * 8 - random.randint(4, 9), top * 8):
                city.set(ax, yy, "g")
        x += w + random.randint(0, 1)


def facade(style, a):
    """f(u, v) for pixel u (0..3), line v (0..7) of a character in column a of a building; has windows?"""
    var = random.choice([0, 0, 0, 1, 2, 3])

    def glass(u, v):
        """a window pane: plain, half blinds, a figure, a plant"""
        if var == 1 and v <= 2:
            return "g"
        if var == 2 and u == 1 and v >= 3:
            return "."
        if var == 3 and v == 5:
            return "g"
        return "c"
    if style == "office":            # windows with a sill, a dark floor slab
        def f(u, v):
            if v == 0:
                return "."
            if u in (1, 2) and 1 <= v <= 5:
                return glass(u, v - 1)
            if u in (1, 2) and v == 6:
                return "w"
            return "g"
        return f, True
    if style == "glass":             # a tower of glass: tall panes, mullions
        def f(u, v):
            if u == 0:
                return "w" if v % 2 == 0 else "g"
            if v == 7:
                return "g"
            return "c"
        return f, True
    if style == "brick":             # brick, a window in every second column
        win = a % 2 == 1

        def f(u, v):
            if win:
                if v == 1 and u in (0, 1, 2, 3):
                    return "w"
                if 2 <= v <= 5 and u in (1, 2):
                    return glass(u, v - 1)
                if v == 6:
                    return "w" if u in (1, 2) else "g"
            if v in (3, 7) and (u + (v // 4) * 2) % 4 == 1:
                return "."
            return "g"
        return f, win
    if style == "panel":             # concrete panels, small windows
        def f(u, v):
            if u == 3 or v == 7:
                return "."
            if u in (1, 2) and 2 <= v <= 4:
                return "c"
            if u in (1, 2) and v == 5:
                return "w"
            return "g"
        return f, True
    if style == "ribs":              # an industrial hall: vertical ribs, a vent band
        def f(u, v):
            if v in (3, 4) and a % 3 == 1:
                return "." if u % 2 else "w"
            return "wgg."[u]
        return f, False
    raise ValueError(style)


def building(x, w, top, style, things=True, side=True):
    """a front building: columns x..x+w-1, the roof on row top; a dark side face on the right"""
    BUILDINGS.append((x, w, top))
    for col in range(w):
        for row in range(top, GROUND):
            f, wins = facade(style, col)
            def g(u, v, row=row, col=col, f=f):
                if row == top:                 # the cornice
                    if v == 0:
                        return "w"
                    if v == 1:
                        return "g"
                    if v == 2:
                        return "."
                    if v == 3:
                        return "g"
                if col == 0 and u == 0:
                    return "w"
                if row == GROUND - 1 and v >= 6:   # the plinth
                    return "g" if v == 6 else "."
                return f(u, v)
            city.fill_fn((x + col) * 4, row * 8, (x + col) * 4 + 4, row * 8 + 8, g)
            city.role[row][x + col] = "win" if (wins and city.has(x + col, row, "c")) else "wall"
    if side and x + w < W:            # the side face in the shadow, narrow slit windows
        sx = x + w
        for row in range(top, GROUND):
            def s(u, v, row=row):
                if row == top and v == 0:
                    return "g"
                if u == 1 and 2 <= v <= 5 and row % 2 == 0 and row != top:
                    return "c"
                return "g" if (u + v) % 2 == 0 and u < 2 else "."
            city.fill_fn(sx * 4, row * 8, sx * 4 + 4, row * 8 + 8, s)
            city.role[row][sx] = "win" if city.has(sx, row, "c") else "wall"
    if w >= 3:                         # a door
        dx = (x + w // 2) * 4
        city.stamp(dx, (GROUND - 1) * 8, ["wwww", "g..g", "g..g", "g.wg", "g..g", "g..g", "g..g", "gggg"])
        city.role[GROUND - 1][x + w // 2] = "wall"
    if things:
        roof_things(x, w, top)


def roof_things(x, w, top):
    y0 = top * 8
    r = random.random()
    if r < 0.28 and w >= 3:             # a water tank on legs
        tx = x * 4 + random.randint(1, w * 4 - 9)
        tank = [" gwwwwg ", "gwwwgggg", "gwwggg.g", "gwwggg.g", "gwgggg.g", " gggg.. ", " g    g ", " g .. g ",
                "g      g", "g      g"]
        city.stamp(tx, y0 - len(tank), tank)
    elif r < 0.45 and w >= 3:          # a dome
        cx = x * 4 + w * 2
        for yy in range(6):
            half = int(math.sqrt(max(0, 36 - (6 - yy) ** 2)) / 1.6) + 1
            for xx in range(cx - half, cx + half):
                city.set(xx, y0 - 6 + yy, "w" if xx < cx - half + 2 or yy == 0 else "g")
        city.set(cx, y0 - 8, "w")
        city.set(cx, y0 - 7, "g")
    elif r < 0.85 and top >= 4:        # a chimney
        c = x + random.randint(1, w - 2) if w >= 3 else x
        chimney(c, top, random.randint(2, 3))
    if w >= 4 and random.random() < 0.55:   # an antenna mast
        ax = x * 4 + random.choice([1, w * 4 - 2])
        h = random.randint(8, 16)
        for yy in range(y0 - h, y0):
            city.set(ax, yy, "g")
        city.set(ax, y0 - h - 1, "w")
        for yy in range(y0 - h + 3, y0, 5):
            city.set(ax - 1, yy, "g")
            city.set(ax + 1, yy, "g")


# the moon: 3 x 3 characters, lit from the left, a few craters
MOONX, MOONY = 51, 1
mx, my = MOONX * 4 + 6, MOONY * 8 + 12
disc(city, mx, my, 10.5, "w")
for y in range(city.h):
    for x in range(city.w):
        if city.px[y][x] == "w":
            dx, dy = (x + 0.5 - mx) * 2, y + 0.5 - my
            if math.hypot(dx + 7, dy + 2) > 14.5:
                city.px[y][x] = "g"           # the shadow side
for (x, y) in [(-1, -4), (-2, -3), (1, 2), (2, 2), (1, 3), (-3, 5), (0, -7)]:
    city.set(mx + x, my + y, "g")

far_layer()

# the crane (left part, seen in the pan): a lattice mast and jib, a hook on a cable
CX = 12 * 4
for y in range(4 * 8, GROUND * 8):
    k = (y - 32) % 8
    city.set(CX, y, "w")
    city.set(CX + 3, y, "g")
    if k == 0:
        city.rect(CX, y, CX + 4, y + 1, "g")
    else:
        city.set(CX + (k if k < 4 else 7 - k) * 3 // 4, y, "g")
    for r in range(4, GROUND):
        city.role[r][12] = "sky" if city.role[r][12] == "sky" else city.role[r][12]
for x in range(7 * 4, 18 * 4):
    city.set(x, 32, "w")
    city.set(x, 36, "g")
    k = x % 8
    city.set(x, 33 + (k if k < 4 else 7 - k) * 3 // 4, "g")
city.stamp(CX - 1, 24, [" w ", "www", "g g", "g g", "g g", "g g", "g g", "g g"])
for x in range(CX + 1, 17 * 4 + 2):
    city.set(x, 25 + (x - CX) * 7 // (17 * 4 + 2 - CX), "g")
for y in range(37, 70):
    city.set(16 * 4 + 1, y, "g")
city.stamp(16 * 4, 70, ["ggg", "w.w", "ww ", " w ", "ww "])
city.rect(6 * 4, 33, 8 * 4, 40, "g")
city.rect(6 * 4, 33, 8 * 4, 34, "w")

# the front buildings
x = 1
while x < W - 2:
    if 10 <= x <= 14:            # leave the crane free
        x = 15
        continue
    w = random.randint(3, 7)
    if x + w > W:
        w = W - x
    if 53 <= x + w and x <= 62:  # the gear factory
        if x < 53:
            w = 53 - x
            if w < 3:
                x = 53
                continue
        else:
            x = 63
            continue
    if 69 <= x + w and x <= 76:  # the terminal stands in front of a low wall
        if x < 69:
            w = 69 - x
            if w < 3:
                x = 69
                continue
        else:
            x = 77
            continue
    top = random.randint(6, 13)
    building(x, w, top, random.choice(["office", "glass", "brick", "brick", "panel"]))
    x += w + 1 + random.randint(0, 1)

# at least 3 chimneys in the view (the smoke)
for (bx, bw, btop) in sorted(BUILDINGS, key=lambda b: b[2]):
    if sum(VIEW <= c < VIEW + 40 for c, _ in CHIMNEYS) >= 1 + 2 - 2 + 1:
        break
    if VIEW <= bx and bx + bw <= VIEW + 40 and btop >= 5 and not any(bx <= c < bx + bw for c, _ in CHIMNEYS):
        chimney(bx + bw - 2, btop, 2)

# the gear factory: a hall with ribs, a big gear on its roof, two chimneys
building(54, 8, 11, "ribs", things=False)
GEARX, GEARY = 57, 8
for y in range(3):
    for xx in range(3):
        city.code[GEARY + y][GEARX + xx] = GEAR0 + y * 3 + xx
        city.role[GEARY + y][GEARX + xx] = "sky"
chimney(55, 11, 4)
chimney(61, 11, 2)

# the terminal on the walkway, a low brick wall behind it
for xx in range(69, 77):
    for yy in (17, 18, 19):
        def lw(u, v, yy=yy, xx=xx):
            if yy == 17 and v < 3:
                return "c"
            if yy == 17 and v == 3:
                return "w"
            if yy == 17 and v == 4:
                return "g"
            if v in (3, 7) and (u + (v // 4) * 2 + xx) % 4 == 0:
                return "."
            return "g" if (u + v) % 3 else "."
        city.fill_fn(xx * 4, yy * 8, xx * 4 + 4, yy * 8 + 8, lw)
        city.role[yy][xx] = "wall"
TERMX = 72
city.stamp(TERMX * 4, 18 * 8, ["........", ".wwwwww.", ".w....g.", ".w.cc.g.", ".w.cc.g.", ".w....g.", ".gggggg.",
                               ".wwwwww.", "gw.w.wg.", "gwwwwwg.", ".ggwgg..", "..gwg...", "..gwg...", "..gwg...",
                               ".gggggg.", ".wwwwww."])
city.role[18][TERMX] = city.role[18][TERMX + 1] = "term"
city.role[19][TERMX] = city.role[19][TERMX + 1] = "wall"

# the catwalk (row 20), the pipe (row 21), girders below
for xx in range(W):
    post = xx % 2 == 0
    city.stamp(xx * 4, GROUND * 8, ["wwww", "w..." if post else "....", "g..." if post else "....",
                                    "gggg", "wwww", "gggg", ".g.g", "...."])
    city.role[GROUND][xx] = "wall"
    flange = xx % 6 == 0
    city.stamp(xx * 4, 21 * 8, ["....", "wwww" if not flange else "wwgw", "gggg" if not flange else "gwgg",
                                "cccc" if not flange else "cwgc", "cccc" if not flange else "cwgc",
                                "gggg" if not flange else "gwgg", "...." if not flange else ".gg.", "...."])
    city.role[21][xx] = "pipe"
    for yy in range(22, 25):
        k = xx % 10
        v0 = (yy - 22) * 8
        if k == 0:
            pat = ["wgg."] * 8
        elif k in (1, 2):
            pat = []
            for v in range(8):
                p = ""
                for u in range(4):
                    px_ = (k - 1) * 4 + u
                    yv = (v0 + v) % 24
                    p += "g" if px_ == yv // 3 or px_ == 7 - yv // 3 else "."
                pat.append(p)
        elif k == 9:
            pat = [".gg."] * 8
        else:
            pat = ["...."] * 8
        city.stamp(xx * 4, yy * 8, pat)
        city.role[yy][xx] = "wall"

# the stars: in plain sky cells of the top rows
for y in range(0, 11):
    for xx in range(W):
        if city.role[y][xx] == "sky" and city.cell(xx, y) == BLANK and city.code[y][xx] is None:
            if random.random() < 0.11:
                city.code[y][xx] = random.choice(STARS)
for (xx, yy) in ((30, 3), (66, 1), (7, 6)):
    if city.cell(xx, yy) == BLANK and city.code[yy][xx] is None:
        city.code[yy][xx] = A["STARX"]

cityMap = city.to_map(A)
# the dawn (scene 5), per sky row, in 4 stages: night, blue, purple below, red at the horizon
DAWN = [[0] * 22, [6] * 22, [6] * 5 + [4] * 17, [6] * 5 + [4] * 5 + [2] * 12]
win_cells, sky_cells, term_cells = [], [], []
for y in range(22):
    for xx in range(VIEW, VIEW + 40):
        role = city.role[y][xx]
        off = y * 40 + xx - VIEW
        if role == "win":
            win_cells.append((off, random.choice([7, 7, 7, 7, 7, 1, 1, 3, 3, 0])))
        elif role == "far":
            win_cells.append((off, random.choice([2, 4, 4, 6])))
        elif role == "sky":
            sky_cells.append((off, y))
        elif role == "term":
            term_cells.append(off)
random.shuffle(win_cells)
smoke = sorted([((c - VIEW), r) for (c, r) in CHIMNEYS if VIEW <= c < VIEW + 40], key=lambda t: -t[0])[:3]
assert len(smoke) == 3, smoke

# =====================================================================
# charset B: per scene, characters 64-255 (0-63: the ROM font)
# =====================================================================
SP = 32           # the space of the font
QBLOCK = ["########"] * 8


def scene_charset():
    cs = Charset(64)
    cs.add("Q15", QBLOCK, hires=True)
    return cs


def bevel_box(cv, x0, y0, x1, y1, face="g", light="w", dark="."):
    """a raised box in multicolor pixels: light top and left edge, dark bottom and right edge"""
    cv.rect(x0, y0, x1, y1, face)
    cv.rect(x0, y0, x1, y0 + 1, light)
    cv.rect(x0, y0, x0 + 1, y1, light)
    cv.rect(x0, y1 - 1, x1, y1, dark)
    cv.rect(x1 - 1, y0, x1, y1, dark)


# ---------------------------------------------------------------------
# the terminal (scene 3): a monitor on a desk, a keyboard, a mug
TB = scene_charset()
TB.add("NOTE", ["....##..", "....###.", "....#.##", "....#..#", "....#...", "..###...", ".####...", "..##...."],
       hires=True)
GLARE = [TB.add("GLARE%d" % i, rows, hires=True) for i, rows in enumerate([
    ["........", "........", "........", ".......#", "......#.", ".....#..", "....#...", "...#...."],
    ["..#.....", ".#......", "#.......", "........", "......#.", ".....#..", "....#...", "...#...."],
    ["..#.....", ".#......", "#.......", "........", "........", "........", "........", "........"]])]
term_cv = Canvas(40, 25, fill=".", role="wall")
tcol = [[8] * 40 for _ in range(25)]
# the wall: dark panels, light from the screen
term_cv.fill_fn(0, 0, 160, 160, lambda u, v: "g" if (u % 24 == 0 or (u % 4 == 1 and v % 8 == 2) or (u % 4 == 3 and v % 8 == 6)) else ".")
# the monitor case
bevel_box(term_cv, 4, 2, 156, 152)
SL, SR, ST, SB = 4, 35, 2, 16             # the screen: columns SL..SR, rows ST..SB
bevel_box(term_cv, SL * 4 - 3, ST * 8 - 5, (SR + 1) * 4 + 3, (SB + 1) * 8 + 5, face=".", light=".", dark="w")
term_cv.rect(SL * 4 - 2, ST * 8 - 4, (SR + 1) * 4 + 2, (SB + 1) * 8 + 4, "g")
term_cv.rect(SL * 4, ST * 8, (SR + 1) * 4, (SB + 1) * 8, ".")
for (cx, cy, rows) in ((SL, ST, ["gg..", "g...", "g...", "....", "....", "....", "....", "...."]),
                       (SR, ST, ["..gg", "...g", "...g", "....", "....", "....", "....", "...."]),
                       (SL, SB, ["....", "....", "....", "....", "....", "g...", "g...", "gg.."]),
                       (SR, SB, ["....", "....", "....", "....", "....", "...g", "...g", "..gg"])):
    term_cv.stamp(cx * 4, cy * 8, rows)
# the label and the power light under the screen
term_cv.stamp(132, 140, ["gggggggg", "g.cc.cc.", "gggggggg"])
term_cv.rect(20, 140, 60, 145, ".")
term_cv.rect(20, 140, 60, 141, "g")
# the stand
bevel_box(term_cv, 64, 152, 96, 160)
# the desk: a light front edge, wood grain
term_cv.fill_fn(0, 160, 160, 176, lambda u, v: "w" if v == 0 else ("g" if v < 6 and (u + v * 3) % 8 else
                                                                 ("." if v >= 6 else "w")))
term_cv.rect(0, 166, 160, 168, "g")
term_cv.rect(0, 168, 160, 176, ".")
# the keyboard, in perspective: three rows of keys
for r, (y0, x0, x1, kw) in enumerate(((176, 24, 136, 6), (184, 20, 140, 6), (192, 16, 144, 6))):
    for kx in range(x0, x1, kw):
        term_cv.rect(kx, y0, kx + kw - 1, y0 + 6, "g")
        term_cv.rect(kx, y0, kx + kw - 1, y0 + 1, "w")
        term_cv.rect(kx + kw - 2, y0 + 1, kx + kw - 1, y0 + 6, ".")
term_cv.rect(48, 192, 112, 198, "g")      # the space bar
term_cv.rect(48, 192, 112, 193, "w")
# a mug on the desk, steam
term_cv.stamp(144, 150, [" wccw  ", "wcccc.g", "gcccc..", "gcccc.g", "gcccc. ", " gggg  ", "       ", "       "])
term_cv.stamp(146, 138, [" g", "g ", " g", "  ", " g", "g "])
for cx in (36, 37):
    tcol[18][cx] = tcol[19][cx] = 8 + 2
tcol[17][33] = tcol[17][34] = 8 + 2          # the power light (red)
for y in range(ST, SB + 1):                  # the screen: font characters, hires, green
    for x in range(SL, SR + 1):
        corner = (x, y) in ((SL, ST), (SR, ST), (SL, SB), (SR, SB))
        if not corner:
            term_cv.code[y][x] = SP
            tcol[y][x] = 5
for (x, y), g in zip(((31, 3), (32, 3), (33, 3)), GLARE):
    term_cv.code[y][x] = g
    tcol[y][x] = 5
for (x, y), g in zip(((30, 4), (31, 4)), GLARE[:2]):
    term_cv.code[y][x] = g
    tcol[y][x] = 5
termMap = term_cv.to_map(TB)

# ---------------------------------------------------------------------
# the robot hall (scene 4): a brick wall in lamp light, pipes, a floor in perspective, the cable
RB = scene_charset()
room_cv = Canvas(40, 25, fill=".", role="wall")
rcol = [[8] * 40 for _ in range(25)]
LAMPS = (48, 112)


def lit(cx, cy):
    """the lamp light on wall cell cx, cy: 0..3"""
    l = max(max(0.0, 1 - math.hypot((cx * 4 + 2 - lx) * 2, (cy * 8 + 4 - 14) * 1.3) / 72) for lx in LAMPS)
    return 3 if l > 0.62 else 2 if l > 0.38 else 1 if l > 0.12 else 0


def brick(x, y):
    """bricks of 8 x 4 pixels, staggered; mortar dark; lit near the lamps"""
    if y % 4 == 3 or (x + (y // 4 % 2) * 4) % 8 == 7:
        return "."
    l = lit(x // 4, y // 8)
    if l == 3:
        return "w" if (x + y) % 2 == 0 or y % 4 == 0 else "g"
    if l == 2:
        return "w" if (x + y) % 4 == 0 else "g"
    if l == 1:
        return "g"
    return "g" if (x + y) % 2 == 0 else "."


room_cv.fill_fn(0, 0, 160, 120, brick)
for lx in LAMPS:                            # the lamps: a shade and a bright bulb
    room_cv.stamp(lx - 5, 0, ["  gggggg  ", " gwwwwwwg ", "gwwwwwwwwg", "..cccccc..", "   cccc   "])
for cx in range(9, 15):
    rcol[0][cx] = 8 + 7
for cx in range(25, 31):
    rcol[0][cx] = 8 + 7
for px_ in (14, 140):                       # two pipes with flanges, a valve wheel
    room_cv.fill_fn(px_, 0, px_ + 6, 120, lambda u, v: "wwgg.."[u] if v % 40 not in (20, 21) else "wwwgg."[u])
room_cv.stamp(10, 60, ["  gwwg  ", " w....g ", "w..ww..g", "w.w..g.g", "w.w..g.g", "w..gg..g", " g....g ", "  gggg  "])
room_cv.fill_fn(0, 120, 160, 128, lambda u, v: "w" if v == 0 else ("g" if v < 5 else "."))
# the floor: plates in perspective toward the middle, lamp light, the robot's shadow
VPX, VPY = 80, 96


SEAMS = {16: None, 17: 0, 18: 3, 19: None, 20: 5, 21: None, 22: 7, 23: None, 24: None}


def floor(u, v):
    """floor plates: the seams further apart toward the front; lamp light in pools"""
    x, y = u, v + 128
    cy = y // 8
    if y in (131, 137, 146, 160, 179):
        return "."
    band = 0 if y < 137 else 1 if y < 146 else 2 if y < 160 else 3 if y < 179 else 4
    pitch = (8, 12, 16, 24, 40)[band]
    if (x + pitch // 2) % pitch == 0:
        return "."
    l = max(max(0.0, 1 - math.hypot((x // 4 * 4 + 2 - lx) * 1.6, (cy * 8 + 4 - 140) * 2.2) / 60) for lx in LAMPS)
    if l > 0.4:
        return "w" if (x + y) % 2 == 0 else "g"
    return "g"


room_cv.fill_fn(0, 128, 160, 200, floor)
room_cv.fill_fn(0, 128, 160, 131, lambda u, v: "c" if (u + v) % 6 < 3 else ".")
for cx in range(40):
    rcol[16][cx] = 8 + 7                    # a yellow and black hazard strip along the wall
for y in range(146, 156):                   # the shadow under the robot
    half = int(math.sqrt(max(0, 1 - ((y - 151) / 5.5) ** 2)) * 26)
    for x in range(80 - half, 80 + half):
        if room_cv.px[y][x] != "." or True:
            room_cv.set(x, y, "." if abs(x - 80) < half - 3 or (x + y) % 2 else room_cv.px[y][x])
CABLEY = 21
room_cv.stamp(92, CABLEY * 8, ["        ", "  wwg   ", " wgggwww", " wgcccgg", " wgcccgg", " wgggggg", "  gg    ",
                               "        "])
room_cv.fill_fn(100, CABLEY * 8, 160, CABLEY * 8 + 8,
                lambda u, v: "." if v in (0, 7) else ("w" if v == 2 else ("g" if v in (1, 6) else ("c" if v in (3, 4) else "g"))))
for x in range(23, 40):
    room_cv.role[CABLEY][x] = "pipe"
roomMap = room_cv.to_map(RB)

# ---------------------------------------------------------------------
# the logo (scene 6): rows 0-8 over the city; metal letters with a bevel and depth, on the blue sky
LB = scene_charset()
LETTERS = {
    "B": ["######..", "##...##.", "##...##.", "##..##..", "######..", "##...##.", "##....##", "##....##", "##...##.", "######.."],
    "Y": ["##....##", "##....##", ".##..##.", ".##..##.", "..####..", "...##...", "...##...", "...##...", "...##...", "...##..."],
    "T": ["########", "########"] + ["...##..."] * 8,
    "E": ["########", "##......", "##......", "##......", "######..", "##......", "##......", "##......", "##......", "########"],
    "W": ["##....##", "##....##", "##....##", "##....##", "##.##.##", "##.##.##", "########", "###..###", "##....##", "#......#"],
    "R": ["######..", "##...##.", "##....##", "##...##.", "######..", "##.##...", "##..##..", "##...##.", "##....##", "##....##"],
    "K": ["##....##", "##...##.", "##..##..", "##.##...", "####....", "####....", "##.##...", "##..##..", "##...##.", "##....##"],
}
logo_cv = Canvas(40, 9, fill=".", role="logo")
LOGOY = 16


def in_letter(x, y):
    n, lx = divmod(x, 20)
    ly = y - LOGOY
    if not (0 <= n < 8 and 0 <= lx < 16 and 0 <= ly < 40):
        return False
    return LETTERS["BYTEWERK"[n]][ly // 4][lx // 2] == "#"


for y in range(LOGOY - 2, LOGOY + 46):
    for x in range(160):
        if in_letter(x, y):
            top = not in_letter(x, y - 1) or not in_letter(x, y - 2)
            left = not in_letter(x - 1, y)
            spec = (y - LOGOY) % 40 in (17, 18)
            logo_cv.set(x, y, "w" if top or left or spec else "c")
        elif any(in_letter(x - dx, y - dy) for dx, dy in ((0, 1), (0, 2), (1, 1), (1, 2), (1, 3), (0, 3))):
            logo_cv.set(x, y, "g")
lcol = [[8 + 1] * 40 for _ in range(9)]
GRAD = [1, 7, 7, 7, 7, 7]
for y in range(2, 8):
    for x in range(40):
        lcol[y][x] = 8 + GRAD[y - 2]
lcol[8] = [3] * 40           # the subtitle (its text is in src/intro.asm: English or Dutch)
logoMap = logo_cv.to_map(LB)
logo_cells = []
for y in range(9):
    for x in range(40):
        if logo_cv.cell(x, y) != tuple(["...."] * 8):
            logo_cells.append((y * 40 + x, x))
        else:
            logoMap[y][x] = SP
            if y != 8:
                lcol[y][x] = 8 + 1
for x in range(40):
    logoMap[8][x] = SP
# the order in which the logo is built: left to right, a little shuffled
logo_cells.sort(key=lambda c: c[1] + random.random() * 6)

# =====================================================================
# sprites
# =====================================================================
SPR = []          # (name, 64 bytes)
SPRMC = {".": 0, "a": 1, "b": 2, "c": 3}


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

# the technician: a hard hat, a work coat with reflective bands, boots (a = skin, b = orange, c = dark grey)
head = ["...bbbb.....", "..bbbbbb....", "..bbbbbb....", "..bbbbbbbb..", "...aaaa.....", "...aaca.....",
        "...aaaa.....", "....aa......", "..cccccc....", ".cccccccc...", ".cbbbbbbc...", ".cccccccca..",
        ".ccccccc.a..", ".cbbbbbbc...", "..cccccc...."]
legs = {
    "stand": ["..cc.cc.....", "..cc.cc.....", "..cc.cc.....", "..cc.cc.....", ".bbb.bbb...."],
    "midA": ["..cc..cc....", "..cc...cc...", ".cc....cc...", ".cc.....cc..", "bbb.....bbb."],
    "wide": ["..cc...cc...", ".cc.....cc..", ".cc......cc.", "cc.......cc.", "bb.......bbb"],
    "midB": ["..cc.cc.....", "..ccc.c.....", "..cc..cc....", ".cc...cc....", "bbb..bbb...."],
}
for n, k in enumerate(["stand", "midA", "wide", "midB"]):
    sprite_mc("TECH%d" % n, head + legs[k] + ["............"])
lantern_body = ["........................"] * 7 + ["...........##..........", "..........####.........",
                                                  "..........#..#.........", "..........####.........",
                                                  "...........##.........."] + ["........................"] * 9
sprite_hi("LANT0", merge(lantern_body, circle_rows(4.5, 6.0, cx=11.5, cy=9, dither=True)))
sprite_hi("LANT1", merge(lantern_body, circle_rows(5.5, 7.0, cx=11.5, cy=9, dither=True)))

# the robot: 2 x 2 expanded multicolor sprites, lit from the left (b = light grey, a = grey, c = dark grey)
ROBOT = [
    "...........cc...........",
    "...........ac...........",
    "..........aaac..........",
    "......bbbbbbaaaacc......",
    ".....bbbbbbbaaaaacc.....",
    "....bbbaaaaaaaaaaacc....",
    "....bbcccccccccccccc....",
    "....bacccccccccccccc....",
    "....bacccccccccccccc....",
    "....bbcccccccccccccc....",
    "....bbbaaaaaaaaaaacc....",
    "....bbacacacacacaacc....",
    "....bbbaaaaaaaaaaacc....",
    ".....bbbaaaaaaaaacc.....",
    "......cccccccccccc......",
    "..........acac..........",
    "..........acac..........",
    "....bbbbbbbbaaaaaacc....",
    "..cbbbaaaaaaaaaaaaacc.c.",
    ".cbcbbaaaaaaaaaaaaacccbc",
    ".cbcbacccccccccccccaccbc",
    ".cbcbacbbcaacaacaacaccbc",
    ".cbcbacccccccccccccaccbc",
    ".cbcbbaaaaaaaaaaaaacccbc",
    ".cbcbbaaaabbbbaaaaaccccc",
    ".cbcbbaaabaaaacaaaaccc.c",
    ".cbcbbaaaaaccccaaaaccc..",
    ".bacc.baaaaaaaaaaac.cac.",
    ".bacc.baaaaaaaaaaac.cac.",
    ".cbbc.bbaaaaaaaaaac.cbbc",
    "..cc..cccccccccccc...cc.",
    "......cbaaaaaaaaac......",
    "......caaaaaaaaaac......",
    "......cccccccccccc......",
    "....bbbbbbbbbbbbbbcc....",
    "...bacacacacacacacacc...",
    "..bcacacacacacacacaccc..",
    "..baaaaaaaaaaaaaaaaacc..",
    "...cccccccccccccccccc...",
    "........................",
    "........................",
    "........................",
]
ROBOT = [r.ljust(24, ".")[:24] for r in ROBOT]
assert len(ROBOT) == 42
for name, (x0, y0) in (("ROBTL", (0, 0)), ("ROBTR", (12, 0)), ("ROBBL", (0, 21)), ("ROBBR", (12, 21))):
    sprite_mc(name, [ROBOT[y][x0:x0 + 12] for y in range(y0, y0 + 21)])
eye = [list("." * 24) for _ in range(21)]
for y in (7, 8):
    for x in list(range(2, 7)) + list(range(13, 18)):
        eye[y][x] = "#"
for x in (3, 14):
    eye[6][x + 1] = "#"
sprite_hi("EYE", ["".join(r) for r in eye])
ant = [list("." * 24) for _ in range(21)]
for y in (0, 1):
    for x in (20, 21, 22, 23):
        ant[y][x] = "#"
sprite_hi("ANT", ["".join(r) for r in ant])
SMOKE0 = []
SMOKE1 = []
for y in range(21):
    a, b = "", ""
    for x in range(24):
        d0 = min(math.hypot(x - 8, (y - 16) * 1.1) / 2.8, math.hypot(x - 11, (y - 11) * 1.1) / 2.2)
        d1 = min(math.hypot(x - 9, (y - 10) * 1.1) / 3.8, math.hypot(x - 13, (y - 4) * 1.1) / 2.8)
        a += "#" if d0 < 0.75 or (d0 < 1.1 and (x + y) % 2 == 0) else "."
        b += "#" if (d1 < 0.7 and (x + y) % 2 == 0) or (d1 < 1.05 and (x * 3 + y) % 4 == 0) else "."
    SMOKE0.append(a)
    SMOKE1.append(b)
sprite_hi("SMOKE0", SMOKE0)
sprite_hi("SMOKE1", SMOKE1)
mini_top = ["....cccc....", "...cbbac....", "...cbcac....", "...cbaac....", "....cccc....", "...cbbac....",
            "..cbbaaaac..", "..cbacacac..", "..cbaaaaac..", "...cbaac...."]
sprite_mc("MINI0", mini_top + ["...cc..cc...", "...cc..cc...", "..ccc..ccc.."])
sprite_mc("MINI1", mini_top + ["...cc.cc....", "....cc.cc...", "...ccc.ccc.."])

SPRBASE = 0x5a00   # after the 8 band sprites at $5800
spr_ptr = {name: (SPRBASE - 0x4000) // 64 + i for i, (name, _) in enumerate(SPR)}


# =====================================================================
# output
# =====================================================================
def bytes_lines(data, per=16):
    return "\n".join("        .byte " + ", ".join("$%02x" % b for b in data[i:i + per]) for i in range(0, len(data), per))


def chars_b(cs):
    """characters 64-255 of a scene charset: 1536 bytes"""
    return [b for ch in cs.data[64:] for b in ch]


def main():
    os.makedirs(GEN, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    o = ["// generated by tools/gfx.py - do not edit", ""]
    o.append(".const CB_Q15 = %d" % TB["Q15"])
    o.append(".const CB_NOTE = %d" % TB["NOTE"])
    for name, p in spr_ptr.items():
        o.append(".const SP_%s = $%02x" % (name, p))
    o += [".const STAR0 = %d" % STARS[0], ".const GEAR0 = %d" % GEAR0,
          ".const NWIN = %d" % len(win_cells), ".const NSKY = %d" % len(sky_cells),
          ".const NTERM = %d" % len(term_cells), ".const NLOGO = %d" % len(logo_cells),
          ".const NSMOKE = %d" % len(smoke), ".const CABLEY = %d" % CABLEY, ""]
    o.append("// charset A (2 KB, goes to $4000)\n.macro CharsetA() {")
    o.append(bytes_lines([b for ch in A.data for b in ch]))
    o.append("}")
    o.append("// the sprites, from $%04x\n.macro Sprites() {" % SPRBASE)
    o.append(bytes_lines([b for _, d in SPR for b in d]))
    o.append("}")
    for name, cs in (("charsTerm", TB), ("charsRoom", RB), ("charsLogo", LB)):
        o.append("%s:     // charset B, characters 64-255\n%s" % (name, bytes_lines(chars_b(cs))))
    o.append("gearFrames:\n" + bytes_lines([b for f in GEARF for ch in f for b in ch]))
    o.append("cityMap:     // 80 x 25\n" + bytes_lines([c for row in cityMap for c in row], 40))
    o.append("termMap:\n" + bytes_lines([c for row in termMap for c in row], 40))
    o.append("termCol:\n" + bytes_lines([c for row in tcol for c in row], 40))
    o.append("roomMap:\n" + bytes_lines([c for row in roomMap for c in row], 40))
    o.append("roomCol:\n" + bytes_lines([c for row in rcol for c in row], 40))
    o.append("logoMap:\n" + bytes_lines([c for row in logoMap for c in row], 40))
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
    print("gfx: charset A %d chars; B: terminal %d, hall %d, logo %d; %d sprites; %d windows, %d sky cells, "
          "%d logo cells; smoke %s" % (A.next, TB.next - 64, RB.next - 64, LB.next - 64, len(SPR), len(win_cells),
                                       len(sky_cells), len(logo_cells), smoke))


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
    render(A.data, cityMap, night, d023=12).resize((W * 16, H * 16), Image.NEAREST).save(
        os.path.join(BUILD, "preview_city_night.png"))
    dawn = [row[:] for row in night]
    rnd = random.Random(7)
    for y in range(22):
        for x in range(W):
            role = city.role[y][x]
            if role == "sky":
                dawn[y][x] = 8 + DAWN[3][y]
            elif role == "win":
                dawn[y][x] = 8 + rnd.choice([7, 7, 7, 1, 3, 0])
            elif role == "far":
                dawn[y][x] = 8 + rnd.choice([2, 4, 6])
            elif role == "term":
                dawn[y][x] = 8 + 5
    view = [row[VIEW:VIEW + 40] for row in cityMap]
    vcol = [row[VIEW:VIEW + 40] for row in dawn]
    render(A.data, view, vcol).resize((640, 400), Image.NEAREST).save(os.path.join(BUILD, "preview_city_dawn.png"))
    lmap = [row[:] for row in logoMap]
    for i, row in enumerate(lmap):
        view[i] = row
        vcol[i] = lcol[i]
    a = render(A.data, view, vcol)
    b = render(rom_font() + LB.data[64:], view[:9], vcol[:9], bg=6)
    a.paste(b.crop((0, 0, 320, 72)), (0, 0))
    a.resize((640, 400), Image.NEAREST).save(os.path.join(BUILD, "preview_title.png"))
    render(rom_font() + TB.data[64:], termMap, tcol, 11, 12).resize((640, 400), Image.NEAREST).save(
        os.path.join(BUILD, "preview_term.png"))
    render(rom_font() + RB.data[64:], roomMap, rcol, 11, 12).resize((640, 400), Image.NEAREST).save(
        os.path.join(BUILD, "preview_room.png"))
    sheet = Image.new("RGB", (len(SPR) * 26, 23), (40, 40, 60))
    for n, (name, d) in enumerate(SPR):
        mc = name.startswith(("TECH", "ROB", "MINI"))
        for y in range(21):
            v = (d[y * 3] << 16) | (d[y * 3 + 1] << 8) | d[y * 3 + 2]
            for x in range(24):
                if mc:
                    p = (v >> (22 - (x // 2) * 2)) & 3
                    if name.startswith("ROB"):
                        c = (None, 12, 15, 11)[p]
                    elif name.startswith("TECH"):
                        c = (None, 10, 8, 11)[p]
                    else:
                        c = (None, 1, 5, 0)[p]
                else:
                    c = 1 if (v >> (23 - x)) & 1 else None
                if c is not None:
                    sheet.putpixel((n * 26 + 1 + x, 1 + y), PAL[c])
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(os.path.join(BUILD, "preview_sprites.png"))


if __name__ == "__main__":
    main()
