#!/usr/bin/env python3
"""vmtest.py - do the C64 and the Python reference VM (tools/vm.py) agree? Runs build/bytewerk.prg in VICE.

    python tools/vmtest.py                  # every puzzle: its solution, fixed and random programs, the editor
    python tools/vmtest.py --random 40      # random programs per puzzle (default 25)
    python tools/vmtest.py --ntsc --shots   # NTSC; a screenshot after each puzzle's solution (build/shot/vm_N.png)

Through the monitor it writes testLvl and prog and sets testCmd (see testHook in src/bytewerk.asm), waits for
testDone, then compares status, steps, position, direction, hold, a, pc and every crate with the Python VM.
The editor test types programs with keys (keyQ) and checks the program bytes and the run.
Environment: VICE (x64sc), C64RUN_DIR (the folder with c64run.py); build first with tools/build.py.
"""
import argparse
import os
import random
import re
import socket
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import levels  # noqa: E402
import vm  # noqa: E402
from vshot import WATCHDOG, c64run, detached, free_port, kill_tree, Monitor  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import lang  # noqa: E402
# the language: --nl on any test's command line takes the Dutch build (build/nl/) and its keys (tools/lang.py)
LANG = "nl" if "--nl" in sys.argv else "en"
os.environ["BW_LANG"] = LANG
LSUF = "" if LANG == "en" else "_" + LANG           # for screenshot names
BUILD = lang.build_dir(LANG)
PRG = os.path.join(BUILD, "bytewerk.prg")
VS = os.path.join(BUILD, "bytewerk.vs")

# key codes (src/bytewerk.asm): CIA row * 8 + column
KEYS = lang.KEYS[LANG]
K_DEL, K_RIGHT, K_DOWN, K_F3, K_PLUS, K_MINUS, SHIFT = 0, 2, 7, 5, 40, 43, 0x80
K_N = 39
DEF_ARG = {6: 2, 7: 2, 8: 0, 9: 1, 10: 1, 13: 0}


class Mon(Monitor):
    """VICE sometimes holds an answer back until more input arrives: after a few seconds without it, send
    "r" (registers: harmless, and it ends with a prompt too), then read on."""
    def _say(self, command, marker):
        self.s.sendall((command + "\n").encode())
        for wait in (5, 5, 20):
            end = time.time() + wait
            while not marker.search(self.buf) and time.time() < end:
                try:
                    chunk = self.s.recv(65536)
                    if not chunk:
                        break
                    self.buf += chunk
                except socket.timeout:
                    pass
            if marker.search(self.buf):
                break
            self.pokes += 1
            self.s.sendall(b"r\n")
        m = marker.search(self.buf)
        if not m:
            data, self.buf = self.buf, b""
        else:
            data, self.buf = self.buf[:m.start()], self.buf[m.end():]
        return re.split(rb">C:ff[0-9a-f]{2} [^\n]*\n\(C:\$[0-9a-f]{4}\) ", data)[-1].decode("latin-1")


def symbols():
    s = {}
    for line in open(VS):
        p = line.split()
        if len(p) == 3 and p[0] == "al":
            s[p[2].lstrip(".")] = int(p[1][2:], 16)
    return s


