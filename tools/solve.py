#!/usr/bin/env python3
"""solve.py - the shortest straight program (no IF, no JUMP) for a one-robot puzzle: a breadth-first search.

    python tools/solve.py levels/z1_03_turn_around.txt

It prints the program (MOVE, TURN L, TURN R, GRAB, DROP) or says there is none. For designing puzzles: a zone 1
puzzle needs one of at most 16 lines; a puzzle meant for loops should need more than 16 here.
"""
import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import levels  # noqa: E402
import vm  # noqa: E402


def solve(lv, limit=60):
    (x, y, d), = lv["robots"][:1]
    start = (y * 16 + x, d, 0, tuple(lv["items"]))
    grid, goal = lv["grid"], lv["goal"]

    def done(s):
        pos, d, hold, items = s
        if hold and (goal == 3 or hold == goal):
            return False
        return all(not it or (goal != 3 and it != goal) or grid[i] == 2 for i, it in enumerate(items))

    prev = {start: None}
    q = deque([start])
    while q:
        s = q.popleft()
        if done(s):
            path = []
            while prev[s]:
                s, op = prev[s]
                path.append(op)
            return path[::-1]
        pos, d, hold, items = s
        a = pos + vm.DELTA[d]
        for op in (1, 2, 3, 4, 5):
            n = None
            if op == 1 and grid[a] != 1 and not items[a]:
                n = (a, d, hold, items)
            elif op == 2:
                n = (pos, (d + 3) & 3, hold, items)
            elif op == 3:
                n = (pos, (d + 1) & 3, hold, items)
            elif op == 4 and not hold and items[a]:
                it = list(items)
                it[a] = 0
                n = (pos, d, items[a], tuple(it))
            elif op == 5 and hold and grid[a] != 1 and not items[a]:
                it = list(items)
                it[a] = hold
                n = (pos, d, 0, tuple(it))
            if n and n not in prev:
                prev[n] = (s, op)
                q.append(n)
    return None


def main():
    for path in sys.argv[1:]:
        lv = levels.load(path, strict=False)
        p = solve(lv)
        if p is None:
            print("%s: no straight solution" % path)
        else:
            print("%s: %d lines" % (path, len(p)))
            print("\n".join(vm.OPS[op] for op in p))


if __name__ == "__main__":
    main()
