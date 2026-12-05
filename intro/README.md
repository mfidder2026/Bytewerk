# BYTEWERK - the intro

The intro tells the game's story in seven scenes, with pictures and music only. There are no
spinning logos or sine scrollers until the title. The music sets the timing: every scene lasts a
fixed number of bars, and the pictures react to the notes. Each scene types a short caption into the
LED band in the bottom border, where the side borders are open too. The band code and its timings
come from step 0 (see [../README.md](../README.md)). There is an English and a Dutch version: the
captions, the program in the terminal, the subtitle and the scroller change.

![The scenes](docs/scenes.png)

| # | Bars | What you see | Caption (English / Dutch) |
|---|---|---|---|
| 0 | 4 | Darkness. A red light pulses in time with a slow heartbeat, a far sound swells. | THE MACHINE CITY SLEPT / DE MACHINESTAD SLIEP |
| 1 | 8 | The lights come up on a city at night. The camera pans slowly across it (double-buffered screens, fine scroll). The stars twinkle with each bell. | NOTHING MOVED FOR YEARS / JARENLANG BEWOOG NIETS |
| 2 | 4 | A technician in a hard hat, carrying a lantern, walks along the catwalk to a terminal; its screen lights up green with a beep. | THEN A TECHNICIAN CAME / TOEN KWAM EEN TECHNICUS |
| 3 | 6 | Close-up of the terminal on a desk. A six-line program is typed in, with key clicks. When each line is finished it plays a note; then `RUN` plays all the lines in order as a melody. | AND WROTE A LITTLE CODE / EN SCHREEF WAT CODE |
| 4 | 4 | In a brick hall under two lamps a robot made of four expanded sprites powers up with a rising whine; its eyes flicker on. It hops to every note of the riff (the same notes as the program). Energy pulses run along its cable on each kick. | SOMETHING WOKE UP / IETS WERD WAKKER |
| 5 | 8 | Back in the city, windows light up on the beat and energy runs along the pipe. Dawn comes in stages: blue, then purple, then red at the horizon, and the stars fade. Gears turn and chimneys smoke. | THE CITY BEGAN TO SING / DE STAD BEGON TE ZINGEN |
| 6 | 8, loops | The title, metal letters with a bevel and depth, is built block by block over the city. A shine passes over it from time to time, little robots march through the top border, and colour bars and a scroller fill the LED band. | (scroller) |

Fire (either joystick port) or SPACE starts the story again. The run time is about 65 seconds
before the title appears. PAL and NTSC are both supported: the band timings are chosen at start-up,
NTSC uses its own frequency table, and the player skips every 6th frame so the tempo stays the same.

| Title, PAL | Title, NTSC |
|---|---|
| ![PAL](docs/title_pal.png) | ![NTSC](docs/title_ntsc.png) |

## Build and run

```
. ../../Duke64/build/env.sh          # JAVA_EXE, KICKASS_JAR, CHECKER, VICE (see Duke64)
python tools/build.py                # gfx.py + music.py, syntax check, Kick Assembler
                                     # -> build/intro_en.prg and build/intro_nl.prg
python tools/build.py --lang nl      # only the Dutch version
python tools/build.py --out build/s4 :START=4    # begins at scene 4 (for tests)
python ../tools/vshot.py build/intro_en.prg --nowarp --wait 3 --n 16 --gap 4.25 --name en
python ../tools/vrec.py build/intro_en.prg --secs 75   # the sound as a WAV file, with a short analysis
```

`../tools/vshot.py` takes screenshots in VICE (`--nowarp` uses real time, `--mon` prints monitor
output). `../tools/vrec.py` records the sound in real time and prints the loudness per second and the
strongest pitches every 5 seconds. The graphics and the music are written as text in Python:

- `tools/gfx.py`: every scene is drawn as one picture of multicolor pixels (the city, the terminal,
  the robot hall, the logo), with shading, textures and details: lit and shadowed faces, windows
  with sills and blinds, water tanks, antennas, a crane, girders, a moon with craters, brick walls
  in lamp light. The picture is cut into characters and equal characters are shared. Each character
  also has a role (sky, window, pipe, ...) that tells the intro what its colour RAM is for. Plus 19
  sprites. Writes `src/gen/gfx.asm` and preview PNGs in `build/`.
- `tools/music.py`: an original piece in A minor in the manner of mid-80s C64 game music (think of
  Rob Hubbard): a driving pulse bass in octaves with the kick and snare in the same voice, chords as
  fast arpeggios, a lead with delayed vibrato and slides, pulse widths sweeping up and down. 12
  instruments, patterns and order lists per voice, one section per scene, and 3 sound effects (a key
  click, the terminal's beep, the robot powering up). Writes `src/gen/music.asm`.

## How it works

- `src/intro.asm`: the scenes, the interrupts and the drawing code. One frame, PAL:
  - **line 244:** the band's 8 sprites; from line 248 the screen has 24 rows, so the bottom border
    stays open.
  - **lines 252/253:** a double IRQ; from line 254 the band loop runs with the side borders open.
  - **after the band (the epilog):** the scene's VIC registers and sprites come from a shadow copy
    that the main loop writes. The music player then runs.
  - **title only:** a split at line 122 (charset B and a blue background for the logo above it,
    charset A below).
- `src/player.asm`: three voices with an order list each. Per instrument: waveform, ADSR, pulse
  width and a pulse sweep that goes up and down, a pitch drop, a hard restart (the envelope runs down
  before the next note, so every attack is sharp), a delayed vibrato, and for the drums a first frame
  with its own waveform (a burst of noise before the body of the sound). Notes can glide into the
  next one; chords are played as an arpeggio (a new note every frame); voice 1 has a plucked
  low-pass filter. It counts rows, bars and sections. `hits` tells the intro which voices started a
  note in this frame. While voice 3's pattern is marked free, the intro plays its own notes and
  sound effects there.
- Memory: VIC bank 1 holds charset A $4000 (the city), charset B $4800 (the ROM font for codes 0-63;
  codes 64-255 are loaded per scene: the terminal, the robot hall or the logo), screens $5000/$5400,
  the band's sprites $5800 and the other sprites $5a00. Code starts at $0810 and data at $8000.
- NTSC: the band's expanded sprites run on past the raster wrap until line 34, so there the scene's
  sprite pointers are set at line 35 (their empty last rows hide the change) and the little robots
  of the title sit a bit lower.
