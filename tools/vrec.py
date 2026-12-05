#!/usr/bin/env python3
"""vrec.py - record the sound of a program in VICE to a WAV file (real time), then print a short analysis.

    python tools/vrec.py intro/build/intro_en.prg --secs 75 --out build/intro_en.wav
    python tools/vrec.py PRG --ntsc --secs 20
    python tools/vrec.py build/bytewerk.prg --secs 20 --at "2:> {testCmd} 02" --at "3:> {keyQ} 04" --at "3:> {keyN} 01"

VICE writes the WAV file only when it quits normally, so it is closed through the monitor. The analysis prints
the loudness per second and the strongest pitches per few seconds (numpy needed).
--at "T:command" sends a monitor command T seconds after the start; {name} is a label of the program's .vs file.
Environment: VICE (x64sc), C64RUN_DIR (the folder with c64run.py).
"""
import argparse
import os
import subprocess
import sys
import time
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vshot import WATCHDOG, c64run, detached, free_port, kill_tree, Monitor  # noqa: E402

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def analyse(path, step=5.0):
    import numpy as np
    w = wave.open(path)
    rate, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
    data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(float)
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    secs = len(data) / rate
    print("%.1f s, %d Hz" % (secs, rate))
    rms = [np.sqrt(np.mean(data[int(i * rate):int((i + 1) * rate)] ** 2)) for i in range(int(secs))]
    print("loudness per second:", " ".join("%d" % (r / 100) for r in rms))
    t = 0.0
    while t + step <= secs:
        seg = data[int(t * rate):int((t + step) * rate)]
        spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        freqs = np.fft.rfftfreq(len(seg), 1 / rate)
        chroma = np.zeros(12)
        for f, a in zip(freqs, spec):
            if 60 < f < 2500:
                m = 69 + 12 * np.log2(f / 440.0)
                chroma[int(round(m)) % 12] += a
        top = np.argsort(chroma)[::-1][:4]
        print("%5.1f-%5.1f s  strongest pitch classes: %s" % (t, t + step, " ".join(NOTES[i] for i in top)))
        t += step


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prg")
    ap.add_argument("--secs", type=float, default=30)
    ap.add_argument("--out", default=None)
    ap.add_argument("--ntsc", action="store_true")
    ap.add_argument("--no-analysis", action="store_true")
    ap.add_argument("--at", action="append", default=[], help='"seconds:monitor command" ({label} from the .vs file)')
    a = ap.parse_args()
    out = os.path.abspath(a.out or os.path.splitext(a.prg)[0] + ".wav")
    if os.path.exists(out):
        os.remove(out)
    port = free_port()
    vice = subprocess.Popen([c64run.VICE, "-default", "-ntsc" if a.ntsc else "-pal", "-sound", "-sounddev", "wav",
                             "-soundarg", out, "-soundrate", "22050",
                             "-remotemonitor", "-remotemonitoraddress", f"ip4://127.0.0.1:{port}",
                             "-autostartprgmode", "1", "-autostart", os.path.abspath(a.prg)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detached())
    subprocess.Popen([sys.executable, "-c", WATCHDOG, str(vice.pid), str(a.secs + 60)],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detached())
    try:
        mon = Monitor(port)
        t0 = time.time()
        sym = {}
        vs = os.path.splitext(a.prg)[0] + ".vs"
        if os.path.exists(vs):
            for line in open(vs):
                p = line.split()
                if len(p) == 3 and p[0] == "al":
                    sym[p[2].lstrip(".")] = p[1][2:]
        for t, cmd in sorted((float(x.split(":", 1)[0]), x.split(":", 1)[1].format(**sym)) for x in a.at):
            time.sleep(max(0.0, t - (time.time() - t0)))
            res = mon.run([cmd]).strip()
            if res:
                print("%5.1f s  %s" % (t, res))
        time.sleep(max(0.0, a.secs - (time.time() - t0)))
        try:
            mon.s.sendall(b"quit\n")
        except OSError:
            pass
        for _ in range(100):
            if vice.poll() is not None:
                break
            time.sleep(0.1)
    finally:
        kill_tree(vice.pid)
    print("wav:", out, os.path.getsize(out) if os.path.exists(out) else "missing")
    if not a.no_analysis and os.path.exists(out) and os.path.getsize(out) > 1000:
        analyse(out)


if __name__ == "__main__":
    main()
