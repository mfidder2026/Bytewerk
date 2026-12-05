// =====================================================================
//  BYTEWERK - the intro: a story without words, told in seven scenes
//
//   0  a red light beats in the dark              THE MACHINE CITY SLEPT
//   1  the city at night, a slow pan              NOTHING MOVED FOR YEARS
//   2  a technician walks to a terminal           THEN A TECHNICIAN CAME
//   3  a little program; every line is a note    AND WROTE A LITTLE CODE
//   4  a robot wakes and dances to that tune      SOMETHING WOKE UP
//   5  windows light up on the beat, dawn comes   THE CITY BEGAN TO SING
//   6  the title over the city, robots march in the top border, a scroller
//
//  The music (player.asm, gen/music.asm) is the clock: every scene lasts a
//  number of bars, and the pictures react to the notes (the hits flags).
//  The captions are typed into the LED band in the bottom border, with the
//  side borders open (the band code and its delays come from step 0).
//
//  Memory: VIC bank 1 ($4000-$7fff)
//    $4000 charset A (the city)      $4800 charset B (ROM font 0-63; 64-255
//                                    loaded per scene: terminal, hall, logo)
//    $5000 / $5400 screens (double buffer for the pan)
//    $5800 the band's 8 sprites      $5a00 the other sprites (gen/gfx.asm)
//    $7fff 0 (the open border shows this byte)
//  Code from $0810, data from $8000. KERNAL off.
//
//  Command line: :LANG=EN or :LANG=NL (the texts), :START=n begins at
//  scene n (tests), :DPAL / :PPAL / :DNTSC / :PNTSC the band delays.
// =====================================================================

.encoding "screencode_upper"

.var LANG  = cmdLineVars.containsKey("LANG")  ? cmdLineVars.get("LANG") : "EN"
.errorif LANG != "EN" && LANG != "NL", "LANG must be EN or NL"
.var NL    = LANG == "NL"
.var START = cmdLineVars.containsKey("START") ? cmdLineVars.get("START").asNumber() : 0
.var DPAL  = cmdLineVars.containsKey("DPAL")  ? cmdLineVars.get("DPAL").asNumber()  : 88
.var PPAL  = cmdLineVars.containsKey("PPAL")  ? cmdLineVars.get("PPAL").asNumber()  : 19
.var DNTSC = cmdLineVars.containsKey("DNTSC") ? cmdLineVars.get("DNTSC").asNumber() : 89
.var PNTSC = cmdLineVars.containsKey("PNTSC") ? cmdLineVars.get("PNTSC").asNumber() : 20

.const LINEI = 244              // irqA: the band's sprites, then 24 rows from line 248
.const LINEA = 248
.const LINEB = 252              // the double IRQ: 252, then 253
.const BANDY = 255
.const BANDN = 42               // band lines PAL (254-295)
.const BANDNT = 24              // NTSC (254-262, 0-14)
.const BANDROW = 1              // the letters: sprite rows 1-8
.const SPLITLINE = 122          // title: logo (charset B) above, the city below

.const CSA = $4000
.const CSB = $4800
.const SCR0 = $5000
.const SCR1 = $5400
.const BANDSPR = $5800          // pointers $60-$67
.const ROW21 = $d800 + 21*40    // the pipe / the cable (colour RAM)

// zero page
.label za      = $02
.label zx      = $03
.label zy      = $04
.label frameF  = $05
.label ntsc    = $06
.label hits    = $07
.label p0      = $08
.label p1      = $0a
.label mpp     = $0c
.label mop     = $0e
.label mfl     = $10
.label mfh     = $12
.label mso     = $14
.label mi      = $15
.label mv      = $16
.label mt      = $17
.label scene   = $18
.label tLo     = $19            // frames in this scene
.label tHi     = $1a
.label hitsF   = $1b            // this frame's hits
.label fp      = $1c
.label dp      = $1e
.label sl      = $20            // the sky list (3 pointers)
.label shp     = $22
.label sr      = $24
.label t0      = $26
.label t1      = $27

// a delay of exactly n cycles (n >= 2)
.macro Delay(n) {
    .errorif n < 2, "Delay: at least 2 cycles"
    .var m = n
    .if (mod(m, 2) == 1) {
        bit $ea
        .eval m = m - 3
    }
    .for (var i = 0; i < m / 2; i++) {
        nop
    }
}

*=$8000 "Data"
#import "gen/gfx.asm"
#import "gen/music.asm"

BasicUpstart2(start)

*=$0810 "Code"
start:  sei
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #$33                // the ROM font (upper case, chars 0-63) to charset B
        sta $01
        ldx #0
!:      lda $d000,x
        sta CSB,x
        lda $d100,x
        sta CSB+$100,x
        inx
        bne !-
        lda #$35
        sta $01
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        jsr ntscCheck
        lda $dd00               // VIC bank 1
        and #$fc
        ora #2
        sta $dd00
        lda #0
        sta $7fff
        sta $d020
        sta $d021
        sta frameF
        ldx #31                 // keep the stars
!:      lda CSA+8,x
        sta starSave,x
        dex
        bpl !-
        lda #$ff
        sta $dc02               // keyboard: column 7 (space) selected, port 2 readable
        sta $d015               // all sprites on (the band needs all 8)
        lda #0
        sta $dc03
        lda #$7f
        sta $dc00
        lda #1
        sta fireOld
        lda #0
        sta front
        jsr setFront
        lda #<irqA
        sta $fffe
        lda #>irqA
        sta $ffff
        lda #LINEI
        sta $d012
        lda #$1b
        sta $d011
        lda #$01
        sta $d01a
        lda #START
restart:
        jsr mInit
        lda #$ff
        sta scene
        asl $d019
        cli

// ---------------------------------------------------------------------
main:   lda frameF
        beq main
        lda #0
        sta frameF
        sei
        lda hits
        sta hitsF
        lda #0
        sta hits
        cli
        lda $dc00               // fire (either port) or space: from the start
        and $dc01
        and #$10
        bne up
        lda fireOld
        bne held
        lda #1
        sta fireOld
        sei
        lda #0
        jmp restart
