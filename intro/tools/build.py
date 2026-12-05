#!/usr/bin/env python3
"""build.py - build the Bytewerk intro: tools/gfx.py + tools/music.py, syntax check, Kick Assembler
-> build/intro_en.prg (English) and build/intro_nl.prg (Dutch)

    python tools/build.py
    python tools/build.py --lang nl             # only the Dutch version
    python tools/build.py :START=4              # begin at scene 4 (tests); anything ':' goes to Kick Assembler
    python tools/build.py --out build/s4 :START=4 --no-check

Tools from the environment (as for Bytewerk and Duke64): JAVA_EXE (or java on the PATH), KICKASS_JAR,
CHECKER (optional: the Kick Assembler syntax checker).
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    args = sys.argv[1:]
    no_check = "--no-check" in args
    out = os.path.join(ROOT, "build")
    if "--out" in args:
        i = args.index("--out")
        out = os.path.abspath(args[i + 1])
        del args[i:i + 2]
    langs = ["en", "nl"]
    if "--lang" in args:
        i = args.index("--lang")
        langs = [args[i + 1].lower()]
        del args[i:i + 2]
    assert all(l in ("en", "nl") for l in langs), langs
    extra = [a for a in args if a.startswith(":")]
    for gen in ("gfx.py", "music.py"):
        if subprocess.run([sys.executable, os.path.join(ROOT, "tools", gen)]).returncode:
            sys.exit("[build] ERROR: tools/" + gen)
    src = os.path.join(ROOT, "src", "intro.asm")
    checker = os.environ.get("CHECKER")
    if checker and os.path.isfile(checker) and not no_check:
        if subprocess.run([sys.executable, checker, src]).returncode:
            sys.exit("[build] ERROR: the syntax checker found errors")
    java = os.environ.get("JAVA_EXE") or shutil.which("java")
    jar = os.environ.get("KICKASS_JAR")
    if not java or not jar:
        sys.exit("[build] ERROR: set JAVA_EXE and KICKASS_JAR")
    os.makedirs(out, exist_ok=True)
    for lang in langs:
        prg = os.path.join(out, "intro_%s.prg" % lang)
        r = subprocess.run([java, "-jar", jar, "-vicesymbols", "-showmem", "-o", prg, src, ":LANG=" + lang.upper()]
                           + extra, capture_output=True, text=True, errors="replace")
        log = r.stdout + r.stderr
        open(os.path.join(out, "kickass_%s.log" % lang), "w", encoding="utf-8").write(log)
        keep = [l for l in log.splitlines() if not l.strip().startswith("//") or "rror" in l]
        print("\n".join(keep[-40:]))
        if r.returncode:
            sys.exit("[build] ERROR: Kick Assembler failed (%s)" % os.path.join(out, "kickass_%s.log" % lang))
        print("[build] ->", prg)


if __name__ == "__main__":
    main()
