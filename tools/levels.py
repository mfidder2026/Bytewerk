#!/usr/bin/env python3
"""levels.py - the puzzles of Bytewerk: levels/*.txt -> src/gen/levels.asm, each proven solvable.

    python tools/levels.py            # check every puzzle with the reference VM (tools/vm.py), write the data
    python tools/levels.py --show     # also print every run step by step

A puzzle file (levels/zZ_NN_name.txt, in play order):
    zone: 1                           (1-6: which instructions the editor offers, see ZONES)
    name: FIRST STEPS                 (at most 19 characters: the top border)
    task: PUT THE RED CRATE ON THE LIFT   (at most 40: the top line of the screen)
    name nl: DE EERSTE STAPPEN        (the same in Dutch: the build with BW_LANG=nl, tools/lang.py)
    task nl: ZET HET RODE KRAT OP DE LIFT
    hint: THE CRATE IS RIGHT IN FRONT  (two tips, shown in the band on request: hint, hint 2, hint nl, hint 2 nl)
    goal: red | blue | crate          (which crates must end on a lift)
    map:                              (at most 11 x 10, walls all around)
    #  wall   .  floor   L  lift   r / b  a red / blue crate (R / B on a lift)
    ^ > v <   robot A and where it looks      N E S W   robot B (on floor; zones 5 and 6)
    solution:                         (robot A's program: one instruction per line, see tools/vm.py)
    solution b:                       (robot B's, with two robots)
The reference solution gives the par: its lines (both robots) and steps.
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vm  # noqa: E402
import lang  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "gen", "levels.asm")
GOALS = {"red": 1, "blue": 2, "crate": 3}
# the zones: name and the instructions the editor offers there
ZONES = [
    ("LOADING BAY", {1, 2, 3, 4, 5}),
    ("TURNING ENGINE", {1, 2, 3, 4, 5, 8}),
    ("SENSOR HALL", {1, 2, 3, 4, 5, 6, 7, 8}),
    ("COUNTING ROOM", {1, 2, 3, 4, 5, 8, 9, 10, 11}),          # the sensors are off here: count
    ("THE MACHINE'S HEART", {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}),
    ("THE CONTROL ROOM", {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14}),   # CALL and BACK
]
ZONE_NL = ["DE LAADRUIMTE", "DE DRAAIMOTOR", "DE SENSORHAL", "DE TELKAMER", "HART VAN DE MACHINE", "DE REGELKAMER"]
HINTS = ("hint", "hint 2", "hint nl", "hint 2 nl")
HINTMAX = 90                                # a tip's length (the band scrolls it)


def zone_name(z):
    return ZONE_NL[z] if lang.current() == "nl" else ZONES[z][0]
HEAD = 14                                   # w h x y dir goal parL parS(2) robots bx by bdir zone
# a puzzle's record: the head, name (24), task (40), the two reference solutions (32 each), then the room: w * h
# cells, row by row, each grid | item * 4 (src/bytewerk.asm, resetRoom)
CELLS = HEAD + 24 + 40 + 32 + 32
WSREC = CELLS + 11 * 10                     # the workshop's room: always 11 x 10


def load(path, strict=True):
    lv = {"file": os.path.basename(path)}
    section = None
    mp, sol = [], {"solution": [], "solution b": []}
    for raw in open(path, encoding="utf-8"):
        line = raw.rstrip("\n")
        if line.startswith("#") and section is None:
            continue
        if section == "map" and line and not line.endswith(":"):
            mp.append(line)
            continue
        if section in sol and line.strip() and not line.strip().endswith(":"):
            sol[section].append(line.strip())
            continue
        if not line.strip():
            continue
        key, _, val = line.partition(":")
        key = key.strip()
        if key in ("map", "solution", "solution b"):
            section = key
        else:
            lv[key] = val.strip()
            section = None
    for k in ("name", "task", "name nl", "task nl") + HINTS:
        assert not strict or k in lv, (path, "no " + k)
    for k in HINTS:
        assert len(lv.get(k, "")) <= HINTMAX, (path, k, len(lv.get(k, "")))
    nl = lang.current() == "nl"
    name, task = lv.get("name nl" if nl else "name", "").upper(), lv.get("task nl" if nl else "task", "").upper()
    for t, n in ((lv.get("name", ""), 19), (lv.get("task", ""), 40), (lv.get("name nl", ""), 19),
                 (lv.get("task nl", ""), 40)):
        assert len(t) <= n, (path, t)                                  # 19: what the top border shows
    zone = int(lv["zone"])
    assert 1 <= zone <= len(ZONES), path
    h, w = len(mp), max(len(r) for r in mp)
    assert 3 <= w <= 11 and 3 <= h <= 10, (path, w, h)
    grid, items = [1] * 160, [0] * 160
    robots = [None, None]
    for y, row in enumerate(mp):
        row = row.ljust(w, "#")
        for x, ch in enumerate(row):
            i = y * 16 + x
            edge = x in (0, w - 1) or y in (0, h - 1)
            assert not edge or ch == "#", (path, "the edge must be wall", x, y)
            if ch == "#":
                continue
            grid[i] = 2 if ch in "LRB" else 0
            if ch in "rR":
                items[i] = 1
            elif ch in "bB":
                items[i] = 2
            elif ch in "^>v<":
                assert robots[0] is None, path
                robots[0] = (x, y, "^>v<".index(ch))
            elif ch in "NESW":
                assert robots[1] is None, path
                robots[1] = (x, y, "NESW".index(ch))
            else:
                assert ch in ".L", (path, ch)
    assert robots[0], path
    robots = [r for r in robots if r]
    assert len(robots) == 1 or zone >= 5, (path, "two robots from zone 5 on")
    assert len(robots) == 2 or zone != 5, (path, "two robots in zone 5")
    progs = [[vm.parse_line(s) for s in sol["solution"]]]
    if len(robots) == 2:
        progs.append([vm.parse_line(s) for s in sol["solution b"]])
    for p in progs:
        assert not strict or 1 <= len(p) <= 16, (path, len(p))
        for op, _ in p:
            assert op in ZONES[zone - 1][1], (path, "not in this zone", vm.OPS[op])
    hints = [lv.get(k, "").upper() for k in (HINTS[2:] if nl else HINTS[:2])]
    lv.update(name=name, task=task, hints=hints, w=w, h=h, grid=grid, items=items, robots=robots, goal=GOALS[lv["goal"]],
              progs=progs, zone=zone)
    return lv


def check(lv, show=False):
    m = vm.VM(lv, lv["progs"])
    assert not m.solved(), (lv["file"], "solved before the start")
    while True:
        if show:
            print("  %3d  " % m.steps + "  ".join("%s pc %2d x %2d y %2d dir %d hold %d a %3d" % (
                "AB"[k], r.pc, r.x, r.y, r.dir, r.hold, r.a) for k, r in enumerate(m.robots)))
        if m.step() != vm.RUNNING:
            break
    assert m.status == vm.SOLVED, (lv["file"], vm.STATUS[m.status])
    lv["par"] = (sum(len(p) for p in lv["progs"]), m.steps)
    return m


def all_levels():
    return [load(p) for p in sorted(glob.glob(os.path.join(ROOT, "levels", "*.txt")))]


def pad(s, n):
    return '"%s"' % s.ljust(n)


def prog_bytes(p):
    return [b for line in p for b in line] + [0] * (32 - 2 * len(p))


def main():
    show = "--show" in sys.argv
    levels = all_levels()
    o = ["// generated by tools/levels.py - do not edit", ".label NLEVELS = %d" % len(levels),
         ".label NZONES = %d" % len(ZONES), ".label LV_CELLS = %d" % CELLS, ".label WSREC = %d" % WSREC, ""]
    for n, lv in enumerate(levels):
        if show:
            print(lv["file"])
        check(lv, show)
        print("%-34s zone %d  %2d x %2d  %d robot%s  par %2d lines %3d steps" % (
            lv["file"], lv["zone"], lv["w"], lv["h"], len(lv["robots"]), " " if len(lv["robots"]) == 1 else "s",
            *lv["par"]))
        (x, y, d), (bx, by, bd) = lv["robots"][0], (lv["robots"] + [(0, 0, 0)])[1]
        o.append("lvl%d:" % n)
        o.append("        .byte %s   // w h x y dir goal par lines, par steps, robots, robot B, zone" % ", ".join(
            str(v) for v in (lv["w"], lv["h"], x, y, d, lv["goal"], lv["par"][0], lv["par"][1] & 255,
                             lv["par"][1] >> 8, len(lv["robots"]), bx, by, bd, lv["zone"] - 1)))
        o.append("        .text %s" % pad(lv["name"], 24))
        o.append("        .text %s" % pad(lv["task"], 40))
        for p in lv["progs"] + [[]] * (2 - len(lv["progs"])):
            o.append("        .byte " + ", ".join(str(v) for v in prog_bytes(p)) + "   // a reference solution")
        for y in range(lv["h"]):
            o.append("        .byte " + ", ".join(str(lv["grid"][y * 16 + x] | lv["items"][y * 16 + x] << 2)
                                             for x in range(lv["w"])))
    o.append("lvlLo: .byte " + ", ".join("<lvl%d" % n for n in range(len(levels))))
    o.append("lvlHi: .byte " + ", ".join(">lvl%d" % n for n in range(len(levels))))
    o.append("lvlZone: .byte " + ", ".join(str(lv["zone"] - 1) for lv in levels))
    # the tips: two per puzzle, each a band text (ends with 0)
    for n, lv in enumerate(levels):
        for k, t in enumerate(lv["hints"]):
            o.append("hint%d_%d: .text %s" % (n, k, pad("TIP %d: %s  -  " % (k + 1, t), 0)))
            o.append("        .byte 0")
    o.append("hintLo: .byte " + ", ".join("<hint%d_%d" % (n, k) for n in range(len(levels)) for k in range(2)))
    o.append("hintHi: .byte " + ", ".join(">hint%d_%d" % (n, k) for n in range(len(levels)) for k in range(2)))
    for z in range(len(ZONES)):
        name = zone_name(z)
        assert len(name) <= 19, name                  # the top border
        o.append("zoneName%d: .text %s" % (z, pad(name, 24)))
    o.append("zoneNameLo: .byte " + ", ".join("<zoneName%d" % z for z in range(len(ZONES))))
    o.append("zoneNameHi: .byte " + ", ".join(">zoneName%d" % z for z in range(len(ZONES))))
    o.append("zoneOps: .byte " + ", ".join("%d" % (1 if op in ops else 0) for name, ops in ZONES
                                            for op in range(16)) + "   // per zone, per opcode (16 each)")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write("\n".join(o) + "\n")
    print("levels: %d puzzles, all solvable -> %s" % (len(levels), os.path.relpath(OUT, ROOT)))


if __name__ == "__main__":
    main()