up:     lda #0
        sta fireOld
held:   lda mSect
        cmp scene
        beq !+
        jsr sceneInit
        jmp main
!:      inc tLo
        bne !+
        inc tHi
!:      ldx scene
        lda tickHi,x
        pha
        lda tickLo,x
        pha
        rts                     // -> the scene's tick, which returns to tickDone
tickDone:
        jsr caption
        lda needDraw            // the pan: the next column into the back screen
        beq main
        lda #0
        sta needDraw
        lda panC
        clc
        adc #1
        cmp #41
        bcs main
        pha
        lda front
        eor #1
        tax
        ldy scrHi,x
        pla
        jsr drawCity
        jmp main

nmi:    rti

// ---------------------------------------------------------------------
sceneInit: {
        lda mSect
        sta scene
        lda #0
        sta tLo
        sta tHi
        sta shMsb
        sta shMc
        sta shXe
        sta shYe
        sta shPri
        sta split
        sta pulseOn
        sta sh021
        ldx #7
!:      lda #SP_EMPTY
        sta shPtr,x
        lda #60
        sta shY,x
        lda #0
        sta shX,x
        dex
        bpl !-
        ldx scene               // the caption
        lda capLo,x
        sta capP
        lda capHi,x
        sta capP+1
        lda capCol,x
        sta bandSprCol
        lda #0
        sta capI
        sta capT
        jsr clearBand
        ldx #BANDN-1
!:      lda palCap,x
        sta bandCol,x
        dex
        bpl !-
        ldx scene
        lda initHi,x
        pha
        lda initLo,x
        pha
        rts
}

// ---------------------------------------------------------------------
// scene 0: a red light beats in the dark (the city is there, all black)
init0: {
        lda #0
        sta front
        jsr setFront
        lda #0
        ldy #>SCR0
        jsr drawCity
        lda #8
        jsr fillCol
        jsr starsOn
        lda #$d0
        sta sh016
        lda #0
        sta sh022
        sta sh023
        sta ledT
        lda #160                // the light, x- and y-expanded, in the middle
        sta shX
        lda #131
        sta shY
        lda #1
        sta shXe
        sta shYe
        rts
}
tick0: {
        lda hitsF
        and #1
        beq !+
        lda #12
        sta ledT
!:      lda #SP_LED0
        ldx #2
        ldy ledT
        beq set
        dec ledT
        lda #SP_LED1
        cpy #7
        bcc set
        ldx #10
set:    sta shPtr
        stx shCol
        jmp tickDone
}

// scene 1: the city at night, the lights come up, a slow pan to the right
init1: {
        lda #0
        sta front
        sta panC
        sta panX
        sta panX+1
        sta needDraw
        jsr setFront
        lda #0
        ldy #>SCR0
        jsr drawCity
        lda #1
        ldy #>SCR1
        jsr drawCity
        lda #8
        jsr fillCol
        jsr starsOn
        lda #$d0
        sta sh016
        lda #0
        sta sh022
        sta sh023
        rts
}
tick1: {
        lda tHi                 // the lights come up
        bne lit
        lda tLo
        lsr
        lsr
        lsr
        lsr
        cmp #4
        bcs lit
        tax
        lda fade22,x
        sta sh022
        lda fade23,x
        sta sh023
        jmp tw
lit:    lda #11
        sta sh022
        lda #12
        sta sh023
tw:     lda hitsF               // the pings: the stars twinkle
        and #4
        beq !+
        jsr twinkle
!:      lda tHi
        bne pan
        lda tLo
        cmp #64
        bcc out
pan:    jsr panTick
out:    jmp tickDone
}

panTick: {
        lda panX+1
        cmp #>320
        bne !+
        lda panX
        cmp #<320
        beq done
!:      lda tLo
        and #1
        bne done
        inc panX
        bne !+
        inc panX+1
!:      lda panX
        and #7
        cmp #1
        bne fine
        lda front               // the back screen (column panC+1) comes to the front
        eor #1
        sta front
        jsr setFront
        inc panC
        lda #1
        sta needDraw
fine:   lda panX                // x scroll: (-panX) & 7, 38 columns
        eor #$ff
        clc
        adc #1
        and #7
        ora #$d0
        sta sh016
        lda panX+1
        cmp #>320
        bne done
        lda panX
        cmp #<320
        bne done
        lda #$d8                // the end: 40 columns
        sta sh016
done:   rts
}

// scene 2: a technician with a lantern walks to the terminal
init2: {
        jsr cityStill
        lda #24
        sta techX
        lda #0
        sta techX+1
        sta glow
        sta techS
        lda #10
        sta sh025
        lda #11
        sta sh026
        lda #%00000010          // sprite 1 (the technician) multicolor
        sta shMc
        lda #8
        sta shCol+1
        lda #7
        sta shCol
        lda #190
        sta shY+1
        lda #193
        sta shY
        rts
}
tick2: {
        lda hitsF
        and #4
        beq !+
        jsr twinkle
!:      lda techX+1             // walking until x = 254
        bne there
        lda techX
        cmp #254
        bcs there
        inc techX
        lda tLo
        lsr
        lsr
        lsr
        and #3
        tax
        lda walkF,x
        sta shPtr+1
        jmp place
there:  lda #SP_TECH0
        sta shPtr+1
        lda glow
        bne place
        inc glow                // the terminal answers: its screen lights up
        jsr termGlow
        lda #SFX_BOOT
        jsr sfxRun
place:  jsr techPlace
        jmp tickDone
}

// the technician (sprite 1 or s) and the lantern (sprite 0 or s-1): techS = the lantern's sprite
techPlace: {
        lda tLo
        lsr
        lsr
        lsr
        and #1
        clc
        adc #SP_LANT0
        ldx techS
        sta shPtr,x
        lda techX
        ldy techX+1
        ldx techS
        inx
        jsr sprX16
        lda techX
        clc
        adc #9
        pha
        lda techX+1
        adc #0
        tay
        pla
        ldx techS
        jsr sprX16
        rts
}

