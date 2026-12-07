#!/usr/bin/env python3
"""gallery.py - a screenshot of every screen of Bytewerk in VICE, and one sheet of them all.

    python tools/gallery.py          # PAL:  build/shot/gal_*_pal.png and build/shot/gallery_pal.png
    python tools/gallery.py --ntsc

The title, the five help pages, every zone's card and a puzzle of it (its reference solution typed in), a robot
on its way, a solved puzzle, two robots, the workshop and the end. For looking at the graphics; it checks nothing.
"""
import argparse
import os
import subprocess
import sys
import time

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vmtest import LSUF, C64, Mon, PRG, ROOT, WATCHDOG, c64run, detached, free_port, kill_tree, symbols  # noqa: E402

K_F1, K_F3, K_F5, K_N, K_SPACE, K_STOP, K_C = 4, 5, 6, 39, 60, 63, 20
TITLE, EDIT, DONE, CARD, HELP, ENDM, WSHOP, CODEM = 6, 0, 4, 5, 7, 8, 9, 10
NLEVELS = 36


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
    subprocess.Popen([sys.executable, "-c", WATCHDOG, str(vice.pid), "400"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detached())
    names = []
    try:
        mon = Mon(port)
        mon.pokes = 0
        c = C64(mon, symbols())

        def shot(name, settle=0.6):
            time.sleep(settle)
            path = os.path.join(shots, "gal_%s_%s.png" % (name, tag))
            mon.run(['screenshot "%s" 2' % path])
            names.append((name, path))

        assert c.wait("mode", TITLE), "no title"
        c.write([("noSave", [1])])
        shot("title", 1.5)
        c.keys([K_F3])
        assert c.wait("mode", HELP)
        for p in range(5):                           # the help pages (NHELP)
            shot("help%d" % (p + 1))
            c.keys([K_SPACE])
        assert c.wait("mode", TITLE)
        for z, lvl in enumerate((0, 6, 12, 18, 24, 30)):
            c.write([("medal", [3] * lvl + [0] * (NLEVELS - lvl)), ("cardZone", [0xff]), ("noSave", [0]),
                     ("saveReq", [0])])
            c.keys([K_F1])
            assert c.wait("mode", CARD), "no card %d" % (z + 1)
            shot("card%d" % (z + 1))
            c.keys([K_SPACE])
            assert c.wait("mode", EDIT)
            c.command(2, lvl + 3 if z < 4 else lvl + 2)  # a puzzle of the zone, its solution typed in
            shot("zone%d" % (z + 1))
            c.keys([K_STOP])
            assert c.wait("mode", TITLE)
        c.command(2, 9)                                  # a robot on its way
        c.keys([K_F1])
        shot("running", 2.0)
        c.command(2, 15)                                 # solved
        c.keys([K_F3])
        assert c.wait("mode", DONE, 60)
        shot("solved")
        c.keys([K_STOP])
        assert c.wait("mode", TITLE)
        c.keys([K_F5])
        assert c.wait("mode", WSHOP)
        shot("workshop", 0.3)
        c.keys([K_C])
        assert c.wait("mode", CODEM)
        shot("room code", 0.3)
        c.keys([K_STOP])
        assert c.wait("mode", WSHOP)
        c.keys([K_STOP])
        assert c.wait("mode", TITLE)
        med = [3] * NLEVELS
        med[7], med[13], med[20], med[33] = 0, 2, 1, 2
        c.write([("medal", med), ("lvl", [NLEVELS - 1]), ("rstatus", [1]), ("mode", [DONE])])
        c.keys([K_N])
        assert c.wait("mode", ENDM)
        shot("end", 3.0)
        try:
            mon.s.sendall(b"quit\n")
        except OSError:
            pass
        time.sleep(1)
    finally:
        kill_tree(vice.pid)
    ims = [(n, Image.open(p).convert("RGB")) for n, p in names]
    w, h = ims[0][1].size
    cols = 4
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 12)), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    for i, (n, im) in enumerate(ims):
        x, y = i % cols * w, i // cols * (h + 12)
        sheet.paste(im, (x, y + 12))
        d.text((x + 4, y), n, fill=(220, 220, 220))
    out = os.path.join(shots, "gallery_%s.png" % tag)
    sheet.save(out)
    print("gallery: %d screens, %s" % (len(ims), out))


if __name__ == "__main__":
    main()
