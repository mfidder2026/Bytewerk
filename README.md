# BYTEWERK

A programming puzzle game for the Commodore 64. You are the last technician in a
silent machine city and bring it back to life by programming small work robots. Every instruction a
robot runs plays a note, so your program is also music. Written in 6502 assembly for Kick Assembler
5.x; PAL and NTSC, real C64 and VICE. The plan is in [docs/PLAN.md](docs/PLAN.md).

The intro, a short story without words told in seven scenes (English and Dutch), has its own
folder: [intro/](intro/README.md).

## Status: the whole game (steps 3-17)

Thirty-six puzzles in six zones, one or two robots, medals, two tips per puzzle, progress saved on disk, a title,
help pages, an end, and a workshop where you build rooms of your own and share them as a code; in English and in
Dutch, with the keyboard or a joystick.
`build/bytewerk.d64` holds the game (`build/nl/bytewerk.d64` the Dutch one): `LOAD"*",8,1` and `RUN`.

| The title | A zone's card | Two robots (zone 5) |
|---|---|---|
| ![title](docs/title.png) | ![card](docs/card.png) | ![two robots](docs/two_robots.png) |

| The sensor hall | Help | The end (NTSC) |
|---|---|---|
| ![sensor hall](docs/sensor_hall.png) | ![help](docs/help.png) | ![end](docs/end_ntsc.png) |

- **The zones** ([tools/levels.py](tools/levels.py) `ZONES`), six puzzles each, each with its own walls, colours
  and music, and a card that says what is new:

  | Zone | Instructions |
  |---|---|
  | 1 Loading bay | MOVE, TURN L, TURN R, GRAB, DROP |
  | 2 Turning engine | + JUMP (loops) |
  | 3 Sensor hall | + IF SEE, IF HOLD |
  | 4 Counting room | the sensors are off: + ADD, SUB, IF ZERO |
  | 5 The machine's heart | everything, + WAIT; two robots, each with its own program |
  | 6 The control room | + CALL and BACK: a piece of program written once, called from anywhere |

  The editor only takes the zone's instructions. With two robots `CRSR RIGHT` switches between the
  programs; the robots take turns, one line each, and block each other; `IF SEE ROBOT` sees the other one.
- **Medals:** solved is bronze; at most the par of lines or of steps is silver; both is gold (the lines
  of both programs count). A puzzle opens when the one before it is solved, so one can be skipped. The
  best medal per puzzle, the melody of the solution that won it (its first 32 sounds) and the workshop's
  room are saved as `BYTEWERK.SAV` (4 blocks, mark `BW4`, room for 40 puzzles) on the game's disk when you go on to another
  puzzle or leave the workshop (the KERNAL saves it; the music and the band wait meanwhile) and loaded at the
  start. Older saves still load: `BW1` (1.0, medals only) and `BW2` (medals and melodies) keep the
  workshop's first room; `BW3` (1.1 and 1.2: 32 places) moves its melodies and room to their new places.
- **The screens:** the title (the logo in bevelled chrome blocks, the zones with a lamp per puzzle in its medal's
  colour, and a robot that carries crates to a lift in time with the music; `F1` play from the first unsolved
  puzzle, `F3` five help pages, `F5` the workshop), a card per zone, and after the
  last puzzle the end: the machine's symphony. Every zone plays 12 bars on its own chords (calm, groove,
  drive) while the robot plays your own solutions, 2 bars each, in the zone's chords, and the puzzle's block
  lights up white (an unsolved puzzle rests); then the title's tune. The zones light up one by one. `RUN/STOP` goes back to the title. Texts: [tools/texts.py](tools/texts.py).
- **The demo:** 25 seconds on the title without a key (21 on NTSC), and the robot plays two puzzles with their
  reference solutions, the band saying `DEMO`, then the title comes back. It only shows puzzles you have
  solved, or the first three, so it gives nothing away; it keeps no medal and saves nothing. Any key stops it.
- **The workshop** (`F5` on the title): a room of 11 x 10 cells with walls all around, its inside
  built with keys. `CRSR` moves the blinking cell (with SHIFT back), `W` wall, `L` lift (a crate stays on
  it), `R` / `B` a red or blue crate, `SPACE` floor, `1` / `2` robot A or B (again: it turns right; a wall,
  lift or crate on robot B takes it away, robot A always stays), `G` the goal (red, blue, every crate).
  `C` shows the room's code (below), `F1` makes it a puzzle with every instruction and the control room's look
  and music, once a crate of the goal's
  kind is off a lift; it has no par and gives no medal. `N` or `P` in it goes back to building (the program
  stays), `RUN/STOP` to the title. The room is kept in 80 bytes (the goal, the robots, 9 x 8 cells of
  grid + 4 x item) and built into a puzzle's record when you test it.

  ![the workshop](docs/workshop.png)