// scene 3: the terminal; a program is typed, every line plays a note, then RUN
init3: {
        lda #<charsTerm
        ldy #>charsTerm
        jsr loadB
        lda #<termMap
        sta p0
        lda #>termMap
        sta p0+1
        lda #<termCol
        sta p1
        lda #>termCol
        sta p1+1
        jsr bScreen
        lda #0
        sta tState
        sta tLine
        sta tCol
        lda #30
        sta tWait
        lda #3
        sta curRow
        lda #5
        sta curCol
        rts
}
tick3: {
        lda tState              // the cursor blinks
        cmp #3
        beq !+
        lda curRow
        ldx curCol
        jsr cellPtr
        ldx #32
        lda tLo
        and #16
        beq cur
        ldx #CB_Q15
cur:    txa
        ldy #0
        sta (p0),y
!:      lda tWait
        beq act
        dec tWait
        jmp tickDone
act:    lda tState
        beq typing
        cmp #1
        bne !+
        jmp lineEnd
!:      cmp #2
        bne !+
        jmp run
!:      jmp tickDone

typing: ldx tLine               // the next character
        lda lineLo,x
        sta p1
        lda lineHi,x
        sta p1+1
        ldy tCol
        lda (p1),y
        bne key
        cpx #6                  // the end of a line
        beq ran
        lda #1
        sta tState
        lda #8
        sta tWait
        jmp tickDone
ran:    lda #32                 // RUN: the cursor goes, the program plays
        jsr putCur
        lda #2
        sta tState
        lda #0
        sta tRun
        lda #30
        sta tWait
        jmp tickDone
key:    pha
        lda curRow
        ldx curCol
        jsr cellPtr
        pla
        ldy #0
        sta (p0),y
        inc tCol
        inc curCol
        lda #SFX_CLICK          // a key click
        jsr sfxRun
        lda #4
        sta tWait
        jmp tickDone

lineEnd:
        ldx tLine               // the line plays its note
        lda lineNote,x
        ldy #I_BLIP
        ldx #10
        jsr sfxNote
        ldx tLine
        lda lineRow,x
        ldx #19
        jsr cellPtr
        lda #CB_NOTE
        ldy #0
        sta (p0),y
        lda #32
        jsr putCur
        inc tLine
        ldx tLine
        lda lineRow,x
        sta curRow
        lda #5
        sta curCol
        lda #0
        sta tCol
        sta tState
        lda #20
        cpx #6
        bne !+
        lda #40
!:      sta tWait
        jmp tickDone

run:    ldx tRun                // RUN: line by line, white, with its note
        beq !+
        lda lineRow-1,x
        ldy #5
        jsr rowColour
!:      ldx tRun
        cpx #6
        bne !+
        lda #3                  // done
        sta tState
        jmp tickDone
!:      lda lineRow,x
        ldy #1
        jsr rowColour
        ldx tRun
        lda lineNote,x
        ldy #I_BLIP
        ldx #8
        jsr sfxNote
        inc tRun
        lda #11
        sta tWait
        jmp tickDone
}

// C = 1 when this scene is 64 frames or more old
late: {
        lda tHi
        bne yes
        lda tLo
        cmp #64
        rts
yes:    sec
        rts
}

// A -> the cursor cell (curRow, curCol)
putCur: {
        pha
        lda curRow
        ldx curCol
        jsr cellPtr
        pla
        ldy #0
        sta (p0),y
        rts
}

// colour RAM of row A, columns 5-19 := Y
rowColour: {
        sty t0
        ldx #5
        jsr cellPtr
        lda p0+1                // screen -> colour RAM
        sec
        sbc frontHi
        clc
        adc #$d8
        sta p0+1
        lda t0
        ldy #14
!:      sta (p0),y
        dey
        bpl !-
        rts
}

// p0 = the front screen, row A, column X
cellPtr: {
        tay
        txa
        clc
        adc rowLo,y
        sta p0
        lda rowHi,y
        adc frontHi
        sta p0+1
        rts
}

// scene 4: the robot wakes; it hops on every note of the riff
init4: {
        lda #<charsRoom
        ldy #>charsRoom
        jsr loadB
        lda #<roomMap
        sta p0
        lda #>roomMap
        sta p0+1
        lda #<roomCol
        sta p1
        lda #>roomCol
        sta p1+1
        jsr bScreen
        lda #SFX_POWER          // the robot powers up
        jsr sfxRun
        lda #12
        sta sh025
        lda #11
        sta sh026
        lda #%00111100          // 2-5 robot (multicolor), 0 eyes, 1 antenna
        sta shMc
        lda #$3f
        sta shXe
        sta shYe
        ldx #3
!:      lda robX,x
        sta shX+2,x
        lda #SP_ROBTL
        clc
        adc robP,x
        sta shPtr+2,x
        lda #15
        sta shCol+2,x
        dex
        bpl !-
        lda #164
        sta shX
        lda #140
        sta shX+1
        lda #SP_EYE
        sta shPtr
        lda #SP_ANT
        sta shPtr+1
        lda #0
        sta shCol
        sta hopT
        sta flash
        lda #2
        sta shCol+1
        rts
}
tick4: {
        lda hitsF               // the riff: a hop and a flash of the eyes
        and #4
        beq !+
        jsr late
        bcc !+
        lda #7
        sta hopT
        lda #4
        sta flash
!:      lda hitsF               // the beat: the antenna, and energy in the cable
        and #1
        beq !+
        lda #6
        sta antT
        lda vIns
        cmp #I_KICK
        bne !+
        lda #39
        sta pulseX
        lda #22
        sta pulseEnd
        lda #1
        sta pulseOn
!:      lda tHi                 // the eyes: off, a flicker, then on
        bne on
        lda tLo
        cmp #40
        bcs !+
        lda #0
        beq eye
!:      cmp #64
        bcs !+
        lsr
        lsr
        and #7
        tax
        lda flick,x
        jmp eye
!:
on:     lda #3
        ldx flash
        beq eye
        dec flash
        lda #1
eye:    sta shCol
        lda #2                  // the antenna
        ldx antT
        beq !+
        dec antT
        lda #10
!:      sta shCol+1
        ldx hopT                // the hop
        beq !+
        dec hopT
!:      lda #111
        sec
        sbc hopTab,x
        sta shY
        sta shY+1
        sta shY+2
        sta shY+3
        clc
        adc #42
        sta shY+4
        sta shY+5
        lda tLo
        and #1
        bne !+
        jsr pulseTick
!:      jmp tickDone
}

