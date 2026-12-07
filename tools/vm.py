#!/usr/bin/env python3
"""vm.py - the robot VM of Bytewerk in Python: the reference for the 6502 VM in src/bytewerk.asm.

Both must give exactly the same result for every puzzle and program (tools/vmtest.py checks it in VICE).

The room: tiles in rows of 16 (index = y * 16 + x), at most 11 x 10 (the screen); the edge is wall.
    grid:  0 floor, 1 wall, 2 lift          items: 0 none, 1 red crate, 2 blue crate
One or two robots (A, B), each: x, y, dir (0 north, 1 east, 2 south, 3 west), hold (an item or 0), a (a register,
0-255), pc, ret (the line after the last CALL, 0 at the start), and its own program: at most 16 lines of (opcode, argument), ending at the first line with opcode 0 (END).

One step: the next robot whose program has not ended runs one line (A, B, A, B ...; a robot whose program has
ended is passed over); pc goes to the next line unless the line says otherwise:
    1 MOVE      one tile forward, if that tile is no wall, has no crate and no robot
    2 TURN L    3 TURN R
    4 GRAB      take the crate in front, if the hands are empty
    5 DROP      put the crate down in front, on a tile without wall, crate or robot
    6 IF SEE x  x = what is in front; if not, skip the next line
    7 IF HOLD x x = what the robot holds; if not, skip the next line
    8 JUMP n    go on at line n (0-15)
    9 ADD n     a = a + n (mod 256)        10 SUB n   a = a - n (mod 256)
   11 IF ZERO   if a is not 0, skip the next line
   12 WAIT      nothing
   13 CALL n    ret = the next line, go on at line n (0-15)
   14 BACK      go on at line ret (one level: a CALL inside a called piece forgets the first one)
    x for IF SEE / IF HOLD: 0 EMPTY (no wall, crate or robot), 1 WALL, 2 CRATE (any), 3 RED, 4 BLUE, 5 LIFT, 6 ROBOT
Every step makes a sound (SOUNDS): MOVE moves or bumps, GRAB and DROP grab / drop or bump, an IF says yes or no.
After every step: solved if every crate of the goal's kind (1 red, 2 blue, 3 any) is on a lift and no robot holds
one of them. Not solved and every program ended: failed. MAXSTEPS steps (all robots together): failed (too long).
"""

OPS = ["END", "MOVE", "TURN L", "TURN R", "GRAB", "DROP", "IF SEE", "IF HOLD", "JUMP", "ADD", "SUB", "IF ZERO",
       "WAIT", "CALL", "BACK"]
THINGS = ["EMPTY", "WALL", "CRATE", "RED", "BLUE", "LIFT", "ROBOT"]
ARGS = {6: "thing", 7: "thing", 8: "line", 9: "num", 10: "num", 13: "line"}
DELTA = [-16, 1, 16, -1]
MAXSTEPS = 999
RUNNING, SOLVED, FAILED, TOOLONG = 0, 1, 2, 3
# the robot's sound per step (tools/music.py turns them into notes on the chord of the moment)
SOUNDS = ["none", "move", "bump", "turnL", "turnR", "grab", "drop", "yes", "no", "add", "sub"]
STATUS = ["running", "solved", "failed", "too long"]


def parse_line(text):
    """'IF SEE RED' -> (6, 3); 'JUMP 3' -> (8, 2) (lines are counted from 1 in text)"""
    t = text.upper().split()
    for op in sorted(range(1, len(OPS)), key=lambda o: -len(OPS[o])):
        words = OPS[op].split()
        if t[:len(words)] == words:
            rest = t[len(words):]
            kind = ARGS.get(op)
            if kind is None:
                assert not rest, text
                return op, 0
            assert len(rest) == 1, text
            if kind == "thing":
                return op, THINGS.index(rest[0])
            n = int(rest[0])
            if kind == "line":
                assert 1 <= n <= 16, text
                return op, n - 1
            assert 1 <= n <= 9, text
            return op, n
    raise ValueError("unknown instruction: " + text)


def line_text(op, arg):
    kind = ARGS.get(op)
    if kind == "thing":
        return "%s %s" % (OPS[op], THINGS[arg])
    if kind == "line":
        return "%s %d" % (OPS[op], arg + 1)
    if kind == "num":
        return "%s %d" % (OPS[op], arg)
    return OPS[op]


