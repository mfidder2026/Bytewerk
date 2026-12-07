#!/usr/bin/env python3
"""joytest.py - the joystick (port 2) in VICE.

    python tools/joytest.py          # PAL
    python tools/joytest.py --ntsc
    python tools/joytest.py --nl     # the Dutch build

VICE's monitor cannot move a joystick, so the test writes the game's own test joystick (joyFake for joyFakeN
frames, src/bytewerk.asm joyTick) and the game reads that instead of $dc00. It plays from the title with the stick
alone: FIRE on the title and the card, a program built with left and right (the first puzzle's solution), FIRE to
run it, FIRE when it is solved (the next puzzle); then FIRE with up / down for an argument, FIRE with left to delete,
FIRE to stop a run, zone 6's instructions (CALL, BACK), a tip with UP after a failed run, and the workshop's
cursor. Screenshots: build/shot/joy_*.png.
"""
import argparse
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vmtest import LSUF, C64, Mon, PRG, ROOT, WATCHDOG, c64run, detached, free_port, kill_tree, symbols  # noqa: E402

UP, DOWN, LEFT, RIGHT, FIRE = 1, 2, 4, 8, 16
K_HOME, K_STOP, K_F5, SHIFT = 51, 63, 6, 0x80
EDIT, RUN, DONE, CARD, TITLE, WSHOP = 0, 1, 4, 5, 6, 9
SOLVED, FAILED = 1, 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ntsc", action="store_true")
    ap.add_argument("--nl", action="store_true", help="the Dutch build")
    a = ap.parse_args()
    tag = ("ntsc" if a.ntsc else "pal") + LSUF
    shots = os.path.join(ROOT, "build", "shot")
    os.makedirs(shots, exist_ok=True)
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
        ok = got == want
        print("%-52s %s" % (what, "ok" if ok else "WRONG: %r, not %r" % (got, want)))
        if not ok:
            fails.append(what)

    try:
        mon = Mon(port)
        mon.pokes = 0
        sym = symbols()
        c = C64(mon, sym)

        def frames(n):
            t = c.read("tick", 1)[0]
            end = time.time() + 10
            while (c.read("tick", 1)[0] - t) & 255 < n and time.time() < end:
                time.sleep(0.02)

        def joy(*moves):
            """each move: the stick held for 2 frames, then let go for 2 (a release counts there)"""
            for m in moves:
                c.write([("joyFake", [m]), ("joyFakeN", [2])])
                assert c.wait("joyFakeN", 0, 10), "the joystick was not read"
                frames(3)

        def prog(n):
            return c.read("prog", 2 * n)

        assert c.wait("mode", TITLE), "no title"
        c.write([("noSave", [0]), ("cardZone", [0xff])])
        joy(FIRE)
        check("title: FIRE plays (the zone's card)", c.wait("mode", CARD, 5), True)
        c.write([("noSave", [1])])                          # (no saving: no disk drive here)
        joy(FIRE)
        check("card: FIRE goes on to the room", c.wait("mode", EDIT, 5), True)
        check("... the first puzzle", c.read("lvl", 1)[0], 0)

        # the first puzzle's solution with the stick alone: GRAB, MOVE x 4, DROP
        joy(RIGHT)
        check("RIGHT on the empty line: a new MOVE", (prog(1), c.read("progN", 1)[0]), ([1, 0], 1))
        joy(UP, RIGHT, RIGHT, RIGHT)
        check("UP, RIGHT x 3: MOVE becomes GRAB", prog(1), [4, 0])
        joy(LEFT)
        check("LEFT: TURN R, the one before", prog(1), [3, 0])
        joy(RIGHT, DOWN, RIGHT, RIGHT, RIGHT, RIGHT, LEFT)
        check("then MOVE x 4 and LEFT: DROP (the zone's last)", prog(6), [4, 0, 1, 0, 1, 0, 1, 0, 1, 0, 5, 0])
        mon.run(['screenshot "%s" 2' % os.path.join(shots, "joy_prog_%s.png" % tag)])
        joy(FIRE)
        check("FIRE runs it", c.read("mode", 1)[0] in (RUN, DONE), True)
        check("... solved", c.wait("mode", DONE, 30) and c.read("rstatus", 1)[0], SOLVED)
        joy(FIRE)
        check("solved, FIRE: the next puzzle", (c.wait("lvl", 1, 5), c.read("mode", 1)[0]), (True, EDIT))

        # an argument, a deleted line, a run stopped: puzzle 7 (zone 2: JUMP), an empty program
        c.command(3, 6)
        joy(RIGHT, UP, LEFT)
        check("MOVE, then LEFT: JUMP (zone 2's last)", prog(1), [8, 0])
        joy(FIRE | UP, FIRE | UP)
        check("FIRE + UP twice: the argument 2", prog(1), [8, 2])
        joy(FIRE | DOWN)
        check("FIRE + DOWN: 1", prog(1), [8, 1])
        check("... and FIRE with a direction did not run it", c.read("mode", 1)[0], EDIT)
        joy(FIRE | DOWN, DOWN, RIGHT)
        check("a JUMP 1 loop and a MOVE after it", (prog(2), c.read("progN", 1)[0]), ([8, 0, 1, 0], 2))
        joy(FIRE | LEFT)
        check("FIRE + LEFT deletes the line", c.read("progN", 1)[0], 1)
        joy(FIRE)
        check("FIRE: it runs (a loop)", c.wait("mode", RUN, 5), True)
        frames(20)
        joy(FIRE)
        check("FIRE while it runs: back to the program", c.wait("mode", EDIT, 5), True)
        c.keys([K_HOME | SHIFT])

        # zone 6: LEFT on the empty line gives its last instruction (BACK), then CALL
        c.command(3, 30)
        joy(LEFT)
        check("zone 6: LEFT on the empty line: BACK", prog(1), [14, 0])
        joy(UP, LEFT)
        check("... UP, LEFT: it becomes CALL", (prog(1), c.read("progN", 1)[0]), ([13, 0], 1))
        c.keys([K_HOME | SHIFT])

        # a tip: UP after a failed run, the first one, then the second
        c.command(3, 0)
        joy(RIGHT, FIRE)
        check("MOVE alone: not solved", c.wait("mode", DONE, 30) and c.read("rstatus", 1)[0], FAILED)
        for k in range(2):
            joy(UP)
            h = sym["hint0_%d" % k]
            check("UP after the run: tip %d in the band" % (k + 1), c.read("msgP", 2), [h & 255, h >> 8])
        mon.run(['screenshot "%s" 2' % os.path.join(shots, "joy_tip_%s.png" % tag)])

        # the workshop: the stick moves the cell
        c.keys([K_STOP])
        assert c.wait("mode", TITLE, 5), "RUN/STOP: no title"
        c.keys([K_F5])
        assert c.wait("mode", WSHOP, 5), "F5: no workshop"
        x, y = c.read("wsCX", 1)[0], c.read("wsCY", 1)[0]
        joy(RIGHT, DOWN, DOWN)
        check("workshop: RIGHT, DOWN x 2 move the cell", (c.read("wsCX", 1)[0], c.read("wsCY", 1)[0]),
              (x + 1, y + 2))
        joy(LEFT, UP)
        check("... LEFT, UP back", (c.read("wsCX", 1)[0], c.read("wsCY", 1)[0]), (x, y + 1))
        joy(FIRE)
        check("... FIRE tests the room", c.wait("mode", EDIT, 5), True)
        try:
            mon.s.sendall(b"quit\n")
        except OSError:
            pass
        time.sleep(1)
    finally:
        kill_tree(vice.pid)
    if fails:
        print("joytest: %d WRONG" % len(fails))
        sys.exit(1)
    print("joytest: OK")


if __name__ == "__main__":
    main()