// scene 5: the windows light up on the beat, the dawn comes, gears and smoke
init5: {
        jsr cityStill
        jsr termGlow
        lda #0
        sta winI
        sta stage
        sta skyN
        sta skyN+1
        sta gearF
        lda #3
        sta techS
        jsr techStill
        lda #0
        sta smokeS
        rts
}
tick5: {
        lda hitsF               // every note of the bass: 3 more windows
        and #1
        beq nw
        ldx #3
!:      ldy winI
        cpy #NWIN
        bcs nw
        jsr winOn
        inc winI
        dex
        bne !-
nw:     lda hitsF
        and #1
        beq !+
        lda vIns
        cmp #I_KICK
        bne !+
        lda #31                 // a kick: energy runs along the pipe
        sta pulseX
        lda #1
        sta pulseEnd
        lda #1
        sta pulseOn
!:      jsr pulseTick
        ldx sbar                // the dawn, in stages
        lda dawnAt,x
        cmp stage
        beq !+
        jsr newStage
!:      ldx #24
        jsr skyTick
        jsr gears
        jsr smoke
        jsr techPlace
        jmp tickDone
}

// scene 6: the title. The logo is built block by block over the city.
init6: {
        lda #<charsLogo
        ldy #>charsLogo
        jsr loadB
        jsr cityStill           // the city as scene 5 left it
        jsr termGlow
        ldy #0
!:      jsr winOn
        iny
        cpy #NWIN
        bne !-
        lda #3
        jsr newStage
!:      ldx #0
        jsr skyTick
        lda skyN
        ora skyN+1
        bne !-
        lda #15
        sta sh023
        lda #0                  // rows 0-8: empty, the logo's colours
        jsr cellPtrRow0
        ldy #0
!:      lda #32
        sta (p0),y
        lda logoCol,y
        sta $d800,y
        iny
        bne !-
!:      lda #32
        sta (p1),y
        lda logoCol+256,y
        sta $d900,y
        iny
        cpy #360-256
        bne !-
        lda #0
        sta logoI
        sta miniX
        sta miniX+1
        sta miniF
        lda #1
        sta split
        lda frontD18
        ora #2
        sta sh018
        lda #6
        sta sh021
        lda #1
        sta sh025
        lda #0
        sta sh026
        lda #%00011111          // 0-4: the little robots (multicolor)
        sta shMc
        lda #%11100000          // 5-7: smoke, behind the logo
        sta shPri
        ldx #4
miniY:  lda #30                 // NTSC: under the tail of the band's sprites
        ldy ntsc
        beq !+
        lda #48
!:      sta shY,x
        lda miniCol,x
        sta shCol,x
        dex
        bpl miniY
        lda #5
        sta smokeS
        ldx #BANDN-1            // the band: colour bars, a scroller
!:      lda palBars,x
        sta bandCol,x
        dex
        bpl !-
        lda #0
        sta bitsLeft
        sta msgI
        rts
}
tick6: {
        lda logoI               // the logo: 2 blocks a frame
        cmp #NLOGO
        bcs shine
        jsr logoBlock
        jsr logoBlock
        lda logoI
        cmp #NLOGO
        bcc robots
        lda #8                  // complete: the line under it
        ldx #0
        jsr cellPtr
        ldy #39
!:      lda subText,y
        sta (p0),y
        dey
        bpl !-
        jmp robots
shine:  lda tLo                 // then a shine runs over it now and then
        and #$7f
        cmp #40
        bcs robots
        tax
        jsr shineCol
robots: lda hitsF
        and #1
        beq !+
        lda miniF
        eor #1
        sta miniF
!:      lda tLo                 // on, 1 pixel every 2 frames, 0-399
        and #1
        bne mpos
        inc miniX
        bne !+
        inc miniX+1
!:      lda miniX+1
        beq mpos
        lda miniX
        cmp #144
        bne mpos
        lda #0
        sta miniX
        sta miniX+1
mpos:   ldx #4
mloop:  stx t1
        lda miniF
        clc
        adc #SP_MINI0
        sta shPtr,x
        lda miniX               // x = (miniX + i * 80) mod 400
        clc
        adc miniOffL,x
        sta t0
        lda miniX+1
        adc miniOffH,x
        tay
        cpy #2
        bcs sub
        cpy #1
        bcc ok
        lda t0
        cmp #144
        bcc ok
sub:    lda t0
        sec
        sbc #144
        sta t0
        tya
        sbc #1
        tay
ok:     lda t0
        ldx t1
        jsr sprX16
        ldx t1
        dex
        bpl mloop
        jsr gears
        jsr smoke
        lda tLo                 // the bars move
        and #1
        bne !+
        jsr rotBars
!:      jsr scroll
        jmp tickDone
}

// ---------------------------------------------------------------------
// the shared pieces of the scenes

// the city as a still picture (columns 40-79), night colours
cityStill: {
        lda #40
        ldy frontHi
        jsr drawCity
        lda #8
        jsr fillCol
        jsr starsOn
        lda frontD18
        sta sh018
        lda #$d8
        sta sh016
        lda #11
        sta sh022
        lda #12
        sta sh023
        rts
}

// the screen of a charset B scene: map p0, colours p1
bScreen: {
        lda #0
        sta t0
        lda frontHi
        sta t1
        jsr copy1000
        lda p1
        sta p0
        lda p1+1
        sta p0+1
        lda #0
        sta t0
        lda #$d8
        sta t1
        jsr copy1000
        lda frontD18
        ora #2
        sta sh018
        lda #$d8
        sta sh016
        lda #11
        sta sh022
        lda #12
        sta sh023
        rts
}

