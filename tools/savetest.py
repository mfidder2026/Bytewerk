#!/usr/bin/env python3
"""savetest.py - does the progress survive on disk? Runs build/bytewerk.d64 (a copy) in VICE with a real 1541.

    python tools/savetest.py            # PAL;  --ntsc for NTSC

1. Starts the game from the disk, solves puzzle 1 with its reference solution (testCmd 2, then F3) and presses N:
   the game saves BYTEWERK.SAV (gold for puzzle 1). The same for puzzle 2: the file is replaced, not doubled.
2. Lists the disk (c1541): one BYTEWERK.SAV.
   Then the workshop (F5 on the title): G and W change its room, RUN/STOP saves it.
3. Starts the game again from the same disk: the medals, melodies and the workshop's room must be back; F1 on
   the title goes to puzzle 3 (after its zone's card), and N stops at puzzle 4 (one past the first unsolved one).
4. A save of version 1.0 ("BW1", medals only) still loads, with the workshop's first room.
5. A save of version 1.2 ("BW3": 32 medals, 32 melodies, the room) loads into the new layout ("BW4", room for 40).
Environment: VICE (x64sc), C1541, C64RUN_DIR; build first with tools/build.py.
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vmtest  # noqa: E402
from vshot import WATCHDOG, c64run, detached, free_port, kill_tree  # noqa: E402

ROOT = vmtest.ROOT
D64 = os.path.join(vmtest.BUILD, "bytewerk.d64")
TITLE_KEYS = {"en": "F1 PLAY", "nl": "F1 SPELEN"}[vmtest.LANG]     # on the title, row 18
K_N, K_F1, K_F3, K_F5, K_SPACE, K_STOP, K_G, K_W = 39, 4, 5, 6, 60, 63, 26, 9
TITLE, CARD, EDIT, WSHOP = 6, 5, 0, 9


def run_vice(d64, ntsc):
    port = free_port()
    vice = subprocess.Popen([c64run.VICE, "-default", "-ntsc" if ntsc else "-pal", "+sound", "-warp",
                             "-jamaction", "5", "-remotemonitor", "-remotemonitoraddress", f"ip4://127.0.0.1:{port}",
                             "-autostart", d64],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detached())
    subprocess.Popen([sys.executable, "-c", WATCHDOG, str(vice.pid), "300"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detached())
    mon = vmtest.Mon(port)
    mon.pokes = 0
    c64 = vmtest.C64(mon, vmtest.symbols())
    # the game runs once it shows its title (mode TITLE, the keys on row 18)
    end = time.time() + 120
    while time.time() < end:
        if c64.read("mode", 1) == [TITLE] and screen_has(c64, TITLE_KEYS):
            return vice, c64
        time.sleep(1)
    kill_tree(vice.pid)
    raise AssertionError("the game did not start from the disk")


def screen_has(c64, text):
    """text (letters, digits and spaces) on row 18"""
    row = c64.mon.run(["m 06d0 06f7"])
    want = " ".join("%02x" % (ord(ch) - 64 if "A" <= ch <= "Z" else ord(ch)) for ch in text)
    return want in " ".join(row.lower().split())


def quit_vice(vice, c64):
    try:
        c64.mon.s.sendall(b"quit\n")
    except OSError:
        pass
    time.sleep(2)
    kill_tree(vice.pid)


def solve_and_save(c64, n):
    c64.command(2, n)                            # the reference solution as the program (this sets noSave)
    c64.write([("noSave", [0])])                 # ... but this test wants the save
    c64.keys([K_F3])
    assert c64.wait("mode", 4, 60), "puzzle %d: not done" % (n + 1)
    assert c64.read("rstatus", 1) == [1], "puzzle %d: not solved" % (n + 1)
    assert c64.read("saveReq", 1) == [1], "puzzle %d: no save asked for" % (n + 1)
    c64.keys([K_N])                              # the next puzzle: saves first
    assert c64.wait("lvl", n + 1, 120), "puzzle %d: N did not go on (or the save hangs)" % (n + 1)
    assert c64.read("saveReq", 1) == [0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ntsc", action="store_true")
    ap.add_argument("--nl", action="store_true", help="the Dutch build")
    a = ap.parse_args()
    d64 = os.path.join(ROOT, "build", "savetest.d64")
    shutil.copy(D64, d64)
    ok = True

    vice, c64 = run_vice(d64, a.ntsc)
    try:
        if c64.read("medal", 2) != [0, 0]:
            print("FAIL: a new disk, but medals %s" % c64.read("medal", 2))
            ok = False
        for n in (0, 1):
            solve_and_save(c64, n)
        melodies = c64.read("melody", 32)
        print("solved puzzles 1 and 2, saved twice")
        if not any(melodies[:16]) or not any(melodies[16:]):
            print("FAIL: no melodies kept: %s" % melodies)
            ok = False
        first = c64.read("wsGoal", 80)            # the workshop's first room
        c64.keys([K_STOP])
        assert c64.wait("mode", TITLE), "RUN/STOP: no title"
        c64.keys([K_F5])
        assert c64.wait("mode", WSHOP), "F5: no workshop"
        c64.keys([K_G, K_W, K_STOP])              # blue crates; a wall under the cursor (4, 4); saved
        assert c64.wait("mode", TITLE, 120), "the workshop: RUN/STOP did not save and go back"
        room = c64.read("wsGoal", 80)
        print("the workshop's room changed and saved")
        if room[0] != 2 or room[8 + 4 * 9 + 4] != 1:
            print("FAIL: the workshop's room: %s" % room)
            ok = False
    finally:
        quit_vice(vice, c64)

    listing = subprocess.run([os.environ.get("C1541", "c1541"), "-attach", d64, "-list"],
                             capture_output=True, text=True, errors="replace").stdout
    files = [line for line in listing.splitlines() if '"bytewerk.sav"' in line.lower()]
    print("disk:", "; ".join(" ".join(f.split()) for f in files) or "no BYTEWERK.SAV")
    if len(files) != 1:
        ok = False

    vice, c64 = run_vice(d64, a.ntsc)
    try:
        got = c64.read("medal", 3)
        mark = bytes(c64.read("saveBuf", 3))
        print("loaded again: mark %r, medals of puzzles 1-3: %s" % (mark, got))
        if got != [3, 3, 0]:
            ok = False
        if c64.read("melody", 32) != melodies:
            print("FAIL: the melodies did not come back")
            ok = False
        if c64.read("wsGoal", 80) != room:
            print("FAIL: the workshop's room did not come back")
            ok = False
        # F1 on the title: the first unsolved puzzle (3), its zone's card, then the room
        c64.keys([K_F1])
        assert c64.wait("mode", CARD), "F1: no zone card"
        c64.keys([K_SPACE])
        assert c64.wait("mode", EDIT), "SPACE: not to the room"
        print("F1 on the title: puzzle %d" % (c64.read("lvl", 1)[0] + 1))
        # puzzle 4 is open now (one past the first unsolved), puzzle 5 not
        c64.keys([K_N, K_N, K_N, K_N])
        time.sleep(1)
        lvl = c64.read("lvl", 1)[0]
        print("N four times from there: puzzle %d" % (lvl + 1))
        if lvl != 3:
            ok = False
    finally:
        quit_vice(vice, c64)
    # a save of version 1.0 ("BW1", the medals only) still loads, and is saved as "BW4" from then on
    old = os.path.join(ROOT, "build", "savetest_bw1.d64")
    shutil.copy(D64, old)
    sav = os.path.join(ROOT, "build", "bytewerk_bw1.sav")
    base = vmtest.symbols()["saveBuf"]
    with open(sav, "wb") as f:
        f.write(bytes([base & 255, base >> 8, 2, 23, ord("1")] + [3, 2, 1] + [0] * 27))
    subprocess.run([os.environ.get("C1541", "c1541"), "-attach", old, "-write", sav, "bytewerk.sav"],
                   capture_output=True)
    vice, c64 = run_vice(old, a.ntsc)
    try:
        got = c64.read("medal", 4)
        mark = c64.read("saveBuf", 3)
        print("a 1.0 save: medals %s, mark now %s, the workshop's first room" % (got, mark))
        if got != [3, 2, 1, 0] or mark != [2, 23, 52] or any(c64.read("melody", 64)) or                 c64.read("wsGoal", 80) != first:
            ok = False
    finally:
        quit_vice(vice, c64)
    # a save of version 1.2 ("BW3"): its melodies and room move to their new places
    old = os.path.join(ROOT, "build", "savetest_bw3.d64")
    shutil.copy(D64, old)
    sav = os.path.join(ROOT, "build", "bytewerk_bw3.sav")
    medals = [3, 2, 1, 3] + [0] * 26 + [0, 0]
    mel = [(i * 7 + 1) & 255 for i in range(32 * 16)]
    ws = [3, 5, 2, 1, 2, 7, 6, 3] + [(i * 5) % 3 for i in range(72)]
    with open(sav, "wb") as f:
        f.write(bytes([base & 255, base >> 8, 2, 23, ord("3")] + medals + mel + ws))
    subprocess.run([os.environ.get("C1541", "c1541"), "-attach", old, "-write", sav, "bytewerk.sav"],
                   capture_output=True)
    vice, c64 = run_vice(old, a.ntsc)
    try:
        got = c64.read("medal", 40)
        mark = c64.read("saveBuf", 3)
        mel_got = c64.read("melody", 40 * 16)
        ws_got = c64.read("wsGoal", 80)
        good = (got == medals[:30] + [0] * 10 and mark == [2, 23, 52] and mel_got == mel + [0] * 128
                and ws_got == ws)
        print("a 1.2 save: medals %s, mark now %s, melodies %s, the room %s" % (
            got[:5], mark, "moved" if mel_got[:512] == mel else "WRONG", "moved" if ws_got == ws else "WRONG"))
        if not good:
            ok = False
    finally:
        quit_vice(vice, c64)
    print("savetest:", "OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
