#!/usr/bin/env python3
"""wstest.py - the workshop in VICE: build a room with the keys, test it, program it, run it.

    python tools/wstest.py          # PAL
    python tools/wstest.py --ntsc

From the title, F5 opens the workshop. The test first asks for a goal no crate has (F1 must refuse), then
builds a room key by key and compares the workshop's bytes (wsGoal ... wsCell) with what the keys should
give; F1 turns it into a puzzle, whose room on the C64 must equal the one Python builds from those bytes.
It types a program, runs it (F3) and compares the end with the Python VM (tools/vm.py); the medals stay as
they were. N goes back to building the room. C shows the room's code (tools/roomcode.py must give the same);
a wrong code typed in is refused, another room's code becomes the room. RUN/STOP goes to the title.
Screenshots: build/shot/ws_*.png.
"""
import argparse
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vm  # noqa: E402
import roomcode  # noqa: E402
from vmtest import LSUF, C64, Mon, PRG, ROOT, WATCHDOG, c64run, detached, free_port, key_codes, kill_tree, symbols  # noqa: E402

K_RIGHT, K_DOWN, K_F1, K_F3, K_F5, K_N, K_STOP, SHIFT = 2, 7, 4, 5, 6, 39, 63, 0x80
K_W, K_L, K_R, K_B, K_G, K_1, K_2, K_SPACE = 9, 42, 17, 28, 26, 56, 59, 60
TITLE, EDIT, WSHOP, CODEM, NLEVELS = 6, 0, 9, 10, 36
K_C, K_RETURN, K_DEL = 20, 1, 0
# the code's letters and digits: their keys (CIA row * 8 + column)
CODE_KEYS = dict(zip("ABCDEFGHJKLMNPQRSTUVWXYZ23456789",
                     [10, 28, 20, 18, 14, 21, 26, 29, 34, 37, 42, 36, 39, 41, 62, 17, 13, 22, 30, 31, 9, 23, 25, 12,
                      59, 8, 11, 16, 19, 24, 27, 32]))