// charset B, characters 64-255 (1536 bytes) from A (lo) / Y (hi)
loadB: {
        sta p0
        sty p0+1
        lda #<[CSB + 64*8]
        sta t0
        lda #>[CSB + 64*8]
        sta t1
        ldx #6
        ldy #0
!:      lda (p0),y
        sta (t0),y
        iny
        bne !-
        inc p0+1
        inc t1
        dex
        bne !-
        rts
}

// 1000 bytes from p0 to (t0/t1)
copy1000: {
        ldx #3
        ldy #0
!:      lda (p0),y
        sta (t0),y
        iny
        bne !-
        inc p0+1
        inc t1
        dex
        bne !-
!:      lda (p0),y
        sta (t0),y
        iny
        cpy #232
        bne !-
        rts
}

fillCol: {
        ldx #0
!:      sta $d800,x
        sta $d900,x
        sta $da00,x
        sta $dae8,x
        inx
        bne !-
        rts
}

setFront: {
        ldx front
        lda scrHi,x
        sta frontHi
        lda scrD18,x
        sta frontD18
        sta sh018
        rts
}

// p0 = the front screen, p1 = p0 + 256
cellPtrRow0: {
        lda #0
        sta p0
        sta p1
        lda frontHi
        sta p0+1
        sta p1+1
        inc p1+1
        rts
}

// the terminal booth's screen glows green
termGlow: {
        ldx #NTERM*2-2
!:      lda termOff,x
        sta p0
        lda termOff+1,x
        sta p0+1
        lda #8+5
        ldy #0
        sta (p0),y
        dex
        dex
        bpl !-
        rts
}

// window Y lights up
winOn: {
        lda winLo,y
        sta p0
        lda winHi,y
        sta p0+1
        lda winCol,y
        sty t0
        ldy #0
        sta (p0),y
        ldy t0
        rts
}

// the technician standing at the terminal (sprites techS = lantern, techS+1)
techStill: {
        lda #254
        sta techX
        lda #0
        sta techX+1
        lda #10
        sta sh025
        lda #11
        sta sh026
        ldx techS
        lda #7
        sta shCol,x
        lda #193
        sta shY,x
        lda #8
        sta shCol+1,x
        lda #190
        sta shY+1,x
        lda #SP_TECH0
        sta shPtr+1,x
        lda bit8+1,x
        ora shMc
        sta shMc
        rts
}

// sprite X: x = A (lo) + Y (hi)
sprX16: {
        sta shX,x
        lda bit8,x
        cpy #0
        beq lo
        ora shMsb
        sta shMsb
        rts
lo:     eor #$ff
        and shMsb
        sta shMsb
        rts
}

// the dawn: stage A; paint the sky from the top down
newStage: {
        sta stage
        tax
        lda mul22,x
        sta stageOff
        lda #<skyLo
        sta sl
        lda #>skyLo
        sta sl+1
        lda #<skyHi
        sta shp
        lda #>skyHi
        sta shp+1
        lda #<skyRow
        sta sr
        lda #>skyRow
        sta sr+1
        lda #<NSKY
        sta skyN
        lda #>NSKY
        sta skyN+1
        cpx #2                  // stage 2: the stars fade, the light is brighter
        bcc !+
        jsr starsOff
        lda #15
        sta sh023
!:      rts
}

// X cells of the sky (0: all)
skyTick: {
        lda skyN
        ora skyN+1
        beq done
        ldy #0
        lda (sl),y
        sta p0
        lda (shp),y
        sta p0+1
        lda (sr),y
        clc
        adc stageOff
        tay
        lda dawnTab,y
        ldy #0
        sta (p0),y
        inc sl
        bne !+
        inc sl+1
!:      inc shp
        bne !+
        inc shp+1
!:      inc sr
        bne !+
        inc sr+1
!:      lda skyN
        bne !+
        dec skyN+1
!:      dec skyN
        dex
        bne skyTick
done:   rts
}

// the gear turns (a new frame every 6 frames)
gears: {
        lda tLo
        and #7
        bne done
        lda gearF
        clc
        adc #1
        and #3
        sta gearF
        tax
        lda gearOff,x
        tax
        ldy #0
!:      lda gearFrames,x
        sta CSA + GEAR0*8,y
        inx
        iny
        cpy #72
        bne !-
done:   rts
}

// smoke from 3 chimneys: sprites smokeS..smokeS+2
smoke: {
        ldx #2
loop:   stx t1
        lda tLo
        lsr
        clc
        adc smkPh,x
        and #63
        sta t0
        txa
        clc
        adc smokeS
        tay                     // Y: the sprite
        ldx #12
        lda t0
        cmp #32
        lda #SP_SMOKE0
        bcc !+
        lda #SP_SMOKE1
        ldx #11
!:      sta shPtr,y
        txa
        sta shCol,y
        ldx t1
        lda t0
        lsr
        sta mt
        lda smokeY,x
        sec
        sbc mt
        sta shY,y
        lda t0
        lsr
        lsr
        lsr
        lsr
        clc
        adc smokeX,x
        sta shX,y
        ldx t1
        dex
        bpl loop
        rts
}

// energy runs from pulseX down to pulseEnd along row 21 (cable / pipe)
pulseTick: {
        lda pulseOn
        beq done
        ldx pulseX
        lda #8
        sta ROW21+2,x
        lda #8+7
        sta ROW21+1,x
        lda #8+1
        sta ROW21,x
        cpx pulseEnd
        bne !+
        lda #8                  // the end: out
        sta ROW21,x
        sta ROW21+1,x
        lda #0
        sta pulseOn
        rts
!:      dec pulseX
done:   rts
}

