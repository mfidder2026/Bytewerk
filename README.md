# BYTEWERK

A programming puzzle game for the Commodore 64 (work in progress). You are the last technician in a
silent machine city and bring it back to life by programming small work robots. Every instruction a
robot runs plays a note, so your program is also music. Written in 6502 assembly for Kick Assembler
5.x; PAL and NTSC, real C64 and VICE. The plan is in [docs/PLAN.md](docs/PLAN.md).

The intro, a short story without words told in seven scenes, has its own folder:
[intro/](intro/README.md).

## Status: step 0, the border test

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
variables `JAVA_EXE`, `KICKASS_JAR`, `CHECKER`, `VICE`, `C64RUN_DIR`, `PYTHONUTF8=1`).

```
python tools/build.py                                   # build/bytewerk.prg
python tools/vshot.py build/bytewerk.prg --borders      # PAL screenshot + open border rows
python tools/vshot.py build/bytewerk.prg --ntsc --borders
python tools/tune.py pal --p 17-21 --d 56-120/4         # find the delays again
```

`vshot.py --borders` reads the border colour at the left edge of the middle row and prints the
screenshot rows whose left or right edge no longer shows it. Python needs Pillow.

Command line values: `:DPAL`, `:PPAL`, `:DNTSC`, `:PNTSC` (the delays), `:SPRX` (x of the first sprite).
