#!/usr/bin/env python3
"""tune.py - find the delays of the LED band (side borders open) for PAL or NTSC.

    python tools/tune.py pal  --p 17-21 --d 56-120/4     # sweep: P (line loop) x D (start)
    python tools/tune.py ntsc --p 20 --d 84-94

For every pair it builds build/tune/<sys>_<D>_<P>/bordertest.prg (src/bordertest.asm) with :PPAL/:DPAL (or :PNTSC/:DNTSC),
runs it in VICE (tools/vshot.py --borders, 2 screenshots) and prints the rows whose side borders
are open. Four VICEs run at a time. A good pair opens every visible row of the band in both
screenshots; take a D in the middle of the working range (the double IRQ leaves 0-1 cycle jitter).
"""
import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rng(text):
    """"17-21", "56-120/4" or "20" -> list"""
    m = re.fullmatch(r"(\d+)(?:-(\d+))?(?:/(\d+))?", text)
    if not m:
        sys.exit("bad range: " + text)
    a = int(m.group(1))
    b = int(m.group(2) or a)
    step = int(m.group(3) or 1)
    return list(range(a, b + 1, step))


def one(system, d, p):
    tag = "PAL" if system == "pal" else "NTSC"
    out = os.path.join(ROOT, "build", "tune", f"{system}_{d}_{p}")
    b = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build.py"), "--no-check", "--src", "bordertest", "--out", out,
                        f":P{tag}={p}", f":D{tag}={d}"], capture_output=True, text=True)
    if b.returncode:
        return d, p, "build failed"
    cmd = [sys.executable, os.path.join(ROOT, "tools", "vshot.py"), os.path.join(out, "bordertest.prg"),
           "--borders", "--n", "2", "--wait", "2", "--name", f"tune_{system}_{d}_{p}"]
    if system == "ntsc":
        cmd.append("--ntsc")
    r = subprocess.run(cmd, capture_output=True, text=True)
    rows = [line.split("rows ", 1)[1] for line in r.stdout.splitlines() if "open rows" in line]
    return d, p, "  ".join(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("system", choices=["pal", "ntsc"])
    ap.add_argument("--p", required=True)
    ap.add_argument("--d", required=True)
    a = ap.parse_args()
    jobs = [(d, p) for p in rng(a.p) for d in rng(a.d)]
    with ThreadPoolExecutor(4) as ex:
        for d, p, res in ex.map(lambda j: one(a.system, *j), jobs):
            print(f"D={d:3d} P={p:2d}  {res}", flush=True)


if __name__ == "__main__":
    main()