// the stars twinkle: one of the 4 star characters goes dark for a while
twinkle: {
        jsr starsOn
        inc starK
        lda starK
        and #3
        asl
        asl
        asl
        tax
        ldy #8
        lda #$ff
!:      sta CSA+8,x
        inx
        dey
        bne !-
        rts
}
starsOn: {
        ldx #31
!:      lda starSave,x
        sta CSA+8,x
        dex
        bpl !-
        rts
}
starsOff: {
        ldx #39                 // the 4 stars and the big one: sky
        lda #$ff
!:      sta CSA+8,x
        dex
        bpl !-
        rts
}

// one block of the logo
logoBlock: {
        ldx logoI
        cpx #NLOGO
        bcs done
        lda logoLo,x
        sta p0
        sta p1
        lda logoHi,x
        clc
        adc #>logoMap
        sta t0
        lda logoHi,x
        clc
        adc frontHi
        sta p1+1
        lda p0
        clc
        adc #<logoMap
        sta p0
        lda t0
        adc #0
        sta p0+1
        ldy #0
        lda (p0),y
        sta (p1),y
        inc logoI
done:   rts
}

// the shine: column X of the logo white, column X-1 back
shineCol: {
        .for (var r = 2; r < 8; r++) {
            lda #8+1
            cpx #40
            bcs !+
            sta $d800 + r*40,x
!:          cpx #0
            beq !+
            lda logoCol + r*40 - 1,x
            sta $d800 + r*40 - 1,x
!:
        }
        rts
}

rotBars: {
        ldx #BANDN-1
        lda bandCol+BANDN-1
        pha
!:      lda bandCol-1,x
        sta bandCol,x
        dex
        bne !-
        pla
        sta bandCol
        rts
}

// ---------------------------------------------------------------------
// the LED band

// a caption: one letter every 3 frames
caption: {
        lda scene
        cmp #6
        beq done
        lda capI
        cmp #24
        bcs done
        inc capT
        lda capT
        cmp #3
        bcc done
        lda #0
        sta capT
        lda capP
        sta p1
        lda capP+1
        sta p1+1
        ldy capI
        lda (p1),y
        ldx capI
        jsr bandChar
        inc capI
done:   rts
}

// letter A at position X (0-23) of the band
bandChar: {
        jsr fontPtr
        lda chOffL,x
        sta dp
        lda chOffH,x
        sta dp+1
        ldx #0
!:      txa
        tay
        lda (fp),y
        ldy r3,x
        sta (dp),y
        inx
        cpx #8
        bne !-
        rts
}

clearBand: {
        lda #0
        tax
!:      sta BANDSPR,x
        sta BANDSPR+$100,x
        inx
        bne !-
        rts
}

// fp = the font (charset B) of screen code A
fontPtr: {
        sta fp
        lda #0
        sta fp+1
        asl fp
        rol fp+1
        asl fp
        rol fp+1
        asl fp
        rol fp+1
        lda fp+1
        clc
        adc #>CSB
        sta fp+1
        rts
}

// the title's scroller: one bit (2 pixels) to the left per frame
scroll: {
        lda bitsLeft
        bne go
        ldy msgI
        lda message,y
        bne !+
        ldy #0
        sty msgI
        lda message
!:      inc msgI
        jsr fontPtr
        ldy #7
!:      lda (fp),y
        sta cur,y
        dey
        bpl !-
        lda #8
        sta bitsLeft
go:     dec bitsLeft
    .for (var r = 0; r < 8; r++) {
        asl cur+r
        .for (var s = 7; s >= 0; s--) {
            .for (var b = 2; b >= 0; b--) {
                rol BANDSPR + s*64 + (BANDROW+r)*3 + b
            }
        }
    }
        rts
}

// ---------------------------------------------------------------------
.function opSrc(r) {
    .if (r < 9) .return drawCity.loopA + 6*r + 1
    .if (r < 17) .return drawCity.loopB + 6*(r-9) + 1
    .return drawCity.loopC + 6*(r-17) + 1
}
.function opDst(r) {
    .return opSrc(r) + 3
}

// the city, columns A..A+39, all 25 rows, to the screen at Y*256
// (the copy loops are patched: source column and target screen)
drawCity: {
        sta dcCol
        sty dcScr
    .for (var r = 0; r < 25; r++) {
        lda #<[cityMap + r*80]
        clc
        adc dcCol
        sta opSrc(r)
        lda #>[cityMap + r*80]
        adc #0
        sta opSrc(r) + 1
        lda dcScr
        clc
        adc #>[r*40]
        sta opDst(r) + 1
    }
        ldx #39
loopA:
    .for (var r = 0; r < 9; r++) {
        lda cityMap + r*80,x
        sta SCR0 + r*40,x
    }
        dex
        bpl loopA
        ldx #39
loopB:
    .for (var r = 9; r < 17; r++) {
        lda cityMap + r*80,x
        sta SCR0 + r*40,x
    }
        dex
        bpl loopB
        ldx #39
loopC:
    .for (var r = 17; r < 25; r++) {
        lda cityMap + r*80,x
        sta SCR0 + r*40,x
    }
        dex
        bpl loopC
        rts
}
// PAL or NTSC: raster line 264 and up exist only on PAL
ntscCheck: {
        lda #0
        sta ntsc
!:      lda $d011
        bmi !-
!:      lda $d011
        bpl !-
!:      lda $d012
        cmp #$08
        bcs pal
        lda $d011
        bmi !-
        lda #1
        sta ntsc
pal:    rts
}

// ---------------------------------------------------------------------
// the interrupts

// line 244: the band's sprites; 24 rows at line 248 (the bottom border stays open)
irqA: {
        sta za
        stx zx
        sty zy
        lda #BANDY
    .for (var i = 0; i < 8; i++) {
        sta $d001 + i*2
    }
        lda bandSprCol
    .for (var i = 0; i < 8; i++) {
        sta $d027 + i
    }
    .for (var i = 0; i < 8; i++) {
        lda #BANDSPR/64 - $100 + i
        sta SCR0 + $3f8 + i
        sta SCR1 + $3f8 + i
    }
    .for (var i = 0; i < 8; i++) {
        lda #<[i*48]
        sta $d000 + i*2
    }
        lda #$c0
        sta $d010
        lda #$ff
        sta $d017
        sta $d01d
        lda #0
        sta $d01c
        sta $d01b
        lda #$d8
        sta $d016
!:      lda $d012
        cmp #LINEA
        bcc !-
        lda #$13                // 24 rows
        sta $d011
        lda #<irqB1
        sta $fffe
        lda #>irqB1
        sta $ffff
        lda #LINEB
        sta $d012
        asl $d019
        lda za
        ldx zx
        ldy zy
        rti
}