class Robot:
    def __init__(self, x, y, d, program):
        self.x, self.y, self.dir = x, y, d
        self.hold = self.a = self.pc = self.ret = 0
        self.prog = [tuple(p) for p in program][:16]
        n = 0
        while n < len(self.prog) and self.prog[n][0] != 0:
            n += 1
        self.n = n

    def pos(self):
        return self.y * 16 + self.x

    def ahead(self):
        return self.pos() + DELTA[self.dir]


class VM:
    def __init__(self, level, programs):
        """programs: one program per robot (a single program is fine for one robot)"""
        if not programs or isinstance(programs[0], tuple) or (programs and isinstance(programs[0], list)
                                                               and programs[0] and isinstance(programs[0][0], int)):
            programs = [programs]
        self.grid = list(level["grid"])
        self.items = list(level["items"])
        self.goal = level["goal"]
        starts = level["robots"]
        programs = list(programs) + [[]] * (len(starts) - len(programs))
        self.robots = [Robot(x, y, d, p) for (x, y, d), p in zip(starts, programs)]
        self.cur = 0
        self.steps = 0
        self.status = RUNNING
        self.snd = 0
        self.sounds = []

    def occupied(self, i, me):
        return any(r is not me and r.pos() == i for r in self.robots)

    def solved(self):
        for r in self.robots:
            if r.hold and (self.goal == 3 or r.hold == self.goal):
                return False
        for i, it in enumerate(self.items):
            if it and (self.goal == 3 or it == self.goal) and self.grid[i] != 2:
                return False
        return True

    def see(self, r, thing):
        i = r.ahead()
        g, it, bot = self.grid[i], self.items[i], self.occupied(i, r)
        return [g != 1 and it == 0 and not bot, g == 1, it != 0, it == 1, it == 2, g == 2, bot][thing]

    @staticmethod
    def holds(r, thing):
        h = r.hold
        return [h == 0, False, h != 0, h == 1, h == 2, False, False][thing]

    def step(self):
        if self.status != RUNNING:
            return self.status
        for _ in self.robots:
            r = self.robots[self.cur]
            if r.pc < r.n:
                break
            self.cur = (self.cur + 1) % len(self.robots)
        else:
            self.status = FAILED
            return self.status
        self.cur = (self.cur + 1) % len(self.robots)
        op, arg = r.prog[r.pc]
        r.pc += 1
        i = r.ahead()
        free = self.grid[i] != 1 and self.items[i] == 0 and not self.occupied(i, r)
        snd = "none"
        if op == 1:
            snd = "bump"
            if free:
                r.x, r.y = i % 16, i // 16
                snd = "move"
        elif op == 2:
            r.dir = (r.dir + 3) & 3
            snd = "turnL"
        elif op == 3:
            r.dir = (r.dir + 1) & 3
            snd = "turnR"
        elif op == 4:
            snd = "bump"
            if r.hold == 0 and self.items[i]:
                r.hold, self.items[i] = self.items[i], 0
                snd = "grab"
        elif op == 5:
            snd = "bump"
            if r.hold and free:
                self.items[i], r.hold = r.hold, 0
                snd = "drop"
        elif op in (6, 7, 11):
            true = self.see(r, arg) if op == 6 else self.holds(r, arg) if op == 7 else r.a == 0
            snd = "yes" if true else "no"
            if not true:
                r.pc += 1
        elif op == 8:
            r.pc = arg
        elif op == 13:
            r.ret, r.pc = r.pc, arg
        elif op == 14:
            r.pc = r.ret
        elif op == 9:
            r.a = (r.a + arg) & 255
            snd = "add"
        elif op == 10:
            r.a = (r.a - arg) & 255
            snd = "sub"
        self.snd = SOUNDS.index(snd)
        self.sounds.append(self.snd)
        self.steps += 1
        if self.solved():
            self.status = SOLVED
        elif self.steps >= MAXSTEPS:
            self.status = TOOLONG
        return self.status

    def run(self):
        while self.step() == RUNNING:
            pass
        return self.status

    def state(self):
        """what the C64 must agree with"""
        s = {"status": self.status, "steps": self.steps, "cur": self.cur, "items": list(self.items)}
        for k, r in enumerate(self.robots):
            for f in ("x", "y", "dir", "hold", "a", "pc", "ret"):
                s["%s%s" % (f, "AB"[k])] = getattr(r, f)
        return s
