# BYTEWERK - plan

**Idea.** The last technician brings a silent machine city back to life by programming small work
robots. Every instruction a robot runs plays a note: a good solution also sounds good, and a solved
puzzle adds its melody to the zone's music.

## Play

- A factory room of tiles: conveyor belts, switches, doors, crates.
- A task per puzzle ("all red crates to the lift", "sort the batteries by charge").
- A program of at most 16 lines per robot, entered with joystick or keyboard.
- About 12 instructions, a few new ones per zone: `MOVE`, `TURN L/R`, `GRAB`, `DROP`,
  `IF SEE x` / `IF HOLD x`, `JUMP label`, `ADD`/`SUB`/`CMP` on a register, `WAIT`/`SIGNAL`.
- Run it and watch: step by step, normal or fast.
- Score on three counts: lines, steps and robots, against a "par" computed in advance; medals;
  best scores saved on disk.
- Five zones of 6 puzzles (30): loading bay (move and carry), sensor hall (`IF`), turning engine
  (loops), counting room (registers), heart of the machine (two robots together); later a sixth, the control
  room (`CALL` and `BACK`, step 15).

## Graphics

- Top and bottom border open, with multiplexed sprites: zone name, medals, the robot's registers
  as lamps, an energy bar.
- In the bottom border the side borders open too: a "code band" from edge to edge in which the
  program runs past as an LED display; the line being run lights up and changes colour with the music.
- Playfield: multicolor tiles, colour cycling for belts and cables, raster bars behind it per zone.
- Robots: a multicolor sprite with a hires sprite over it.
- Zone intros: a multicolor bitmap per zone (loaded from disk) with text in the open border.
- Title: a bitmap logo, sprites in all four borders, a scroller in the bottom border, music.

## Sound: your code is the music

- SID voices 1 and 2: the zone's music.
- Voice 3: the robot. Every instruction is a note in the zone's scale (`MOVE` the root, `TURN` a
  fifth, `GRAB` a plucked note, `IF` a tick whose pitch depends on true or false). The robot
  walks in time with the music, so a loop becomes a riff.
- Solved: the program becomes a layer of the zone's music; at the end the "machine symphony" plays
  all your solutions.

## Technique

- From Duke64: raster IRQs, the music player, LZ packing, loading from disk, the test setup
  (AUTO, HALT, flow and mechanics tests), NTSC from the start.
- New: the stable raster for the side borders, a sprite multiplexer for the borders, the robot VM.
- Python: a level file per puzzle (text) to binary data; a reference VM in Python equal to the 6502
  one, which proves every puzzle can be solved, computes the par scores, and checks in tests that the
  C64 and Python give the same result.

## Steps

