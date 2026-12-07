#!/usr/bin/env python3
"""build.py - build Bytewerk: tiles, levels, music, syntax check, Kick Assembler -> build/bytewerk.prg (+ .vs, .d64)

    python tools/build.py                               # both languages: build/ (English) and build/nl/ (Dutch)
    python tools/build.py --lang nl                     # one of them (tools/lang.py)
    python tools/build.py --out build/t :PAD=19        # everything else goes to Kick Assembler
    python tools/build.py --check-only | --no-check
    python tools/build.py --src bordertest              # step 0: src/bordertest.asm -> build/bordertest.prg

The game also goes onto build/bytewerk.d64 (with VICE's c1541, see make_d64).

Tools (environment, as in Duke64): JAVA_EXE, KICKASS_JAR, CHECKER.
"""
import glob
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, ".opencode", "skills", "c64-kickassembler")
HOME = os.path.expanduser("~")


def first_file(*paths):
    for p in paths:
        if p and os.path.isfile(p):
            return p
    return None


def works(java):
    try:
        return subprocess.run([java, "-version"], capture_output=True).returncode == 0
    except OSError:
        return False


def find_java():
    cands = [os.environ.get("JAVA_EXE"),
             "/opt/homebrew/opt/openjdk/bin/java",
             *sorted(glob.glob("/Library/Java/JavaVirtualMachines/*/Contents/Home/bin/java")),
             *([os.path.join(os.environ["JAVA_HOME"], "bin", "java")] if os.environ.get("JAVA_HOME") else []),
             shutil.which("java")]
    for c in cands:
        if c and os.path.isfile(c) and works(c):
            return c
    sys.exit("[build] FOUT: geen werkende Java. Installeer een JDK of zet JAVA_EXE=/pad/naar/java")


def main():
    args = sys.argv[1:]
    if "--lang" in args:
        i = args.index("--lang")
        langs = [args[i + 1]]
        del args[i:i + 2]
    else:
        langs = ["en", "nl"] if "--src" not in args and "--out" not in args else ["en"]
    for lang in langs:
        build(args, lang)


def build(args, lang):
    os.environ["BW_LANG"] = lang
    args = list(args)
    print("[build] language:", lang, flush=True)
    check_only = "--check-only" in args
    no_check = "--no-check" in args
    out = os.path.join(ROOT, "build") if lang == "en" else os.path.join(ROOT, "build", lang)
    if "--out" in args:
        i = args.index("--out")
        out = os.path.abspath(args[i + 1])
        del args[i:i + 2]
    name = "bytewerk"
    if "--src" in args:
        i = args.index("--src")
        name = args[i + 1]
        del args[i:i + 2]
    extra = [a for a in args if a not in ("--check-only", "--no-check")]
    src = os.path.join(ROOT, "src", name + ".asm")

    if name == "bytewerk":
        for gen in ("tiles.py", "font.py", "levels.py", "music.py", "texts.py"):
            if subprocess.run([sys.executable, os.path.join(ROOT, "tools", gen)]).returncode != 0:
                sys.exit("[build] FOUT: tools/%s faalde" % gen)

    checker = first_file(os.environ.get("CHECKER"), os.path.join(SKILL, "c64_ka_syntax_checker.py"),
                         os.path.join(HOME, "Development", "tools", "SKILLS", "c64-kickassembler",
                                      "c64_ka_syntax_checker.py"))
    if no_check:
        pass
    elif checker:
        print("[build] syntax-check", os.path.relpath(src, ROOT), flush=True)
        if subprocess.run([sys.executable, checker, src]).returncode != 0:
            sys.exit("[build] FOUT: de syntax checker vond ERRORs")
    else:
        print("[build] geen c64_ka_syntax_checker.py gevonden (CHECKER): check overgeslagen")
    if check_only:
        return

    java = find_java()
    jar = first_file(os.environ.get("KICKASS_JAR"), os.path.join(SKILL, "KickAss.jar"),
                     os.path.join(HOME, "Development", "tools", "KickAssembler", "KickAss.jar"))
    if not jar:
        sys.exit("[build] FOUT: KickAss.jar niet gevonden (zet KICKASS_JAR=/pad/naar/KickAss.jar)")
    os.makedirs(out, exist_ok=True)
    prg = os.path.join(out, name + ".prg")
    defs = ["-define", lang.upper()] if lang != "en" else []
    r = subprocess.run([java, "-jar", jar, "-vicesymbols", "-showmem", "-o", prg] + defs + [src] + extra,
                       capture_output=True, text=True, errors="replace")
    log = r.stdout + r.stderr
    open(os.path.join(out, "kickass.log"), "w", encoding="utf-8").write(log)
    for line in log.splitlines():
        s = line.strip()
        if s.startswith("//") and (set(s) <= {"/", "-"} or "Kick Assembler" in s or s == "//"):
            continue
        print(line)
    if r.returncode != 0:
        sys.exit("[build] FOUT: Kick Assembler faalde (zie hierboven, of %s)" % os.path.join(out, "kickass.log"))
    print("[build] ->", prg, flush=True)
    if name == "bytewerk" and "--out" not in sys.argv:
        make_d64(prg)


def make_d64(prg):
    """build/bytewerk.d64: the game as BYTEWERK (LOAD"*",8,1 or LOAD"BYTEWERK",8 and RUN); it saves its progress
    on the same disk as BYTEWERK.SAV. Needs VICE's c1541 (C1541, or on the PATH)."""
    c1541 = first_file(os.environ.get("C1541")) or shutil.which("c1541")
    if not c1541:
        print("[build] geen c1541 gevonden (C1541): geen .d64")
        return
    d64 = os.path.join(os.path.dirname(prg), "bytewerk.d64")
    r = subprocess.run([c1541, "-format", "bytewerk,bw", "d64", d64, "-write", prg, "bytewerk"],
                       capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        sys.exit("[build] FOUT: c1541 faalde: " + r.stdout + r.stderr)
    print("[build] ->", d64, flush=True)


if __name__ == "__main__":
    main()
