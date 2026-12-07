"""lang.py - the language of a build: English (en, the default) or Dutch (nl).

The build sets BW_LANG for the generators (tools/build.py --lang nl); the tests take --nl. Everything that depends
on the language and that Python needs lives here: where the build goes, and the keys that type an instruction.
The texts themselves are in tools/texts.py (the screens), levels/*.txt (name nl:, task nl:), tools/levels.py (the
zones) and src/lang_en.asm / src/lang_nl.asm (the rest).
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ("en", "nl")


def current():
    lang = os.environ.get("BW_LANG", "en")
    assert lang in LANGS, lang
    return lang


def build_dir(lang=None):
    """build/ for English, build/nl/ for Dutch"""
    lang = lang or current()
    return os.path.join(ROOT, "build") if lang == "en" else os.path.join(ROOT, "build", lang)


# the key (CIA 1: row * 8 + column) that types each instruction; the same table is in src/lang_*.asm (km)
KEYS = {
    "en": {"MOVE": 36, "TURN L": 42, "TURN R": 17, "GRAB": 26, "DROP": 18, "IF SEE": 13, "IF HOLD": 29,
           "JUMP": 34, "ADD": 10, "SUB": 30, "IF ZERO": 12, "WAIT": 9, "CALL": 20, "BACK": 28},
    #     M          L             R             G           D           S             H
    #     J           A          U          Z              W          C           B
    "nl": {"MOVE": 13, "TURN L": 42, "TURN R": 17, "GRAB": 26, "DROP": 12, "IF SEE": 33, "IF HOLD": 29,
           "JUMP": 10, "ADD": 30, "SUB": 36, "IF ZERO": 35, "WAIT": 9, "CALL": 18, "BACK": 22},
    #     S STAP     L LINKS       R RECHTS      G GRIJP     Z ZET       I ALS ZIE     H ALS HEB
    #     A GA NAAR   U PLUS     M MIN      0 ALS NUL      W WACHT     D DOE       T TERUG
}
