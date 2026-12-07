#!/usr/bin/env python3
"""demotest.py - the demo on the title in VICE.

    python tools/demotest.py          # PAL
    python tools/demotest.py --ntsc

Twice in one VICE: first with the test tools' switch (NODEMO, $cffe) the title must stay the title; then without it
the demo must start by itself, run a puzzle to SOLVED with its reference solution, keep no medal and no melody,
show a second puzzle and go back to the title. Then it starts once more and a key must stop it at once.
Screenshots: build/shot/demo_*.png.
"""
import argparse
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vmtest import LSUF, C64, Mon, PRG, ROOT, WATCHDOG, c64run, detached, free_port, kill_tree, symbols  # noqa: E402

K_SPACE = 60
EDIT, RUN, DONE, TITLE = 0, 1, 4, 6
SOLVED = 1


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
        print("%-48s %s" % (what, "ok" if ok else "WRONG: %r, not %r" % (got, want)))
        if not ok:
            fails.append(what)

    try:
        mon = Mon(port)
        mon.pokes = 0
        c = C64(mon, symbols())                  # the switch: no demo
        assert c.wait("mode", TITLE), "no title"
        t0 = time.time()                         # long enough for several DEMOWAITs in warp
        while time.time() - t0 < 8:
            if c.read("demo", 1)[0]:
                break
            time.sleep(0.5)
        check("the switch: no demo", (c.read("demo", 1)[0], c.read("mode", 1)[0]), (0, TITLE))

        medals = c.read("medal", 30)
        melody = c.read("melody", 64)
        mon.run(["> cffe 00 00"])                # now the demo may come
        check("the demo starts by itself", c.wait("demo", 1, 60), True)
        first = c.read("lvl", 1)[0]
        check("its first puzzle is open to show", first < 3 or medals[first] > 0, True)
        check("it runs", c.read("mode", 1)[0] in (RUN, DONE), True)
        time.sleep(0.3)
        mon.run(['screenshot "%s" 2' % os.path.join(shots, "demo_run_%s.png" % tag)])
        check("the puzzle is solved", c.wait("mode", DONE, 60), True)
        check("... SOLVED", c.read("rstatus", 1)[0], SOLVED)
        check("a second puzzle", c.wait("mode", RUN, 60) and c.read("lvl", 1)[0] != first, True)
        check("then the title again", c.wait("mode", TITLE, 120), True)
        check("... the demo is over", c.read("demo", 1)[0], 0)
        check("no medal kept", c.read("medal", 30), medals)
        check("no melody kept", c.read("melody", 64), melody)
        check("no save asked", c.read("saveReq", 1)[0], 0)

        check("the demo comes again", c.wait("demo", 1, 60), True)
        c.keys([K_SPACE])
        check("a key: back to the title", c.wait("mode", TITLE, 5), True)
        check("... the demo is over", c.read("demo", 1)[0], 0)
        check("... the key did not also start a game", c.read("mode", 1)[0], TITLE)
        try:
            mon.s.sendall(b"quit\n")
        except OSError:
            pass
        time.sleep(1)
    finally:
        kill_tree(vice.pid)
    if fails:
        print("demotest: %d WRONG" % len(fails))
        sys.exit(1)
    print("demotest: OK")


if __name__ == "__main__":
    main()