def room(ws):
    """the workshop's bytes (wsGoal ... wsCell, 80) as a level for tools/vm.py: 11 x 10, walls all around"""
    goal, ax, ay, ad, bots, bx, by, bd = ws[:8]
    grid, items = [1] * 160, [0] * 160
    for k, c in enumerate(ws[8:80]):
        i = (k // 9 + 1) * 16 + k % 9 + 1
        grid[i], items[i] = c & 3, c >> 2
    robots = [(ax, ay, ad)] + ([(bx, by, bd)] if bots == 2 else [])
    return {"grid": grid, "items": items, "goal": goal, "robots": robots}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ntsc", action="store_true")
    ap.add_argument("--nl", action="store_true", help="the Dutch build")
    a = ap.parse_args()
    sym = symbols()
    shots = os.path.join(ROOT, "build", "shot")
    os.makedirs(shots, exist_ok=True)
    tag = ("ntsc" if a.ntsc else "pal") + LSUF
    port = free_port()
    vice = subprocess.Popen([c64run.VICE, "-default", "-ntsc" if a.ntsc else "-pal", "+sound", "-warp",
                             "-jamaction", "5", "-drive8type", "0",
                             "-remotemonitor", "-remotemonitoraddress", f"ip4://127.0.0.1:{port}",
                             "-autostartprgmode", "1", "-autostart", PRG],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detached())
    subprocess.Popen([sys.executable, "-c", WATCHDOG, str(vice.pid), "300"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detached())
    fails = []

    def check(what, got, want):
        if got != want:
            fails.append(what)
            print("DIFFERENT %s: C64 %s, want %s" % (what, got, want))

    try:
        mon = Mon(port)
        mon.pokes = 0
        c64 = C64(mon, sym)
        assert c64.wait("mode", TITLE), "no title"
        medals = c64.read("medal", NLEVELS)
        c64.keys([K_F5])
        check("F5 on the title opens the workshop", c64.wait("mode", WSHOP), True)
        time.sleep(0.5)
        mon.run(['screenshot "%s" 2' % os.path.join(shots, "ws_room_%s.png" % tag)])

        c64.keys([K_G, K_F1])                     # goal: blue, but there is no blue crate yet
        time.sleep(0.5)
        check("F1 without a crate of the goal refused", c64.read("mode", 1)[0], WSHOP)
        no = sym["bandWsNo"]
        check("the band says why", c64.read("msgP", 2), [no & 255, no >> 8])

        c64.keys([K_DOWN | SHIFT, K_B] +           # the red crate (5, 4) becomes blue
                 [K_RIGHT] * 3 + [K_R] +           # a red crate on the lift (8, 4)
                 [K_RIGHT | SHIFT, K_L] +          # a lift at (7, 4)
                 [K_DOWN, K_W] +                   # a wall at (7, 5)
                 [K_RIGHT | SHIFT] * 5 + [K_DOWN] * 3 + [K_2, K_2] +   # robot B at (2, 8), turned east
                 [K_DOWN | SHIFT] * 4 + [K_1] * 4 + [K_SPACE, K_W])    # robot A turns round; stays
        cells = [0] * 72
        cells[3 * 9 + 4], cells[3 * 9 + 7], cells[3 * 9 + 6], cells[4 * 9 + 6] = 8, 6, 2, 1
        want = [2, 2, 4, 1, 2, 2, 8, 1] + cells
        ws = c64.read("wsGoal", 80)
        check("the room built with the keys", ws, want)
        mon.run(['screenshot "%s" 2' % os.path.join(shots, "ws_built_%s.png" % tag)])

        c64.keys([K_F1])
        check("F1 makes it a puzzle", c64.wait("mode", EDIT, 5) and c64.read("lvl", 1)[0], NLEVELS)
        check("the band: the zone's help again", c64.read("msgP", 2) != [no & 255, no >> 8], True)
        lv = room(ws)
        check("the puzzle's room", (c64.read("grid", 160), c64.read("items", 160)), (lv["grid"], lv["items"]))
        p = vm.parse_line
        prog = [p("MOVE"), p("MOVE"), p("GRAB"), p("MOVE"), p("MOVE"), p("DROP")]
        c64.keys(key_codes(prog) + [K_F3])
        check("the run ends", c64.wait("rstatus", vm.SOLVED, 30), True)
        m = vm.VM(lv, [prog])
        m.run()
        got, want = c64.state(), m.state()
        check("the run as in the Python VM", {k: got[k] for k in want}, want)
        mon.run(['screenshot "%s" 2' % os.path.join(shots, "ws_solved_%s.png" % tag)])
        check("the medals stay", c64.read("medal", NLEVELS), medals)

        c64.keys([K_N])
        check("N goes back to the room", c64.wait("mode", WSHOP, 5), True)
        check("the room is still there", c64.read("wsGoal", 80), ws)

        # the room's code
        c64.keys([K_C])
        check("C shows the room's code", c64.wait("mode", CODEM, 5), True)
        code = roomcode.encode(ws)
        n = c64.read("codeN", 1)[0]
        got = "".join(roomcode.ALPHA[v] for v in c64.read("codeSym", n))
        check("the code as tools/roomcode.py makes it", got, code)
        mon.run(['screenshot "%s" 2' % os.path.join(shots, "ws_code_%s.png" % tag)])
        bad = code[:-1] + roomcode.ALPHA[(roomcode.ALPHA.index(code[-1]) + 1) % 32]
        c64.keys([CODE_KEYS[ch] for ch in bad] + [K_RETURN])
        time.sleep(0.5)
        nb = sym["bandCodeBad"]
        check("a wrong code is refused", (c64.read("mode", 1)[0], c64.read("msgP", 2)), (CODEM, [nb & 255, nb >> 8]))
        check("the room stays", c64.read("wsGoal", 80), ws)
        # another room: every kind of cell, two robots
        other = [3, 9, 8, 2, 2, 1, 1, 1] + [0] * 72
        for i, c in enumerate([1, 2, 4, 8, 6, 10, 1, 1, 2]):
            other[8 + 3 * 9 + i] = c
        other_code = roomcode.encode(other)
        c64.keys([K_DEL] * len(bad) + [CODE_KEYS[ch] for ch in other_code] + [K_RETURN])
        check("a right code: back to building", c64.wait("mode", WSHOP, 5), True)
        check("the code's room", c64.read("wsGoal", 80), roomcode.decode(other_code))
        mon.run(['screenshot "%s" 2' % os.path.join(shots, "ws_coded_%s.png" % tag)])
        c64.keys([K_STOP])
        check("RUN/STOP: the title", c64.wait("mode", TITLE, 5), True)
        try:
            mon.s.sendall(b"quit\n")
        except OSError:
            pass
        time.sleep(1)
    finally:
        kill_tree(vice.pid)
    print("wstest: %s" % ("OK" if not fails else "%d DIFFERENT" % len(fails)))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