| # | Step | Done when |
|---|---|---|
| 0 | Border test: top, bottom and sides open, sprites in them, stable on PAL and NTSC | a demo with an LED band edge to edge, tested in VICE (done) |
| 1 | VM and editor: enter, run, step through; the Python reference VM | 3 test puzzles; C64 and Python agree (done: 4 puzzles, tools/vmtest.py) |
| 2 | Music: instructions as notes, the robot in time, a layer after a solution | a puzzle you can hear is right (done: robot notes on the chord, steps on the eighths, the melody as a layer, the music grows) |
| 3 | Zone 1 complete: graphics, intro picture, 6 puzzles, medals, saving | a playable demo, a first release (done: medals, unlocking, saving on disk tested with a 1541 in VICE; the zone's picture became a card of characters, see below) |
| 4 | Zones 2-5: new instructions, 24 puzzles, two robots | every puzzle proven solvable (done: 30 puzzles, the two-robot VM in Python and 6502 agree) |
| 5 | Finish: title, end symphony, help pages, `.d64`, release | the full version (done: release 1.0) |
| 6 | Sprites in the borders: the registers as lamps, an energy bar, the medal | in the top border on PAL and NTSC (done: the status strip; NTSC shows it instead of the name while running) |
| 7 | The player's own symphony: every puzzle's best melody saved, played at the end | the end plays your solutions (done: 2 bars a puzzle, 12 bars a zone; `BYTEWERK.SAV` keeps them) |
| 8 | Livelier screens: raster bars in the zone's colours, moving tiles | copper bars in the side borders and rising lifts on PAL and NTSC (done; the bitmaps were left out, see below) |
| 9 | The workshop: build a room of your own in the game, program it, keep it on disk | a room built with keys runs as the Python VM says (done: tools/wstest.py; `BYTEWERK.SAV` keeps it) |
| 10 | A graphics pass: every screen looked at again | multicolour tiles with shading per zone, a bevelled logo, medal lamps, a title scene, the game's own font (done: tools/gallery.py shows every screen) |
| 11 | A demo on the title: the robot plays by itself | after 25 seconds without a key two puzzles run with their solutions, and nothing is kept (done: tools/demotest.py) |
| 12 | Sound effects | the fanfares, a failed run, the editor's keys, the cards and the help pages each have a sound (done) |
| 13 | A Dutch version | every text, the puzzles and the instructions in Dutch, built next to the English one (done: every test passes on both) |
| 14 | The joystick | the game plays with a stick in port 2 alone, the editor included (done: tools/joytest.py) |
| 15 | Zone 6, the control room | CALL and BACK in both VMs, 6 puzzles proven solvable, a wall, music and card of its own (done: every test passes on both languages) |
| 16 | Tips | two per puzzle in both languages, in the band on request (`?`, the stick up after a run) (done: tools/joytest.py) |
| 17 | Room codes | the workshop's room as a short code to share, and back (done: tools/roomcode.py, tools/wstest.py) |

### What changed on the way

- The zones' order: the turning engine (loops) comes before the sensor hall (`IF`), since an `IF` is
  of little use without a loop. The counting room has its sensors off, so its puzzles need the register.
- `SIGNAL` and `CMP` were left out: `WAIT` and `IF SEE ROBOT` are enough for two robots, `IF ZERO`
  for counting. Score: lines and steps (no robot count: a puzzle has one or two robots).
- The zone intros are cards of characters (the zone's wall as a frame, its name, what is new) instead
  of bitmaps loaded from disk: the game is one file, and only the progress needs the disk.
- The title is a logo of blocks in characters with the zones and medals under it, not a bitmap.
- The end symphony first played a fixed figure per zone; since step 7 the robot plays the player's own
  solutions there (the first 32 sounds of each one, the first 16 at the end, 2 bars).
- Step 8 put the raster bars in the side borders instead of behind the playfield (a colour change behind
  the text would need a stable raster on every line), and the moving tiles are the lifts (the game has no
  belts). The zone and title bitmaps stay out: the game stays one file.
- Step 9 chose a room editor over more puzzles: the 30 puzzles are designed and proven with Python, and the
  workshop lets the player make more. Its rooms have no par (only a reference solution gives one).
- Step 10 put the whole screen in multicolour character mode instead of one colour per tile: the tiles get
  shadows and highlights, and text keeps colours 0-7. The robots stay tiles rather than sprites: the sprites
  are busy in the borders.
- Step 13 also gave the instructions Dutch names and keys (a Dutch player types `S` for STAP), and the steps
  became TIKKEN, so that STAP stays the instruction. The texts moved out of the code into a file per language.
- Step 14 turns the stick into key codes, so the game has one way in; only changing a line's instruction is new
  (the keyboard types a new line instead).
- Step 15 needed room in memory: the puzzles' rooms are packed (one byte a cell, only the room's own size: 250
  bytes less a puzzle), and the save makes room for 40 puzzles (`BW4`; a 1.2 save is moved into it on loading).
  `CALL` keeps one line to go back to, not a stack: enough for 16 lines.
- Step 16 shows a tip on request only, never by itself; using one costs no medal.
- Step 17 keeps the code simple: a prefix code for the cells (most are floor or wall) and one check symbol,
  about 1 KB of 6502 with its tables and screen.
- Step 11 shows only solved puzzles in the demo (or the first three, which teach the keys): a reference
  solution would give a puzzle away.

## Risks

- The side borders need cycle-exact timing, and sprites steal cycles there (solved in step 0 by
  letting the sprite DMA keep the lines in step).
- NTSC has 65 cycles a line and fewer border lines: separate delays and a shorter band (step 0).
- Puzzle design is most of the work and decides whether the game is fun.
- Border tricks can differ a little on a real C64: test on real hardware before a release.