- **Room codes** (step 17, `C` in the workshop): the room as letters and digits, in groups of 5, to write down or
  give to a friend; a code typed in below it (`RETURN`) becomes the workshop's room, a wrong one is refused
  (`DEL` deletes, `RUN/STOP` goes back). The code holds the goal, the robots and every cell in a short prefix
  code (floor 1 bit, wall 2, lift and crates 4, a crate on a lift 5), 5 bits a symbol from 32 letters and digits
  without `I`, `O`, `0` and `1`, then a check symbol: one wrong letter never passes. The workshop's first room is
  `J6JAA AAADK SAAAA AAAK`; the longest room needs 76 symbols. [tools/roomcode.py](tools/roomcode.py) does the
  same in Python (`python tools/roomcode.py CODE` reads one).
- **Tips** (step 16): every puzzle has two, in its file (`hint:`, `hint 2:`, and `nl` for Dutch). `?` in the
  editor, or after a run (there the stick up does it too), puts the first one in the LED band, the next press
  the second, and so on; they point the way without giving the program.
- **The graphics** (step 10) run in multicolour character mode: a tile of 2 x 2 characters is 8 x 16 wide
  pixels in four colours, the black background, the zone's dark colour (`$d022`: shadows), light grey (`$d023`:
  metal, highlights) and the tile's own colour (crates red or cyan, the robot's chest, the lift's yellow arrow).
  Every zone has its own wall (grey bricks, brass plates with a gear, blue panels with lamps, rails with green
  beads, purple pipes with red rings) and dark colour; the robot is seen from above, with tracks, a lamp in front
  and a chest in the colour of what it holds (robot B green). Text keeps colours 0-7 (8-15 would make it a
  multicolour character). The characters 64-127 hold the logo's blocks (each one lit or in shadow by its
  neighbours), the medal lamps, the workshop's cursor and the pipe between the room and the program. All of it is
  drawn as text in [tools/tiles.py](tools/tiles.py), which also writes `build/preview_tiles.png`:

  ![the tiles in every zone's colours](docs/tiles.png)
- **The font** is the game's own ([tools/font.py](tools/font.py)): 64 characters (letters, digits, signs) of
  wide square letters (7 pixels) with the top-left and bottom-right corners cut, like plates stamped from sheet
  metal, upright strokes 2 pixels wide, drawn as text like the tiles. The screen, the
  LED band and the name in the top border all use it; the character ROM is no longer read.

  ![the font](docs/font.png)
- **The puzzle screen:** the task on top, the room on the left (tiles of 2 x 2 characters), the program
  on the right (`PROGRAM A` / `B` with two robots) with the line that runs next marked, the puzzle's
  number, lines and steps against the par, and the best medal. The puzzle's name is in the top border; the
  LED band in the bottom border shows the zone's help or the result.
- **The status strip** in the top border, above the name: each robot's register `a` as 8 lamps (bit 7 on
  the left; `A` and `B` with two robots), the steps as an energy bar that is full at the start and empty at
  the par of steps, and the medal the program heads for (gold, one less above the par of lines, one less
  above the par of steps; grey when the run failed). On PAL the same 8 sprites show the strip first and the
  name below it (an IRQ at line 29 moves them). NTSC has no room above the name: there the strip takes the
  name's place while the robots run.

  ![the status strip](docs/status_strip.png)
- **The side borders** carry copper bars from line 53 to 245, in the zone's colours (built around its wall
  colour; the title has all of them, and the end the colours of the zone that plays). They roll down one
  step with every row of the music. One raster IRQ every 4 lines (never on a bad line) writes `$d020` while
  the beam draws the screen, where no border shows, so the bars need no stable raster and have no ragged
  edge. On the lifts the arrow rises with the music: one of 4 frames ([tools/tiles.py](tools/tiles.py)) on
  every eighth note.
- **The keys:** `M` MOVE, `L` TURN L, `R` TURN R, `G` GRAB, `D` DROP, `S` IF SEE, `H` IF HOLD, `J` JUMP,
  `A` ADD, `U` SUB, `Z` IF ZERO, `W` WAIT, `C` CALL, `B` BACK (a letter inserts its instruction at the cursor),
  `?` a tip;
  `+` / `-` change the argument, `DEL` deletes a line, CRSR down / up moves the cursor,
  SHIFT + CLR HOME clears the program, CRSR RIGHT the other robot's program. `F1` run, `F3` fast, `F5` one
  step, `F7` stop, `N` / `P` the next or previous puzzle, `RUN/STOP` the title.