// line 252: the first half of the double IRQ
irqB1: {
        sta za
        stx zx
        sty zy
        lda #<irqB2
        sta $fffe
        lda #>irqB2
        sta $ffff
        inc $d012
        asl $d019
        tsx
        cli
        .for (var i = 0; i < 32; i++) {
            nop
        }
        jmp *
}

// the scene's sprite pointers
setPtrs: {
    .for (var i = 0; i < 8; i++) {
        lda shPtr + i
        sta SCR0 + $3f8 + i
        sta SCR1 + $3f8 + i
    }
        rts
}

// NTSC, line 35: the scene's sprite pointers, then the next interrupt
irqOn: {
        sta za
        jsr setPtrs
        lda nextL
        sta $fffe
        lda nextH
        sta $ffff
        lda nextY
        sta $d012
        asl $d019
        lda za
        rti
}

// the title: the city below line 122
irqSplit: {
        sta za
        lda splitD18
        sta $d018
        lda #0
        sta $d021
        lda #<irqA
        sta $fffe
        lda #>irqA
        sta $ffff
        lda #LINEI
        sta $d012
        asl $d019
        lda za
        rti
}

.align $100
// line 253, 0-1 cycle after its start: the LED band
irqB2: {
        txs
        lda ntsc
        bne nt
        Band(DPAL, PPAL, BANDN)
        jmp done
nt:     Band(DNTSC, PNTSC, BANDNT)
done:   lda #0
        sta $d021
        lda #$1b
        sta $d011
        jmp epilog
}
.errorif floor(irqB2/256) != floor(*/256), "irqB2 must stay in one page (branch timing)"

.macro Band(D, P, N) {
        Delay(D)
        ldx #0
loop:   lda bandCol,x
        Delay(P)
        dec $d016
        sta $d021
        inc $d016
        inx
        cpx #N
        bne loop
}

// after the band: the scene's sprites and registers, the music
epilog: {
    .for (var i = 0; i < 8; i++) {
        lda shY + i
        sta $d001 + i*2
        lda shX + i
        sta $d000 + i*2
    }
        lda shMsb
        sta $d010
        lda ntsc                // NTSC: the pointers at line 35 (irqOn)
        bne !+
        jsr setPtrs
!:
    .for (var i = 0; i < 8; i++) {
        lda shCol + i
        sta $d027 + i
    }
        lda shMc
        sta $d01c
        lda shXe
        sta $d01d
        lda shYe
        sta $d017
        lda shPri
        sta $d01b
        lda sh025
        sta $d025
        lda sh026
        sta $d026
        lda sh016
        sta $d016
        lda sh018
        sta $d018
        lda sh021
        sta $d021
        lda sh022
        sta $d022
        lda sh023
        sta $d023
        lda split
        beq !+
        lda frontD18            // the split: charset A below
        sta splitD18
        lda #<irqSplit
        ldx #>irqSplit
        ldy #SPLITLINE
        bne set
!:      lda #<irqA
        ldx #>irqA
        ldy #LINEI
set:    sta $fffe
        stx $ffff
        sty $d012
        lda ntsc                // NTSC: the band's sprites run on to line 34 (after the
        beq !+                  // raster wrap); their empty last rows stay until line 35
        lda $fffe
        sta nextL
        lda $ffff
        sta nextH
        sty nextY
        lda #<irqOn
        sta $fffe
        lda #>irqOn
        sta $ffff
        lda #35
        sta $d012
!:      asl $d019
        inc frameF
        jsr mTick
        lda za
        ldx zx
        ldy zy
        rti
}

#import "player.asm"

// ---------------------------------------------------------------------
// tables and variables
initLo: .byte <[init0-1], <[init1-1], <[init2-1], <[init3-1], <[init4-1], <[init5-1], <[init6-1]
initHi: .byte >[init0-1], >[init1-1], >[init2-1], >[init3-1], >[init4-1], >[init5-1], >[init6-1]
tickLo: .byte <[tick0-1], <[tick1-1], <[tick2-1], <[tick3-1], <[tick4-1], <[tick5-1], <[tick6-1]
tickHi: .byte >[tick0-1], >[tick1-1], >[tick2-1], >[tick3-1], >[tick4-1], >[tick5-1], >[tick6-1]
scrHi:  .byte >SCR0, >SCR1
scrD18: .byte $40, $50          // charset A; | 2 for charset B
fade22: .byte 0, 0, 11, 11
fade23: .byte 0, 11, 11, 12
walkF:  .byte SP_TECH1, SP_TECH2, SP_TECH3, SP_TECH0
robX:   .byte 136, 184, 136, 184
robP:   .byte 0, 1, 2, 3
hopTab: .byte 0, 1, 3, 5, 6, 5, 3, 1
flick:  .byte 11, 0, 12, 0, 15, 11, 1, 3
dawnAt: .byte 0, 1, 1, 2, 2, 3, 3, 3
mul22:  .byte 0, 22, 44, 66
gearOff: .byte 0, 72, 144, 216
smkPh:  .byte 0, 21, 42
miniOffL: .byte <0, <80, <160, <240, <320
miniOffH: .byte >0, >80, >160, >240, >320
miniCol: .byte 5, 3, 7, 10, 14
bit8:   .byte 1, 2, 4, 8, 16, 32, 64, 128
rowLo:  .fill 25, <[i*40]
rowHi:  .fill 25, >[i*40]
chOffL: .fill 24, <[BANDSPR + floor(i/3)*64 + mod(i, 3) + BANDROW*3]
chOffH: .fill 24, >[BANDSPR + floor(i/3)*64 + mod(i, 3) + BANDROW*3]
r3:     .fill 8, i*3
capCol: .byte 2, 14, 7, 5, 3, 7, 7

