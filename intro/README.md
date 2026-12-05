# BYTEWERK - the intro

The intro tells the game's story in seven scenes, with pictures and music only. There are no
spinning logos or sine scrollers until the title. The music sets the timing: every scene lasts a
fixed number of bars, and the pictures react to the notes. Each scene types a short caption into the
LED band in the bottom border, where the side borders are open too. The band code and its timings
come from step 0 (see [../README.md](../README.md)).

![The scenes](docs/scenes.png)

| # | Bars | What you see | Caption |
|---|---|---|---|
| 0 | 4 | Darkness. A red light pulses in time with a slow heartbeat (the bass drum). | THE MACHINE CITY SLEPT |
| 1 | 8 | The lights come up on a city at night. The camera pans slowly across it (double-buffered screens, fine scroll). The stars twinkle with each high ping. | NOTHING MOVED FOR YEARS |
| 2 | 4 | A technician carrying a lantern walks along the catwalk to a terminal, and its screen lights up green. | THEN A TECHNICIAN CAME |
| 3 | 6 | Close-up of the terminal. A six-line program is typed in, with key clicks. When each line is finished it plays a note; then `RUN` plays all the lines in order as a melody. | AND WROTE A LITTLE CODE |
| 4 | 4 | In a dark hall a robot made of four expanded sprites powers up: its eyes flicker on. It hops to every note of the riff (the same notes as the program). Energy pulses run along its cable on each kick. | SOMETHING WOKE UP |
| 5 | 8 | Back in the city, windows light up on each bass note and energy runs along the pipe. Dawn comes in stages: blue, then purple, then red at the horizon, and the stars fade. Gears turn and chimneys smoke. | THE CITY BEGAN TO SING |
| 6 | 8, loops | The title is built block by block over the city. A shine passes over it from time to time, little robots march through the top border, and colour bars and a scroller fill the LED band. | (scroller) |

Fire (either joystick port) or SPACE starts the story again. The run time is about 65 seconds
before the title appears. PAL and NTSC are both supported: the band timings are chosen at start-up,
NTSC uses its own frequency table, and the player skips every 6th frame so the tempo stays the same.

| Title, PAL | Title, NTSC |
|---|---|
| ![PAL](docs/title_pal.png) | ![NTSC](docs/title_ntsc.png) |

## Build and run

```
. ../../Duke64/build/env.sh          # JAVA_EXE, KICKASS_JAR, CHECKER, VICE (see Duke64)
python tools/build.py                # gfx.py + music.py, syntax check, Kick Assembler -> build/intro.prg
python tools/build.py --out build/s4 :START=4    # begins at scene 4 (for tests)
python ../tools/vshot.py build/intro.prg --nowarp --wait 3 --n 14 --gap 4.6 --name rt
```

`../tools/vshot.py` takes screenshots in VICE (`--nowarp` uses real time, `--mon` prints monitor
output). The graphics and the music are written as text in Python:

- `tools/gfx.py`: pixel art for two charsets, the city map (80 x 25), the terminal, the robot hall,
  the logo and 19 sprites. Writes `src/gen/gfx.asm` and preview PNGs in `build/`.
- `tools/music.py`: an original piece in A minor (Am F C G) for 10 instruments, with patterns and
  order lists per voice and one section per scene. Writes `src/gen/music.asm`.

## How it works

- `src/intro.asm`: the scenes, the interrupts and the drawing code. One frame, PAL:
  - **line 244:** the band's 8 sprites; from line 248 the screen has 24 rows, so the bottom border
    stays open.
  - **lines 252/253:** a double IRQ; from line 254 the band loop runs with the side borders open.
  - **after the band (the epilog):** the scene's VIC registers and sprites come from a shadow copy
    that the main loop writes. The music player then runs.
  - **title only:** a split at line 122 (charset B and a blue background for the logo above it,
    charset A below).
- `src/player.asm`: three voices with an order list each. It handles instruments (waveform, ADSR,
  pulse width, pitch drop), chords played as an arpeggio, a pulse sweep, and a plucked low-pass
  filter on voice 1. It counts rows, bars and sections. `hits` tells the intro which voices started
  a note in this frame. While voice 3's pattern is marked free, the intro plays its own notes there
  (key clicks, the program's notes).
- Memory: VIC bank 1 holds charset A $4000 (the city), charset B $4800 (the ROM font for codes 0-63,
  then quarter blocks and multicolor pieces), screens $5000/$5400, the band's sprites $5800 and the
  other sprites $5a00. Code starts at $0810 and data at $8000.