- **The joystick** (port 2, step 14) does what the keys do: in the editor up and down move the cursor, right
  and left change the line's instruction to the zone's next one or the one before (on the empty line after the
  program they add a new one), FIRE with up / down changes the argument, FIRE with left deletes the line, FIRE
  with right switches robots, and FIRE alone runs the program (while it runs: stops it). Solved, FIRE goes on to
  the next puzzle (FIRE with left back to the program); on the title, the cards and the help FIRE goes on; in
  the workshop the stick moves the cell and FIRE tests the room. A move becomes a key code (`joyMap`, per mode)
  in the same queue as the keyboard's. A fifth help page explains it.
- **Dutch** (step 13): `tools/build.py` builds the game twice, in English (`build/`) and in Dutch
  (`build/nl/`, Kick Assembler with `-define NL`). Every text of the game is in
  [src/lang_en.asm](src/lang_en.asm) or [src/lang_nl.asm](src/lang_nl.asm) (with the same widths), the screens
  in [tools/texts.py](tools/texts.py), a puzzle's Dutch name and task in its file (`name nl:`, `task nl:`). The
  instructions have Dutch names and keys too: `S` STAP, `L` LINKS, `R` RECHTS, `G` GRIJP, `Z` ZET, `I` ALS ZIE,
  `H` ALS HEB, `A` GA NAAR, `U` PLUS, `M` MIN, `0` ALS NUL, `W` WACHT, `D` DOE, `T` TERUG; the steps are TIKKEN
  there (STAP is MOVE).
  Both read and write the same `BYTEWERK.SAV`.

  | De titel | Het doolhof |
  |---|---|
  | ![de titel](docs/title_nl.png) | ![het doolhof](docs/maze_nl.png) |
- **The VM** ([tools/vm.py](tools/vm.py) describes it): robots with a direction, a crate in their hands
  and a register `a`; 14 instructions, `IF` skips the next line when it is false, `CALL n` keeps the next line
  and goes to line `n`, `BACK` goes on at the kept line (one level: a `CALL` in a called piece forgets the first). A puzzle is solved
  when every crate of the goal's kind stands on a lift and no robot holds one; it fails when the
  programs end first or after 999 steps.
- **The puzzles** are text files in [levels/](levels/): the zone, a map, the task and reference
  solutions. `tools/levels.py` proves each one solvable with the Python VM, computes the par (lines and
  steps) and writes the data for the C64: a record per puzzle with its room packed, one byte a cell (grid +
  4 x item) for its own width and height only, and its two tips. `tools/solve.py` finds the shortest straight program of a
  one-robot puzzle (for designing them).
- **The music** ([tools/music.py](tools/music.py), the intro's player): voices 1 and 2 play the zone's loop
  on its own chords, in three sections that grow with the puzzles solved in that zone: a calm bass, then
  kick, bass and arpeggios, then the drive with stabs. Voice 3 is the robot: in RUN it takes a step on
  every eighth note, and every step sounds on the chord of that bar (MOVE the root, TURN a fifth down or
  up, GRAB the third, DROP the octave, an IF a high or low tick, a MOVE into a wall a low bump). So a loop
  becomes a riff, and a typed instruction plays its note. A solved puzzle plays a fanfare, then the
  program's melody (its first 32 steps) loops with the music, from the start of a bar.
- **Sound effects** (step 12, `SFX` in [tools/music.py](tools/music.py), on voice 3 between the robot's
  notes): a fanfare for a solution and a longer one with a trill for gold, three falling steps when a run fails,
  a tick for `+` / `-`, a falling fifth for `DEL`, a low buzz for an instruction of a later zone or a full
  program, a falling octave for `F7`, a whoosh of noise for a zone's card and a swish for a help page.
- **Tests:** `tools/vmtest.py` runs every puzzle's solution, fixed and random programs (two robots in
  zone 5) on the C64 in VICE and compares the result with the Python VM, crate by crate; it also types
  every solution with the keyboard queue (and the keys the zone does not have), runs it, and checks the
  melody, the melody kept for the end, the zone's music section and the gold medal; then it goes on to the
  end and checks that the robot plays there. `tools/savetest.py` plays from the `.d64` with a real 1541 in
  VICE: it saves twice, lists the disk, starts again and checks the medals, the melodies and what is open;
  then it loads a save of version 1.0 and one of 1.2. `tools/wstest.py` builds a room in the workshop with the
  keys, compares its bytes with what the keys should give, tests it, checks the puzzle's room against the one
  Python builds, types and runs a program and compares the end with the Python VM; then the room's code against
  `tools/roomcode.py`, a wrong code typed in (refused) and another room's code (it becomes the room). `tools/demotest.py`
  waits on the title: the demo must start, solve two puzzles, keep nothing and stop on a key. The other tests
  switch the demo off (they write `$5a $a5` to `$cffe`, outside the program, before it runs).
  `tools/joytest.py` plays with the stick alone (the game's test joystick `joyFake`, since VICE's monitor cannot
  move one): from the title to a solved puzzle, arguments, deleting, stopping a run, zone 6's CALL and BACK, the
  tips after a failed run, the workshop's cell. Every
  test takes `--nl` for the Dutch build (its keys: [tools/lang.py](tools/lang.py)).