class C64:
    def __init__(self, mon, sym, demo=False):
        self.mon, self.sym = mon, sym
        if not demo:                             # no demo on the title (src/bytewerk.asm, NODEMO): RAM the game
            self.mon.run(["> cffe 5a a5"])        # does not load, so it can be written before the game runs

    def read(self, name, n, off=0):
        a = self.sym[name] + off
        for _ in range(6):
            out = self.mon.run(["m %04x %04x" % (a, a + n - 1)])
            data = []
            for line in out.splitlines():
                if line.startswith(">C:%04x" % a) or (data and re.match(r">C:[0-9a-f]{4}", line)):
                    data += [int(t, 16) for t in line[9:59].split()][:n - len(data)]
            if len(data) == n:
                return data
            self.drain()                         # an answer out of step (after a poke): forget it, ask again
        raise AssertionError((name, out))

    def drain(self):
        time.sleep(0.5)
        try:
            while self.mon.s.recv(65536):
                pass
        except OSError:
            pass
        self.mon.buf = b""

    def write(self, cmds):
        """cmds: (name, bytes) - all written while the C64 is stopped"""
        self.mon.run(["> %04x %s" % (self.sym[k], " ".join("%02x" % b for b in v)) for k, v in cmds])

    def wait(self, name, value, secs=30):
        end = time.time() + secs
        while time.time() < end:
            if self.read(name, 1)[0] == value:
                return True
            time.sleep(0.05)
        return False

    def command(self, cmd, lvl, progs=None):
        cmds = [("testDone", [0]), ("testLvl", [lvl])]
        if progs is not None:
            progs = list(progs) + [[]] * (2 - len(progs))
            cmds += [("prog", prog_bytes(progs[0])), ("progAlt", prog_bytes(progs[1])), ("edBot", [0])]
        self.write(cmds)
        self.write([("testCmd", [cmd])])
        assert self.wait("testDone", 1), "no testDone"

    def state(self):
        """rstatus, rsteps, rcur, then per robot (A, B): botPos, botDir, botHold, botA, botPc; botRet (src/bytewerk.asm)"""
        r = self.read("rstatus", 14)
        ret = self.read("botRet", 2)
        s = {"status": r[0], "steps": r[1] + 256 * r[2], "cur": r[3], "items": self.read("items", 160)}
        for k in range(2):
            pos, d, hold, a, pc = r[4 + k], r[6 + k], r[8 + k], r[10 + k], r[12 + k]
            s.update({"x" + "AB"[k]: pos & 15, "y" + "AB"[k]: pos >> 4, "dir" + "AB"[k]: d, "hold" + "AB"[k]: hold,
                      "a" + "AB"[k]: a, "pc" + "AB"[k]: pc, "ret" + "AB"[k]: ret[k]})
        return s

    def keys(self, codes):
        for i in range(0, len(codes), 16):
            part = codes[i:i + 16]
            self.write([("keyQ", part), ("keyN", [len(part)])])
            assert self.wait("keyN", 0), "the keys were not read"


def prog_bytes(prog):
    b = [x for p in prog for x in p][:32]
    return b + [0] * (34 - len(b))


def random_prog(rng):
    prog = []
    for _ in range(rng.randint(1, 16)):
        op = rng.randint(1, len(vm.OPS) - 1)
        arg = {6: rng.randint(0, 6), 7: rng.randint(0, 6), 8: rng.randint(0, 15), 9: rng.randint(1, 9),
               10: rng.randint(1, 9), 13: rng.randint(0, 15)}.get(op, 0)
        prog.append((op, arg))
    if rng.random() < 0.2:                       # lines after an END: both must ignore them
        prog += [(0, 0), (rng.randint(1, len(vm.OPS) - 1), 0)]
    return prog


def fixed_progs():
    p = vm.parse_line
    return [
        [],                                                  # empty: fails at once
        [p("MOVE")],                                         # ends: fails
        [p("TURN L"), p("JUMP 1")],                          # runs in a circle: too long
        [p("ADD 9"), p("SUB 4"), p("IF ZERO"), p("WAIT"), p("JUMP 1")],
        [p("SUB 1"), p("IF ZERO"), p("JUMP 5"), p("JUMP 1"), p("MOVE")],   # a counts to 0 after 256
        [p("IF SEE WALL"), p("TURN R"), p("MOVE"), p("GRAB"), p("DROP"), p("IF HOLD EMPTY"), p("JUMP 1")],
        [p("IF HOLD CRATE"), p("JUMP 16"), p("GRAB"), p("JUMP 1")],          # JUMP past the end
        [p("IF SEE EMPTY"), p("MOVE"), p("IF SEE LIFT"), p("DROP"), p("GRAB"), p("TURN R"), p("JUMP 1")],
        [p("BACK"), p("MOVE")],                                  # BACK before any CALL: line 1 again
        [p("CALL 4"), p("TURN R"), p("JUMP 1"), p("MOVE"), p("GRAB"), p("BACK")],
        [p("CALL 3"), p("JUMP 1"), p("CALL 5"), p("BACK"), p("TURN L"), p("BACK")],   # a CALL in a called piece
        [p("ADD 3"), p("CALL 5"), p("IF ZERO"), p("JUMP 9"), p("MOVE"), p("SUB 1"), p("BACK"), p("JUMP 2"),
         p("CALL 16")],                                       # CALL past the end
    ]


