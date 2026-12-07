#!/usr/bin/env python3
"""tiles.py - the graphics of Bytewerk's characters, drawn here as text: multicolour tiles of 2 x 2 characters
(8 x 16 wide pixels each), the zones' colours, and the small characters 64-127 (the logo's bevelled blocks, the
medal lamps, the workshop's cursor, the panel's pipes).

Writes src/gen/tiles.asm and build/preview_tiles.png (every tile in every zone's colours).

The screen runs in multicolour character mode. A wide pixel is one of:
    .  the background (black)
    d  $d022: the zone's dark colour (shadows, outlines)
    m  $d023: the light colour (metal, highlights; the same in every zone)
    #  the character's own colour (its colour RAM, 0-7: crates, lamps, the robot's chest)
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "gen", "tiles.asm")
FIRST = 128                     # the tiles: characters 128-191 ($3400; the status strip's sprites start at 192)
SMALL = 64                      # the small characters: 64-127 ($3200)
BITS = {".": 0, "d": 1, "m": 2, "#": 3}

# the C64's colours (as VICE shows them)
PAL = [(0, 0, 0), (255, 255, 255), (129, 51, 56), (117, 206, 200), (142, 60, 151), (86, 172, 77), (46, 44, 155),
       (237, 241, 113), (142, 80, 41), (85, 56, 0), (196, 108, 113), (74, 74, 74), (123, 123, 123),
       (169, 255, 159), (112, 109, 235), (178, 178, 178)]

# per zone: $d022 (dark), $d023 (light), the wall's own colour, the floor's own colour
ZONES = [
    (11, 15, 1, 12 & 7),        # 1 loading bay: grey bricks
    (9, 15, 7, 0),              # 2 turning engine: brass plates with a gear
    (6, 15, 3, 0),              # 3 sensor hall: blue panels, cyan lamps
    (11, 15, 5, 0),             # 4 counting room: rails with green beads
    (4, 15, 2, 0),              # 5 the machine's heart: purple pipes, red rings
    (8, 15, 7, 0),              # 6 the control room: orange panels with yellow lamps and switches
]
CRATE_RED, CRATE_BLUE = 2, 3    # the crates' own colours (and the robot's chest while it holds one)
ROBOT_A, ROBOT_B = 1, 5         # the robots' chests, empty-handed
LIFT_OWN = 7
TITLE_PAL = (11, 15)            # the title and the end: dark grey, light grey (the logo's chrome, the silver lamp)

TILES = {}
TILES["FLOOR"] = [
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "d.......",
]
TILES["WALL"] = [                   # bricks: a light top edge, a dark body, black mortar
        "mmm.mmmm",
        "ddd.dddd",
        "ddd.dddd",
        "........",
        "m.mmmmm.",
        "d.ddddd.",
        "d.ddddd.",
        "........",
        "mmm.mmmm",
        "ddd.dddd",
        "ddd.dddd",
        "........",
        "m.mmmmm.",
        "d.ddddd.",
        "d.ddddd.",
        "........",
]
TILES["LIFT"] = [
        "mmmmmmmm",
        "m#.#.#.d",
        "m......d",
        "m......d",
        "m..##..d",
        "m.####.d",
        "m######d",
        "m..##..d",
        "m..##..d",
        "m..##..d",
        "m......d",
        "m......d",
        "m......d",
        "m#.#.#.d",
        "m......d",
        "mddddddd",
]
TILES["CRATE"] = [
    "........",
    ".mmmmmm.",
    ".m####d.",
    ".m#dd#d.",
    ".md##dd.",
    ".m#dd#d.",
    ".m####d.",
    ".mddddd.",
    ".m####d.",
    ".m#dd#d.",
    ".md##dd.",
    ".m#dd#d.",
    ".m####d.",
    ".mddddd.",
    "........",
    "........",
]
TILES["CRATEL"] = [                 # a crate on a lift
    "mmmmmmmm",
    "m#.#.#.d",
    "m.mmmm.d",
    "m.####.d",
    "m.d##d.d",
    "m.#dd#.d",
    "m.d##d.d",
    "m.####.d",
    "m.dddd.d",
    "m.####.d",
    "m.d##d.d",
    "m.#dd#.d",
    "m.####.d",
    "m.dddd.d",
    "m#.#.#.d",
    "mddddddd",
]
# the robot, seen from above, facing north: tracks at the sides, a lamp in front, its chest in its own colour
ROBOT_N = [
    "...mm...",
    "..dmmd..",
    "md####dm",
    "dd####dd",
    "md#dd#dm",
    "dd#dd#dd",
    "md####dm",
    "dd####dd",
    "md####dm",
    "dd#dd#dd",
    "md####dm",
    "dd####dd",
    "mdd##ddm",
    "dd....dd",
    "md....dm",
    "........",
]
ROBOT_E = [
    "........",
    "dmdmdmd.",
    "ddddddd.",
    ".#####d.",
    ".######.",
    ".#d##d##",
    ".#d##d#m",
    ".#d##d#m",
    ".#d##d#m",
    ".#d##d#m",
    ".#d##d##",
    ".######.",
    ".#####d.",
    "ddddddd.",
    "dmdmdmd.",
    "........",
]


def flip_v(t):
    return t[::-1]


def flip_h(t):
    return [r[::-1] for r in t]


TILES["ROBOTN"] = ROBOT_N
TILES["ROBOTE"] = ROBOT_E
TILES["ROBOTS"] = flip_v(ROBOT_N)
TILES["ROBOTW"] = flip_h(ROBOT_E)

# the walls of zones 2-6 (zone 1: WALL)
TILES["WALL2"] = [              # the turning engine: a brass plate with a gear
    "mmmmmmm.",
    "m#dddd#.",
    "mddddddd",
    "mdd##ddd",
    "md#dd#dd",
    "m#d..d#d",
    "m#d..d#d",
    "md#dd#dd",
    "mdd##ddd",
    "mddddddd",
    "m#dddd#d",
    "mddddddd",
    "........",
    "mmm.mmmm",
    "ddd.dddd",
    "........",
]
TILES["WALL3"] = [              # the sensor hall: panels with rows of lamps
    "mmmmmmmm",
    "d#d#d#d#",
    "dddddddd",
    "........",
    "mm.mmmm.",
    "dd.dddd.",
    "dd.dddd.",
    "........",
    "mmmmmmmm",
    "#d#d#d#d",
    "dddddddd",
    "........",
    "mmmm.mm.",
    "dddd.dd.",
    "dddd.dd.",
    "........",
]
TILES["WALL4"] = [              # the counting room: rails with beads
    "mmmmmmmm",
    "dddddddd",
    ".##..##.",
    "#mm##mm#",
    "####d###",
    ".dd..dd.",
    "mmmmmmmm",
    "dddddddd",
    "..##..##",
    "m#mm##mm",
    "d####d##",
    "..dd..dd",
    "mmmmmmmm",
    "dddddddd",
    "........",
    "........",
]
TILES["WALL5"] = [              # the heart: pipes with rings
    "mmmmmmmm",
    "#d#dddd#",
    "#d#dddd#",
    "#d#dddd#",
    "dddddddd",
    "........",
    "mmm.mmmm",
    "ddd#dddd",
    "ddd#dddd",
    "ddd#dddd",
    "........",
    "mmmmmm.m",
    "dd#ddd.d",
    "dd#ddd.d",
    "dddddd.d",
    "........",
]
TILES["WALL6"] = [              # the control room: a panel with a lamp, switches and a dial
    "mmmmmmmm",
    "mddddddd",
    "md##dd#d",
    "md##dddd",
    "mddddddd",
    "mdmdmdmd",
    "md#d#dmd",
    "mdmdmdmd",
    "mddddddd",
    "mdmmmmdd",
    "mdm##mdd",
    "mdmmmmdd",
    "mddddd#d",
    "mddddddd",
    "dddddddd",
    "........",
]
# the workshop's cursor: four white corners
TILE_CURSOR = [
    "###..###",
    "#......#",
    "#......#",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "........",
    "#......#",
    "#......#",
    "###..###",
]


def logo_block(mask):
    """the logo's block (4 x 8 wide pixels) with its neighbours (1 up, 2 down, 4 left, 8 right): the body light
    (m), lit (#) where it has no neighbour above or to the left, in shadow (d) below and to the right, the open
    corners round"""
    up, down, left, right = mask & 1, mask & 2, mask & 4, mask & 8
    g = [["m"] * 4 for _ in range(8)]
    if not up:
        g[0] = ["#"] * 4
        g[1] = ["#"] * 4
    if not left:
        for r in g:
            r[0] = "#"
    if not down:
        g[6] = ["d"] * 4
        g[7] = ["d"] * 4
        if not left:
            g[6][0] = "#"
    if not right:
        for y in range(8):
            if up or y > 1:
                g[y][3] = "d"
    if not up and not left:
        g[0][0] = "."
    if not up and not right:
        g[0][3] = "."
    if not down and not left:
        g[7][0] = "."
    if not down and not right:
        g[7][3] = "."
    return ["".join(r) for r in g]


SMALLS = {}                     # name: 8 rows of 4 wide pixels
for mask in range(16):
    SMALLS["LOGO%d" % mask] = logo_block(mask)
SMALLS["LAMPE"] = [".dd.", "d..d", "d..d", "d..d", "d..d", "d..d", "d..d", ".dd."]     # no medal: an empty socket
SMALLS["LAMPO"] = [".##.", "#m##", "#m##", "####", "####", "####", "###d", ".dd."]     # bronze, gold: own colour
SMALLS["LAMPS"] = [".mm.", "m#mm", "m#mm", "mmmm", "mmmm", "mmmm", "mmmd", ".dd."]     # silver: $d023
# the panel: a pipe down the middle of a character, a joint, a pipe across
SMALLS["PIPEV"] = [".dm.", ".dm.", ".dm.", ".dm.", ".dm.", ".dm.", ".dm.", ".dm."]
SMALLS["PIPEJ"] = ["dmmd", "d##d", "d##d", "dmmd", ".dm.", ".dm.", ".dm.", ".dm."]
SMALLS["PIPEH"] = ["....", "....", "....", "mmmm", "dddd", "....", "....", "...."]
SMALLS["PIPET"] = ["....", "....", "....", "mmmm", "ddmd", ".dm.", ".dm.", ".dm."]     # top end: the pipe turns down
SMALLS["PIPEL"] = [".dm.", ".dm.", ".dm.", ".dmm", ".ddd", "....", "....", "...."]     # the pipe turns right
SMALLS["PIPER"] = [".dm.", ".dm.", ".dm.", "mmm.", "ddd.", "....", "....", "...."]     # the pipe from the left turns up
SMALLS["PIPEX"] = [".dm.", ".dm.", ".dm.", "mmmm", "dddd", ".dm.", ".dm.", ".dm."]     # a T to the right/left


def tile_chars(t):
    """a tile (16 rows of 8) as 4 characters: top left, top right, bottom left, bottom right"""
    out = []
    for cy in range(2):
        for cx in range(2):
            out.append([cell_byte(t[cy * 8 + y][cx * 4:cx * 4 + 4]) for y in range(8)])
    return out


def cell_byte(s):
    b = 0
    for ch in s:
        b = b * 4 + BITS[ch]
    return b


def colours(zone):
    d022, d023, wall, floor = ZONES[zone]
    return d022, d023


def render(t, own, d022, d023, scale=1):
    """a tile or small character as an image (2 hires pixels per wide pixel)"""
    h, w = len(t), len(t[0])
    im = Image.new("RGB", (w * 2, h))
    cols = {".": PAL[0], "d": PAL[d022], "m": PAL[d023], "#": PAL[own]}
    for y in range(h):
        for x in range(w):
            im.putpixel((2 * x, y), cols[t[y][x]])
            im.putpixel((2 * x + 1, y), cols[t[y][x]])
    return im


def preview():
    """each zone: a little room (wall, floor, lift, crates, robots) and the tiles one by one"""
    room = ["WWWWWWWW",
            "W..L.LRW",
            "W.A....W",
            "W..BKC.W",
            "W..b...W",
            "WWWWWWWW"]
    zw = len(room[0]) * 16
    im = Image.new("RGB", (len(ZONES) * (zw + 8) + 8, len(room) * 16 + 16 + 40), PAL[0])
    for z, (d022, d023, wall, floor) in enumerate(ZONES):
        walls = ["WALL", "WALL2", "WALL3", "WALL4", "WALL5", "WALL6"][z]
        for y, row in enumerate(room):
            for x, c in enumerate(row):
                name, own = {"W": (walls, wall), ".": ("FLOOR", floor), "L": ("LIFT", LIFT_OWN),
                             "R": ("CRATE", CRATE_RED), "B": ("CRATE", CRATE_BLUE), "K": ("CRATEL", CRATE_RED),
                             "A": ("ROBOTE", ROBOT_A), "C": ("ROBOTN", ROBOT_B), "b": ("ROBOTS", CRATE_BLUE)}[c]
                im.paste(render(TILES[name], own, d022, d023), (8 + z * (zw + 8) + x * 16, 8 + y * 16))
        x0 = 8 + z * (zw + 8)
        for i, name in enumerate(["ROBOTW", "CRATEL", "CRATE"]):
            im.paste(render(TILES[name], CRATE_BLUE, d022, d023), (x0 + i * 18, 16 + len(room) * 16))
    # the logo's blocks and the lamps on the title's colours
    x = 8
    for m in range(16):
        im.paste(render(SMALLS["LOGO%d" % m], 7, *TITLE_PAL), (x + m * 10, len(room) * 16 + 36))
    for i, (n, own) in enumerate([("LAMPE", 1), ("LAMPO", 2), ("LAMPS", 1), ("LAMPO", 7), ("LAMPO", 1)]):
        im.paste(render(SMALLS[n], own, *TITLE_PAL), (180 + i * 10, len(room) * 16 + 36))
    os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
    im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(os.path.join(ROOT, "build", "preview_tiles.png"))


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    o = ["// generated by tools/tiles.py - do not edit"]
    assert len(TILES) * 4 <= 64, "the tiles run into the status strip's sprites"
    data = []
    for n, (name, t) in enumerate(TILES.items()):
        assert len(t) == 16 and all(len(r) == 8 for r in t), name
        o.append(".const T_%s = %d" % (name, FIRST + n * 4))
        for c in tile_chars(t):
            data += c
    o.append(".macro Tiles() {")
    for i in range(0, len(data), 16):
        o.append("        .byte " + ", ".join("$%02x" % b for b in data[i:i + 16]))
    o.append("}")
    # the small characters 64-127: the cursor's tile first (4), then the rest
    small = tile_chars(TILE_CURSOR)
    o.append(".const C_CURSORT = %d" % SMALL)
    for n, (name, rows) in enumerate(SMALLS.items()):
        assert len(rows) == 8 and all(len(r) == 4 for r in rows), name
        o.append(".const C_%s = %d" % (name, SMALL + 4 + n))
        small.append([cell_byte(r) for r in rows])
    assert len(small) <= 64
    o.append(".macro Smalls() {")
    for c in small:
        o.append("        .byte " + ", ".join("$%02x" % b for b in c))
    o.append("}")
    # the lift's arrow rises: 4 frames, its rows 4-11 rolled up by 2 each (one frame per eighth note)
    o.append(".macro LiftFrames() {")
    lift = TILES["LIFT"]
    for f in range(4):
        win = lift[4:12]
        t = lift[:4] + win[2 * f:] + win[:2 * f] + lift[12:]
        o.append("        .byte " + ", ".join("$%02x" % b for c in tile_chars(t) for b in c))
    o.append("}")
    # the colours: per zone $d022, $d023, the wall's and the floor's colour RAM (+8: multicolour)
    for k, name in enumerate(["ZD022", "ZD023", "ZWALL", "ZFLOOR"]):
        vals = [z[k] + (8 if k >= 2 else 0) for z in ZONES]
        o.append(".const %s = List().add(%s)" % (name, ", ".join(str(v) for v in vals)))
    o.append(".const MC_RED = %d" % (8 + CRATE_RED))
    o.append(".const MC_BLUE = %d" % (8 + CRATE_BLUE))
    o.append(".const MC_ROBA = %d" % (8 + ROBOT_A))
    o.append(".const MC_ROBB = %d" % (8 + ROBOT_B))
    o.append(".const MC_LIFT = %d" % (8 + LIFT_OWN))
    o.append(".const TD022 = %d" % TITLE_PAL[0])
    o.append(".const TD023 = %d" % TITLE_PAL[1])
    open(OUT, "w").write("\n".join(o) + "\n")
    preview()
    print("tiles: %d tiles (characters %d-%d), %d small characters (%d-%d)" % (
        len(TILES), FIRST, FIRST + len(TILES) * 4 - 1, len(small), SMALL, SMALL + len(small) - 1))


if __name__ == "__main__":
    main()