// the program in the terminal: the notes of the riff (A4 C5 E5 A5 G5 E5)
lineLo: .byte <l0, <l1, <l2, <l3, <l4, <l5, <l6
lineHi: .byte >l0, >l1, >l2, >l3, >l4, >l5, >l6
lineRow: .byte 3, 4, 5, 6, 7, 8, 10
lineNote: .byte 69-11, 72-11, 76-11, 81-11, 79-11, 76-11
.macro Line(s) {
    .text s
    .byte 0
}
// T(english, dutch): the text of this version
.function T(en, nl) {
    .return NL ? nl : en
}
l0:     Line(T("10 MOVE", "10 STAP"))
l1:     Line(T("20 MOVE", "20 STAP"))
l2:     Line(T("30 TURN R", "30 DRAAI R"))
l3:     Line(T("40 GRAB", "40 PAK"))
l4:     Line(T("50 MOVE", "50 STAP"))
l5:     Line(T("60 DROP", "60 LAAT LOS"))
l6:     Line(T("RUN", "START"))

// a text centred in w characters
.macro Centre(s, w) {
    .errorif s.size() > w, "too long for " + w + " characters: " + s
    .var l = floor((w - s.size()) / 2)
    .fill l, $20
    .text s
    .fill w - l - s.size(), $20
}
.macro Cap(s) {
    Centre(s, 24)
}
capLo:  .byte <c0, <c1, <c2, <c3, <c4, <c5, <c5
capHi:  .byte >c0, >c1, >c2, >c3, >c4, >c5, >c5
c0:     Cap(T("THE MACHINE CITY SLEPT", "DE MACHINESTAD SLIEP"))
c1:     Cap(T("NOTHING MOVED FOR YEARS", "JARENLANG BEWOOG NIETS"))
c2:     Cap(T("THEN A TECHNICIAN CAME", "TOEN KWAM EEN TECHNICUS"))
c3:     Cap(T("AND WROTE A LITTLE CODE", "EN SCHREEF WAT CODE"))
c4:     Cap(T("SOMETHING WOKE UP", "IETS WERD WAKKER"))
c5:     Cap(T("THE CITY BEGAN TO SING", "DE STAD BEGON TE ZINGEN"))
subText: Centre(T("A GAME ABOUT CODE THAT SINGS", "EEN SPEL OVER CODE DIE ZINGT"), 40)
message:
        .text T("BYTEWERK  -  A GAME ABOUT CODE THAT SINGS  -  ", "BYTEWERK  -  EEN SPEL OVER CODE DIE ZINGT  -  ")
        .text T("WRITE A LITTLE PROGRAM, HEAR IT PLAY, WAKE THE MACHINE CITY  -  ", "SCHRIJF EEN KLEIN PROGRAMMA, HOOR HET SPELEN, WEK DE MACHINESTAD  -  ")
        .text T("PRESS FIRE OR SPACE TO WATCH THE STORY AGAIN  -  ", "DRUK OP VUUR OF SPATIE VOOR HET VERHAAL OPNIEUW  -  ")
        .byte 0

// the band: a quiet frame for the captions, colour bars for the title
palCap: .byte 0, 11, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 11, 0
        .fill BANDN - 22, 0
palBars:
        .byte 6, 6, 14, 14, 3, 3, 1, 1, 3, 3, 14, 14, 6, 6, 11, 11
        .byte 4, 4, 10, 10, 7, 7, 1, 1, 7, 7, 10, 10, 4, 4, 11, 11
        .byte 9, 9, 8, 8, 7, 7, 8, 8, 9, 9

// variables
fireOld: .byte 0
nextL:   .byte 0
nextH:   .byte 0
nextY:   .byte 0
front:   .byte 0
frontHi: .byte 0
frontD18: .byte 0
splitD18: .byte 0
split:   .byte 0
needDraw: .byte 0
panX:    .word 0
panC:    .byte 0
dcCol:   .byte 0
dcScr:   .byte 0
ledT:    .byte 0
techX:   .word 0
techS:   .byte 0
glow:    .byte 0
tState:  .byte 0
tLine:   .byte 0
tCol:    .byte 0
tWait:   .byte 0
tRun:    .byte 0
curRow:  .byte 0
curCol:  .byte 0
hopT:    .byte 0
flash:   .byte 0
antT:    .byte 0
pulseOn: .byte 0
pulseX:  .byte 0
pulseEnd: .byte 0
winI:    .byte 0
stage:   .byte 0
stageOff: .byte 0
skyN:    .word 0
gearF:   .byte 0
smokeS:  .byte 0
starK:   .byte 0
logoI:   .byte 0
miniX:   .word 0
miniF:   .byte 0
capP:    .word 0
capI:    .byte 0
capT:    .byte 0
bitsLeft: .byte 0
msgI:    .byte 0
cur:     .fill 8, 0
starSave: .fill 32, 0
bandSprCol: .byte 7
// the VIC shadow (written by the epilog every frame)
shX:     .fill 8, 0
shY:     .fill 8, 0
shPtr:   .fill 8, 0
shCol:   .fill 8, 0
shMsb:   .byte 0
shMc:    .byte 0
shXe:    .byte 0
shYe:    .byte 0
shPri:   .byte 0
sh016:   .byte $d8
sh018:   .byte $40
sh021:   .byte 0
sh022:   .byte 0
sh023:   .byte 0
sh025:   .byte 0
sh026:   .byte 0

.align $100
bandCol: .fill BANDN, 0
.errorif floor(bandCol/256) != floor((bandCol+BANDN-1)/256), "bandCol in one page"
.errorif * > $4000, "the code runs into the graphics"

// ---------------------------------------------------------------------
// the graphics (VIC bank 1)
*=CSA "CharsetA"
        CharsetA()
*=$5a00 "Sprites"
        Sprites()