## Step 0, the border test (src/bordertest.asm)

All four borders are open:

- **Top and bottom:** at raster line 249 the screen switches to 24 rows, so the bottom border is never
  switched on (with 25 rows it starts at line 251, with 24 at 247). After the LED band it goes back to
  25 rows. A title strip of 8 sprites sits in the top border.
- **Sides, in the LED band in the bottom border:** 8 x- and y-expanded sprites from edge to edge,
  a scrolling text, and a background colour per raster line.

| PAL | NTSC |
|---|---|
| ![PAL](docs/step0_pal.png) | ![NTSC](docs/step0_ntsc.png) |

(The red border shows where it is still closed.)

### How the side borders open

In 38 columns the right border starts at x = $14f, in 40 columns at $158. A switch to 38 columns
between the two and back to 40 later in the line keeps the border off. In the band the sprite DMA
(the VIC reads the 8 sprites at the end of every line) stops the CPU at the same point of every
line, so one loop of a fixed length writes `$d016` at the right cycle on every line:

```
loop:   lda bandCol,x
        (delay P)
        dec $d016       // 38 columns: its last write lands on the right cycle
        sta $d021       // waits for the sprite DMA; then this line's colour
        inc $d016       // 40 columns again
        inx / cpx #N / bne loop
```

Only the start needs to be exact: a double raster IRQ (lines 252 and 253, jitter 0-1 cycle) and a
delay D. The values, found with `tools/tune.py` in VICE (x64sc):

| | P (line) | D (start) | working D | lines |
|---|---|---|---|---|
| PAL (63 cycles a line) | 19 | 88 | 86-89 | 254-295 |
| NTSC (65 cycles a line) | 20 | 89 | 87-91 | 254-262 and 0-14 |

On NTSC the band is shorter: its lines run past the raster wrap (line 263 = 0), and lines 25 and up
are already the top of the next picture.

## Building and testing

Kick Assembler, Java, VICE and the skills as for Duke64 (`../Duke64/AGENTS.md`, environment
variables `JAVA_EXE`, `KICKASS_JAR`, `CHECKER`, `VICE`, `C1541`, `C64RUN_DIR`, `PYTHONUTF8=1`).

```
python tools/build.py                                   # tiles, font, levels, music, texts: build/ and build/nl/ (.prg, .d64)
python tools/build.py --lang nl                         # only the Dutch one
python tools/vmtest.py                                  # C64 and Python VM agree (VICE); --ntsc
python tools/savetest.py                                # saving and loading on the .d64 (VICE, 1541); --ntsc
python tools/wstest.py                                  # the workshop: build, test and run a room (VICE); --ntsc
python tools/demotest.py                                # the demo on the title (VICE); --ntsc
python tools/joytest.py                                 # the joystick (VICE); --ntsc; every test: --nl for Dutch
python tools/gallery.py                                 # a screenshot of every screen, build/shot/gallery_pal.png; --ntsc
python tools/solve.py levels/z1_03_turn_around.txt     # the shortest straight program of a puzzle
python tools/roomcode.py J6JAA AAADK SAAAA AAAK         # what a room code holds
python tools/levels.py --show                           # every puzzle's solution step by step
python tools/build.py --src bordertest                  # step 0: build/bordertest.prg
python tools/vshot.py build/bordertest.prg --borders    # PAL screenshot + open border rows
python tools/vshot.py build/bordertest.prg --ntsc --borders
python tools/tune.py pal --p 17-21 --d 56-120/4         # find the band's delays again
python tools/vrec.py build/bytewerk.prg --secs 20       # record the sound (WAV) and analyse it
python tools/build.py --out build/solo :SOLO3=1         # a test build: only voice 3 (the robot) sounds
python tools/vrec.py build/solo/bytewerk.prg --secs 14 --at "2:> {testCmd} 02" --at "4:> {keyQ} 04" --at "4:> {keyN} 01"
                                                        # the first puzzle's solution, F1 (RUN), recorded
```

`vshot.py --borders` reads the border colour at the left edge of the middle row and prints the
screenshot rows whose left or right edge no longer shows it. Python needs Pillow.

Command line values: `:DPAL`, `:PPAL`, `:DNTSC`, `:PNTSC` (the delays), `:SPRX` (x of the first sprite).
