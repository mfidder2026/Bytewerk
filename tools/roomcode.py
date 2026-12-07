#!/usr/bin/env python3
"""roomcode.py - a workshop room as a code of letters and digits, and back (the same as src/bytewerk.asm, codeEnc).

    python tools/roomcode.py                 # the workshop's first room as a code, and a check that it reads back
    python tools/roomcode.py CODE            # what that code holds

A room is the workshop's 80 bytes (wsGoal, robot A x y dir, the robots, robot B x y dir, then 9 x 8 cells, each
grid | item * 4). The bits, high bit first: the goal (2), two robots (1), robot A's cell (7: y * 9 + x of the inside,
counted from 0) and direction (2), robot B's (only with two), then every cell:
    floor 0   wall 10   lift 1100   red 1101   blue 1110   red on a lift 11110   blue on a lift 11111
Five bits make a symbol (zeros fill the last one), then a check symbol: over every symbol, the check is rotated
left by one (5 bits) and the symbol xor'ed in. The symbols are ALPHA (no I, O, 0 or 1: they look alike); the
screen shows them in groups of 5.
"""
import sys

ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CELL = {0: "0", 1: "10", 2: "1100", 4: "1101", 8: "1110", 6: "11110", 10: "11111"}
MAXSYM = 80


def checksum(syms):
    c = 0
    for s in syms:
        c = ((c << 1) & 31) | (c >> 4)
        c ^= s
    return c


def encode(ws):
    """the workshop's 80 bytes -> the code (a string of ALPHA)"""
    goal, ax, ay, ad, bots, bx, by, bd = ws[:8]
    bits = format(goal, "02b") + format(bots - 1, "01b")
    bits += format((ay - 1) * 9 + ax - 1, "07b") + format(ad, "02b")
    if bots == 2:
        bits += format((by - 1) * 9 + bx - 1, "07b") + format(bd, "02b")
    bits += "".join(CELL[c] for c in ws[8:80])
    bits += "0" * (-len(bits) % 5)
    syms = [int(bits[i:i + 5], 2) for i in range(0, len(bits), 5)]
    syms.append(checksum(syms))
    assert len(syms) <= MAXSYM
    return "".join(ALPHA[s] for s in syms)


def decode(code):
    """the code -> the workshop's 80 bytes, or None when it is not right"""
    code = code.replace(" ", "").upper()
    if len(code) < 2 or any(ch not in ALPHA for ch in code):
        return None
    syms = [ALPHA.index(ch) for ch in code]
    if checksum(syms[:-1]) != syms[-1]:
        return None
    bits = "".join(format(s, "05b") for s in syms[:-1])
    pos = [0]

    def get(n):
        if pos[0] + n > len(bits):
            raise ValueError
        v = int(bits[pos[0]:pos[0] + n], 2)
        pos[0] += n
        return v
    try:
        goal, bots = get(2), get(1) + 1
        a, ad = get(7), get(2)
        b, bd = (get(7), get(2)) if bots == 2 else (0, 0)
        cells = []
        for _ in range(72):
            if not get(1):
                cells.append(0)
            elif not get(1):
                cells.append(1)
            else:
                k = get(2)
                cells.append([2, 4, 8][k] if k < 3 else [6, 10][get(1)])
    except ValueError:
        return None
    rest = bits[pos[0]:]
    if goal == 0 or a >= 72 or (bots == 2 and (b >= 72 or b == a)) or len(rest) >= 5 or "1" in rest:
        return None
    if cells[a] or (bots == 2 and cells[b]):
        return None
    return [goal, a % 9 + 1, a // 9 + 1, ad, bots, b % 9 + 1, b // 9 + 1, bd] + cells


def groups(code):
    return " ".join(code[i:i + 5] for i in range(0, len(code), 5))


FIRST = [1, 2, 4, 1, 1, 0, 0, 0] + [4 if i == 3 * 9 + 4 else 2 if i == 3 * 9 + 7 else 0 for i in range(72)]


def main():
    if len(sys.argv) > 1:
        ws = decode("".join(sys.argv[1:]))
        print(ws if ws else "not a room code")
        return
    code = encode(FIRST)
    assert decode(code) == [FIRST[0], FIRST[1], FIRST[2], FIRST[3], 1, 1, 1, 0] + FIRST[8:]
    print("the workshop's first room:", groups(code))


if __name__ == "__main__":
    main()
