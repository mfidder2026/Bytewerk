#!/usr/bin/env python3
"""vshot.py - run a program in VICE and take screenshots; optionally measure the open borders.

    python tools/vshot.py build/bytewerk.prg                 # PAL, screenshot build/shot/pal_0.png
    python tools/vshot.py build/bytewerk.prg --ntsc --n 3    # NTSC, 3 screenshots
    python tools/vshot.py PRG --wait 4 --gap 0.7 --name t --borders
    python tools/vshot.py PRG --mon r --mon "m 0002 0020"    # monitor output with every screenshot

--borders prints, per screenshot, which rows show the border colour at the left and the right
edge (see borders()). Environment: VICE (x64sc), C64RUN_DIR (the folder with c64run.py).
VICE is closed at the end (its own process tree only), and by a watchdog after 120 s.
"""
import argparse
import os
import subprocess
import sys
import time

SKILL = os.environ.get("C64RUN_DIR", os.path.expanduser("~/Development/tools/SKILLS/c64-basic-v2"))
sys.path.insert(0, SKILL)
import c64run  # noqa: E402
from c64run import Monitor, free_port  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WATCHDOG = ("import os, signal, subprocess, sys, time\n"
            "time.sleep(float(sys.argv[2]))\n"
            "pid = int(sys.argv[1])\n"
            "if os.name == 'nt':\n"
            "    subprocess.run(['taskkill', '/F', '/T', '/PID', str(pid)], capture_output=True)\n"
            "else:\n"
            "    try: os.killpg(pid, signal.SIGKILL)\n"
            "    except OSError: pass\n")


def detached():
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def kill_tree(pid):
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
    else:
        import signal
        try:
            os.killpg(pid, signal.SIGKILL)
        except OSError:
            pass


def borders(png):
    """Rows of the screenshot whose left (x 0-23) or right (x 360-383) edge has the border colour.
    The border colour is read at the left edge of the middle row, where the border is always closed."""
    from PIL import Image
    im = Image.open(png).convert("RGB")
    w, h = im.size
    ref = im.getpixel((4, h // 2))
    rows = []
    for y in range(h):
        left = sum(im.getpixel((x, y)) == ref for x in range(0, 24))
        right = sum(im.getpixel((x, y)) == ref for x in range(w - 24, w))
        top = sum(im.getpixel((x, y)) == ref for x in range(40, w - 40))
        rows.append((left, right, top))
    return w, h, rows


def spans(flags):
    """[(start, end)] of the runs of True"""
    out, start = [], None
    for i, f in enumerate(flags + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append((start, i - 1))
            start = None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prg")
    ap.add_argument("--ntsc", action="store_true")
    ap.add_argument("--wait", type=float, default=3.0, help="seconds (warp) before the first screenshot")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--gap", type=float, default=0.5)
    ap.add_argument("--name", default=None)
    ap.add_argument("--borders", action="store_true")
    ap.add_argument("--nowarp", action="store_true", help="real time (--wait and --gap in real seconds)")
    ap.add_argument("--mon", action="append", default=[], help="monitor command, printed with each screenshot")
    a = ap.parse_args()

    out = os.path.join(ROOT, "build", "shot")
    os.makedirs(out, exist_ok=True)
    name = a.name or ("ntsc" if a.ntsc else "pal")
    port = free_port()
    log = open(os.path.join(out, "vice.log"), "w")
    vice = subprocess.Popen([c64run.VICE, "-default", "-ntsc" if a.ntsc else "-pal", "+sound", *([] if a.nowarp else ["-warp"]),
                             "-remotemonitor", "-remotemonitoraddress", f"ip4://127.0.0.1:{port}",
                             "-autostartprgmode", "1", "-autostart", os.path.abspath(a.prg)],
                            stdout=log, stderr=log, **detached())
    subprocess.Popen([sys.executable, "-c", WATCHDOG, str(vice.pid), "120"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detached())
    try:
        mon = Monitor(port)
        time.sleep(a.wait)
        for i in range(a.n):
            png = os.path.join(out, f"{name}_{i}.png")
            if os.path.exists(png):
                os.remove(png)
            mon.run([f'screenshot "{png}" 2'])
            for _ in range(50):
                if os.path.exists(png) and os.path.getsize(png) > 0:
                    break
                time.sleep(0.1)
            print("screenshot:", png)
            if a.mon:
                print(mon.run(a.mon))
            if a.borders:
                w, h, rows = borders(png)
                lopen = [r[0] < 4 for r in rows]
                ropen = [r[1] < 4 for r in rows]
                topen = [r[2] < 4 for r in rows]
                print(f"  {w}x{h}  left open rows {spans(lopen)}")
                print(f"  right open rows {spans(ropen)}")
                print(f"  rows without border colour in the middle {spans(topen)}")
            time.sleep(a.gap)
        try:
            mon.s.sendall(b"quit\n")
        except OSError:
            pass
        time.sleep(1)
    finally:
        kill_tree(vice.pid)


if __name__ == "__main__":
    main()