def key_codes(prog):
    """the keys that type prog into an empty program (+ moves the argument of the line just typed)"""
    codes = []
    for op, arg in prog:
        codes.append(KEYS[vm.OPS[op]])
        d = arg - DEF_ARG.get(op, 0)
        codes += [K_PLUS] * d if d > 0 else [K_MINUS] * -d
    return codes


def compare(c64, lv, n, progs, label):
    m = vm.VM(lv, progs)
    m.run()
    want = m.state()
    c64.command(1, n, progs)
    got = c64.state()
    bad = [k for k in want if want[k] != got[k]]
    if bad:
        print("DIFFERENT %s %s: %s" % (lv["file"], label, ", ".join(
            "%s C64 %s Python %s" % (k, got[k] if k != "items" else "...", want[k] if k != "items" else "...")
            for k in bad)))
        for k, prog in enumerate(progs):
            print("    program %s:" % "AB"[k], "; ".join(vm.line_text(*p) for p in prog))
        return False
    return True


def editor_test(c64, lvs):
    ok = True
    for n, lv in enumerate(lvs):
        c64.command(3, n)
        progs = lv["progs"]
        allowed = levels.ZONES[lv["zone"] - 1][1]
        # the keys of the instructions this zone has not: nothing happens
        codes = [KEYS[vm.OPS[op]] for op in range(1, len(vm.OPS)) if op not in allowed]
        for k, prog in enumerate(progs):
            if k:
                codes.append(K_RIGHT)                # the other robot's program
            # the solution with a detour: MOVE typed and deleted at the end, MOVE inserted on top and deleted
            # (a full program of 16 lines refuses the MOVE: no detour then)
            codes += key_codes(prog)
            if len(prog) < 16:
                codes += [KEYS["MOVE"], K_DEL] + [K_DOWN | SHIFT] * 16 + [KEYS["MOVE"], K_DOWN | SHIFT, K_DEL]
        c64.keys(codes)
        got = [c64.read("prog", 34), c64.read("progAlt", 34)]
        want = [prog_bytes(progs[0]), prog_bytes([])] if len(progs) == 1 else [prog_bytes(progs[1]),
                                                                                prog_bytes(progs[0])]
        if got != want:
            print("EDITOR %s: typed %s, want %s" % (lv["file"], got, want))
            ok = False
            continue
        c64.keys([K_F3])
        if not c64.wait("mode", 4) or c64.read("rstatus", 1)[0] != vm.SOLVED:
            print("EDITOR %s: the typed solution did not solve the puzzle" % lv["file"])
            ok = False
            continue
        # the music: the melody the C64 keeps (one sound per step) and the zone's section
        m = vm.VM(lv, progs)
        m.run()
        want = m.sounds[:32]
        n_got = c64.read("layerN", 1)[0]
        got = c64.read("layer", n_got) if n_got else []
        if got != want:
            print("SOUNDS %s: C64 %s, Python %s" % (lv["file"], [vm.SOUNDS[s] for s in got],
                                                   [vm.SOUNDS[s] for s in want]))
            ok = False
        # the melody kept for the end (2 sounds per byte; a shorter melody repeats)
        seq = [want[i % len(want)] for i in range(32)] if want else [0] * 32
        packed = [seq[2 * i] << 4 | seq[2 * i + 1] for i in range(16)]
        if c64.read("melody", 16, 16 * n) != packed:
            print("MELODY %s: C64 %s, want %s" % (lv["file"], c64.read("melody", 16, 16 * n), packed))
            ok = False
        # the zone's music grows with the puzzles solved in the zone; the reference solution is gold
        z = lv["zone"] - 1
        k = sum(1 for o in lvs[:n + 1] if o["zone"] == lv["zone"])
        sect = c64.read("curSect", 1)[0]
        if sect != z * 3 + (1 if k < 3 else 2):
            print("MUSIC %s: zone %d, %d solved there: section %d" % (lv["file"], z + 1, k, sect))
            ok = False
        medal = c64.read("medal", 1, n)[0]
        if medal != 3:
            print("MEDAL %s: %d, want 3 (gold)" % (lv["file"], medal))
            ok = False
    # N after the last puzzle: the end, where the robot plays the solutions zone by zone
    c64.write([("sfxI", [0xff])])
    c64.keys([K_N])
    if not c64.wait("mode", 8):
        print("END: N after the last puzzle did not show the end")
        return False
    # lvZone is still 5 (the last puzzle's zone) when the end starts: first zone 1's turn, then zone 6's
    last = len(levels.ZONES) - 1
    if not c64.wait("lvZone", 0, 60) or not c64.wait("lvZone", last, 150) or c64.read("sfxI", 1)[0] == 0xff:
        print("END: the robot did not play the solutions (zone %d)" % c64.read("lvZone", 1)[0])
        ok = False
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--random", type=int, default=25)
    ap.add_argument("--seed", type=int, default=64)
    ap.add_argument("--ntsc", action="store_true")
    ap.add_argument("--nl", action="store_true", help="the Dutch build")
    ap.add_argument("--shots", action="store_true")
    ap.add_argument("--verbose", action="store_true", help="print every program before it runs")
    a = ap.parse_args()
    lvs = levels.all_levels()
    for lv in lvs:
        levels.check(lv)
    sym = symbols()
    rng = random.Random(a.seed)
    shots = os.path.join(ROOT, "build", "shot")
    os.makedirs(shots, exist_ok=True)

    port = free_port()
    vice = subprocess.Popen([c64run.VICE, "-default", "-ntsc" if a.ntsc else "-pal", "+sound", "-warp",
                             "-jamaction", "5",                  # a CPU jam ends VICE (and the test)
                             "-drive8type", "0",                 # no drive: loading the progress fails at once
                             "-remotemonitor", "-remotemonitoraddress", f"ip4://127.0.0.1:{port}",
                             "-autostartprgmode", "1", "-autostart", PRG],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detached())
    subprocess.Popen([sys.executable, "-c", WATCHDOG, str(vice.pid), "900"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detached())
    runs = fails = 0
    try:
        mon = Mon(port)
        mon.pokes = 0
        c64 = C64(mon, sym)
        time.sleep(3)
        for n, lv in enumerate(lvs):
            two = len(lv["robots"]) == 2
            progs = [("solution", lv["progs"])]
            progs += [("fixed %d" % i, [p, fixed_progs()[-1 - i]] if two else [p]) for i, p in enumerate(fixed_progs())]
            progs += [("random %d" % i, [random_prog(rng) for _ in range(1 + two)]) for i in range(a.random)]
            ok = 0
            for label, prog in progs:
                if a.verbose:
                    print(" ", label, " | ".join("; ".join(vm.line_text(*p) for p in q) for q in prog), flush=True)
                runs += 1
                if compare(c64, lv, n, prog, label):
                    ok += 1
                else:
                    fails += 1
                if label == "solution" and a.shots:
                    png = os.path.join(shots, "vm_%d.png" % n)
                    c64.mon.run(['screenshot "%s" 2' % png])
            print("%-28s %3d of %3d programs agree" % (lv["file"], ok, len(progs)))
        if editor_test(c64, lvs):
            print("editor: %d solutions typed with keys, all solved (gold); their melodies and the music agree; the end plays them" % len(lvs))
        else:
            fails += 1
        if mon.pokes:
            print("(the monitor was stuck %d times and went on after a poke)" % mon.pokes)
        try:
            c64.mon.s.sendall(b"quit\n")
        except OSError:
            pass
        time.sleep(1)
    finally:
        kill_tree(vice.pid)
    print("vmtest: %d runs, %s" % (runs, "all agree" if not fails else "%d DIFFERENT" % fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
