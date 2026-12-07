// =====================================================================
//  BYTEWERK - step 1: the robot VM and the program editor
//
//  The screen: the task on top, the room (tiles of 2 x 2 characters) on
//  the left, the program (16 lines) on the right, the counts below it.
//  The top border shows the status strip and the puzzle's name (the same
//  8 sprites twice on PAL), the bottom border
//  the LED band (see src/bordertest.asm, step 0) with help or the result.
//
//  The VM does exactly what tools/vm.py does; tools/vmtest.py checks that
//  in VICE through testCmd (see testHook).
//
//  Memory (VIC bank 0): screen $0400, code $0810-$1fff, sprites $2000-$23ff,
//  characters $3000 (0-63 the font, 64-127 small characters, 128-179 the
//  multicolour tiles: tools/tiles.py), data $4000.
// =====================================================================

.encoding "screencode_upper"
#import "gen/tiles.asm"
#import "gen/font.asm"

// the band's delays (tools/tune.py): D before the first line, P in the line loop
.var DPAL  = cmdLineVars.containsKey("DPAL")  ? cmdLineVars.get("DPAL").asNumber()  : 88
.var PPAL  = cmdLineVars.containsKey("PPAL")  ? cmdLineVars.get("PPAL").asNumber()  : 19
.var DNTSC = cmdLineVars.containsKey("DNTSC") ? cmdLineVars.get("DNTSC").asNumber() : 89
.var PNTSC = cmdLineVars.containsKey("PNTSC") ? cmdLineVars.get("PNTSC").asNumber() : 20
.var SPRX  = cmdLineVars.containsKey("SPRX")  ? cmdLineVars.get("SPRX").asNumber()  : 0

.const LINEA = 249              // 24 rows here: the bottom border stays open
.const LINEB = 252              // the double IRQ: 252, then 253
.const BANDY = 255              // the LED band's sprites (y-expanded: 42 lines)
.const BANDN = 42               // lines in the loop: 254-295 (PAL)
.const BANDNT = 24              // NTSC: 254-262 and 0-14
.const TOPY  = 34               // the name strip in the top border (letters: lines 40-47)
.const LINEON = 35              // NTSC: the band's sprites run on to line 34, the name's pointers after it
.const BANDROW = 1              // the band's letters: sprite rows 1-8

.const SPRMSB = [SPRX + 6*48 > 255 ? $40 : 0] | [SPRX + 7*48 > 255 ? $80 : 0]
.const SPRBAND = $2000          // 8 sprites, pointers $80-$87
.const SPRTOP  = $2200          // 8 sprites, pointers $88-$8f
.const SPRSTAT = $3600          // the status strip: 8 sprites, pointers $d8-$df
.const STATY = 12               // PAL: the status strip (rows 6-15: lines 19-28)
.const TOPLINE = 29             // PAL: then the same sprites for the name
.const BAR0 = 53                // the copper bars in the side borders: lines 53, 57, ... 245 (never a bad line)
.const NBARS = 49
.const SPREMPTY = $2400         // an empty sprite (pointer $90): NTSC, after the band
.const FONT    = $3000
.const SCREEN  = $0400

// the VM (tools/vm.py)
.const MAXSTEPS = 999
.const RUNNING = 0
.const SOLVED  = 1
.const FAILED  = 2
.const TOOLONG = 3

// the modes of the game
.const EDIT = 0
.const RUN  = 1
.const FAST = 2
.const STEP = 3
.const DONE = 4
.const CARD = 5                 // the zone's card
.const TITLE = 6
.const HELP = 7
.const ENDM = 8                 // the end
.const WSHOP = 9                // the workshop: building a room
.const CODEM = 10               // the workshop's room code
.const WSKEYS = 17              // its lines of keys (txtWsKeys)
.const LAYERMAX = 32            // the program's melody after a solution: at most 32 eighths (2 bars)
.const LAYERWAIT = 8            // eighths before it starts (the fanfare)
.const FASTSTEPS = 3            // steps per frame in FAST

// key codes (CIA 1: row bit of $dc00 * 8 + column bit of $dc01)
.const K_DEL = 0
.const K_RIGHT = 2
.const K_F7 = 3
.const K_F1 = 4
.const K_F3 = 5
.const K_F5 = 6
.const K_DOWN = 7
.const K_PLUS = 40
.const K_MINUS = 43
.const K_HOME = 51
.const K_N = 39
.const K_P = 41
.const K_SPACE = 60
.const K_RETURN = 1
.const K_TIP = 55               // the key with / and ?: a tip
.const K_C = 20
.const K_STOP = 63
.const SHIFT = $80

// the screen layout
.const PROGROW = 2              // the program: rows 2-17
.const PROGCOL = 23             // column 23 the marker, 24-39 the line
.const TB_L = 6                 // the title's robot walks columns 6 ... 32 (the lift at 4, the crate at 34)
.const TB_R = 32
// text colours: 0-7 only (the screen is in multicolour mode, where colour RAM 8-15 makes a multicolour character)
.const C_LINE = 1               // a program line
.const C_NUM = 3                // its number
.const C_HEAD = 3               // the panel's labels
.const C_DIM = 6                // the empty lines, the keys
.const C_CURSOR = 7
.const C_PC = 5

.const NSLOT = 40                // puzzles BYTEWERK.SAV has room for

// a puzzle's record (tools/levels.py): the head, name, task, two reference solutions, then the room (LV_CELLS:
// lvW * lvH cells, row by row, each grid | item * 4)
.const LVHEAD = 14
.const LV_NAME = 14
.const LV_TASK = 38
.const LV_SOLA = 78
.const LV_SOLB = 110

// zero page
.label za      = $02
.label zx      = $03
.label zy      = $04
.label frame   = $05
.label ntsc    = $06
.label tp      = $07            // 2: text
.label bp      = $09            // 2: sprite base
.label fp      = $0b            // 2: font
.label dp      = $0d            // 2: sprite data
.label ci      = $0f
.label bitsLeft = $10
.label msgI    = $11
.label cur     = $12            // 8: the character coming in
.label tick    = $1a
.label sp      = $1b            // 2: screen
.label cp      = $1d            // 2: colour RAM
.label lp      = $1f            // 2: the level's data
.label t0      = $21
.label t1      = $22
.label t2      = $23
.label t3      = $24
.label colr    = $25
.label num     = $26            // 2
.label msgP    = $28            // 2: the band's text
.label op      = $2a
.label arg     = $2b
.label ahead   = $2c
.label gp      = $2d            // 2: the level's room (its cells)
.label cx      = $31
.label jv      = $32            // 2: the jump to an instruction
.label dirty   = $34
.label markLine = $35
.label markCol = $36
.label key     = $37
.label snd     = $38            // the robot's last sound (SND_...)
.label tg      = $39            // isGoal: the item
.label pp      = $3a            // 2: the program of the robot that runs
.label amax    = $3c            // argLine: the largest argument
.label mel     = $3d            // 2: a puzzle's melody
// the player (intro/src/player.asm)
.label mpp     = $40
.label mop     = $42
.label mfl     = $44
.label mfh     = $46
.label mso     = $48
.label mi      = $49
.label mv      = $4a
.label mt      = $4b
.label hits    = $4c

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

// dst = src + n (16 bits)
.macro AddPtr(src, n, dst) {
        lda src
        clc
        adc #<n
        sta dst
        lda src+1
        adc #>n
        sta dst+1
}

// sp / cp = row, column
.macro SetSp(row, column) {
        lda #<(SCREEN + row*40 + column)
        sta sp
        lda #>(SCREEN + row*40 + column)
        sta sp+1
        lda #<($d800 + row*40 + column)
        sta cp
        lda #>($d800 + row*40 + column)
        sta cp+1
}

// n characters of txt at row, column in colour c
.macro Print(row, column, txt, n, c) {
        ldx #n-1
!:      lda txt,x
        sta SCREEN + row*40 + column,x
        lda #c
        sta $d800 + row*40 + column,x
        dex
        bpl !-
}

BasicUpstart2(start)

*=$0810 "Code"
start:  jsr loadGame            // the KERNAL is still on
        sei
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #$35                // KERNAL and BASIC off, I/O on
        sta $01
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        jsr ntscCheck
        lda #$ff                // the music (its section: music)
        sta curSect
        jsr music

        lda #0
        sta $3fff               // the open border shows this byte: nothing
        sta $d020
        sta $d021
        sta frame
        sta tick
        sta bitsLeft
        sta msgI
        sta dirty
        sta keyN
        lda #$ff
        sta lastKey
        lda #$1b
        sta $d011
        lda #$d8                // multicolour characters, 40 columns, no x scroll
        sta $d016
        lda #$1c                // screen $0400, characters $3000
        sta $d018

        ldx #0                  // sprites: clear
        txa
!:      sta SPRBAND,x
        sta SPRBAND+$100,x
        sta SPRTOP,x
        sta SPRTOP+$100,x
        cpx #64
        bcs !+
        sta SPREMPTY,x
!:      inx
        bne !--
        ldx #0                  // x: 8 sprites of 48 pixels side by side
!:      txa
        asl
        tay
        lda sprXL,x
        sta $d000,y
        inx
        cpx #8
        bne !-
        lda #SPRMSB
        sta $d010
        lda #$ff
        sta $d01d               // all x-expanded
        sta $d015
        lda #0
        sta $d01c               // hires
        jsr topYC
        jsr topPtrs
        jsr statInit

        jsr showTitle

        lda #<irqA
        sta $fffe
        lda #>irqA
        sta $ffff
        lda #LINEA
        sta $d012
        lda #$01
        sta $d01a
        asl $d019
        cli

main:   lda frame
        beq main
        lda #0
        sta frame
        inc tick
        jsr scroll
        lda tick                // the colour bars move every other frame
        and #1
        bne !+
        jsr rotate
!:      jsr keyScan
        jsr joyTick
        jsr getKey
        bcs !+
        jsr handleKey
!:      jsr runLogic
        jsr demoTick
        jsr statTick
        lda mode
        cmp #ENDM
        bne !+
        jsr endTick
!:      lda mode
        cmp #WSHOP
        bne !+
        jsr wsTick
!:      lda mode
        cmp #TITLE
        bne !+
        jsr titleTick
!:
        lda dirty
        beq !+
        lda #0
        sta dirty
        jsr drawRoom
        jsr drawProg
        jsr drawStatus
!:      jsr testHook
        jmp main

nmi:    rti

// rotate the colours of the band
rotate: {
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

// =====================================================================
//  the VM: one step (tools/vm.py, VM.step)
// =====================================================================
vmStep: {
        lda rstatus
        beq !+
        rts
!:      lda rsteps              // the first step: the programs' lengths
        ora rsteps+1
        bne !+
        jsr progLens
!:      ldx nbots               // the next robot whose program has not ended (tools/vm.py, step)
        ldy rcur
find:   lda botPc,y
        cmp botN,y
        bcc found
        iny
        cpy nbots
        bcc !+
        ldy #0
!:      dex
        bne find
        lda #FAILED
        sta rstatus
        rts
found:  sty rbot
        iny                     // the next turn
        cpy nbots
        bcc !+
        ldy #0
!:      sty rcur
        ldy rbot                // its state into rpos ... rpc
        lda botPos,y
        sta rpos
        lda botDir,y
        sta rdir
        lda botHold,y
        sta rhold
        lda botA,y
        sta ra
        lda botPc,y
        sta rpc
        lda botRet,y
        sta rret
        lda #$ff                // the other robot: an obstacle
        sta otherPos
        lda nbots
        cmp #2
        bne !+
        tya
        eor #1
        tax
        lda botPos,x
        sta otherPos
!:      jsr progPtr
        lda rpc
        asl
        tay
        lda (pp),y
        sta op
        iny
        lda (pp),y
        sta arg
        inc rpc
        lda #SND_NONE
        sta snd
        ldx rdir
        lda rpos
        clc
        adc delta,x
        sta ahead
        ldx op
        lda opL,x
        sta jv
        lda opH,x
        sta jv+1
        jmp (jv)
}

// pp = the program of robot rbot: prog when the editor has it, else progAlt
progPtr: {
        lda #<prog
        ldx #>prog
        ldy rbot
        cpy edBot
        beq !+
        lda #<progAlt
        ldx #>progAlt
!:      sta pp
        stx pp+1
        rts
}

// botN = the lines of each robot's program
progLens: {
        lda #1
        sta rbot
        jsr lenOf
        sta botN+1
        lda #0
        sta rbot
        jsr lenOf
        sta botN
        rts
}

// A = the lines of robot rbot's program, before the first END
lenOf: {
        jsr progPtr
        ldy #0
!:      lda (pp),y
        beq d
        iny
        iny
        cpy #32
        bne !-
d:      tya
        lsr
        rts
}

// after every instruction: its robot's state back, count, then solved or too long
stepEnd: {
        ldy rbot
        lda rpos
        sta botPos,y
        lda rdir
        sta botDir,y
        lda rhold
        sta botHold,y
        lda ra
        sta botA,y
        lda rpc
        sta botPc,y
        lda rret
        sta botRet,y
        inc rsteps
        bne !+
        inc rsteps+1
!:      jsr solved
        bcc ns
        lda #SOLVED
        sta rstatus
        rts
ns:     lda rsteps+1
        cmp #>MAXSTEPS
        bcc out
        bne tl
        lda rsteps
        cmp #<MAXSTEPS
        bcc out
tl:     lda #TOOLONG
        sta rstatus
out:    rts
}

// every instruction sets snd: the robot's sound (SND_..., tools/music.py)
opMove: {
        ldx ahead
        cpx otherPos
        beq bump
        lda grid,x
        cmp #1
        beq bump
        lda items,x
        bne bump
        stx rpos
        lda #SND_MOVE
        bne !+
bump:   lda #SND_BUMP
!:      sta snd
        jmp stepEnd
}
opTurnL: {
        lda rdir
        clc
        adc #3
        and #3
        sta rdir
        lda #SND_TURNL
        sta snd
        jmp stepEnd
}
opTurnR: {
        ldx rdir
        inx
        txa
        and #3
        sta rdir
        lda #SND_TURNR
        sta snd
        jmp stepEnd
}
opGrab: {
        lda #SND_BUMP
        sta snd
        lda rhold
        bne !+
        ldx ahead
        lda items,x
        beq !+
        sta rhold
        lda #0
        sta items,x
        lda #SND_GRAB
        sta snd
!:      jmp stepEnd
}
opDrop: {
        lda #SND_BUMP
        sta snd
        lda rhold
        beq !+
        ldx ahead
        cpx otherPos
        beq !+
        lda grid,x
        cmp #1
        beq !+
        lda items,x
        bne !+
        lda rhold
        sta items,x
        lda #0
        sta rhold
        lda #SND_DROP
        sta snd
!:      jmp stepEnd
}
opIfSee: {
        jsr see
        jmp ifEnd
}
opIfHold: {
        jsr holds
        jmp ifEnd
}
opIfZero: {
        clc
        lda ra
        bne !+
        sec                     // a is 0: true
!:
}
// carry: the condition is true; false skips the next line
ifEnd: {
        lda #SND_YES
        bcs !+
        inc rpc
        lda #SND_NO
!:      sta snd
        jmp stepEnd
}
opJump: {
        lda arg
        sta rpc
        jmp stepEnd
}
opAdd: {
        lda ra
        clc
        adc arg
        sta ra
        lda #SND_ADD
        sta snd
        jmp stepEnd
}
opSub: {
        lda ra
        sec
        sbc arg
        sta ra
        lda #SND_SUB
        sta snd
        jmp stepEnd
}
opWait: jmp stepEnd
opCall: {
        lda rpc                 // the line after this one
        sta rret
        lda arg
        sta rpc
        jmp stepEnd
}
opBack: {
        lda rret
        sta rpc
        jmp stepEnd
}

// carry = the tile in front is thing arg (0 EMPTY, 1 WALL, 2 CRATE, 3 RED, 4 BLUE, 5 LIFT)
see: {
        ldx ahead
        lda arg
        bne n1
        cpx otherPos            // EMPTY: no wall, no crate, no robot
        beq no
        lda grid,x
        cmp #1
        beq no
        lda items,x
        bne no
        beq yes
n1:     cmp #1
        bne n2
        lda grid,x              // WALL
        cmp #1
        beq yes
        bne no
n2:     cmp #2
        bne n5
        lda items,x             // CRATE
        bne yes
        beq no
n5:     cmp #5
        bne n6
        lda grid,x              // LIFT
        cmp #2
        beq yes
        bne no
n6:     cmp #6
        bne n3
        cpx otherPos            // ROBOT
        beq yes
        bne no
n3:     sec                     // RED, BLUE: the item is arg - 2
        sbc #2
        cmp items,x
        beq yes
no:     clc
        rts
yes:    sec
        rts
}

// carry = the robot holds thing arg (EMPTY: nothing; WALL and LIFT: never)
holds: {
        lda rhold
        ldx arg
        bne n1
        cmp #0
        beq yes
        bne no
n1:     cpx #2
        bne n3
        cmp #0
        bne yes
        beq no
n3:     cpx #3
        bcc no
        cpx #5
        bcs no
        txa
        sec
        sbc #2
        cmp rhold
        beq yes
no:     clc
        rts
yes:    sec
        rts
}

// carry = solved: the robot holds no crate of the goal's kind, and all of them are on a lift
solved: {
        ldx nbots
!:      lda botHold-1,x
        beq !+
        jsr isGoal
        bcs no
!:      dex
        bne !--
chk:    ldx #160
loop:   lda items-1,x
        beq next
        jsr isGoal
        bcc next
        lda grid-1,x
        cmp #2
        bne no
next:   dex
        bne loop
        sec
        rts
no:     clc
        rts
}

// carry = item A is of the goal's kind (X and Y stay)
isGoal: {
        sta tg
        lda goal
        cmp #3
        beq yes
        cmp tg
        beq yes
        clc
        rts
yes:    sec
        rts
}

// =====================================================================
//  the puzzles
// =====================================================================

// puzzle A (wraps around), its room at the start, an empty program, editing
newLevel: {
        jsr setLevel
        jsr clearProg
        lda noSave              // (the tests: no card)
        bne ed
        lda lvZone              // another zone: its card first
        cmp cardZone
        beq ed
        jmp showCard
ed:     lda #EDIT
        jsr setMode
        jmp drawAll
}

// puzzle A: its header, pointers, name in the top border, the room at the start
setLevel: {
        cmp #NLEVELS
        bcc !+
        lda #0
!:      sta lvl
        tax
        lda lvlLo,x
        sta lp
        lda lvlHi,x
        sta lp+1
rec:    ldy #LVHEAD-1
!:      lda (lp),y
        sta lvHead,y
        dey
        bpl !-
        lda #11                 // the room in the middle of columns 0-21 and rows 2-21
        sec
        sbc lvW
        sta ox
        lda #12
        sec
        sbc lvH
        sta oy
        AddPtr(lp, LV_CELLS, gp)
        AddPtr(lp, LV_NAME, tp) // the name, centred, into the top sprites
        jsr topName
        jsr statForce
        jsr music
        jmp resetRoom
}

// the room and the robot as at the start
resetRoom: {
        ldx #0                  // walls everywhere, nothing on them
!:      lda #1
        sta grid,x
        lda #0
        sta items,x
        inx
        cpx #160
        bne !-
        ldy #0                  // then the room's cells, row by row
        sty t1                  // the row's first tile
lr:     ldx t1
        lda lvW
        sta t2
lc:     lda (gp),y
        and #3
        sta grid,x
        lda (gp),y
        lsr
        lsr
        sta items,x
        inx
        iny
        dec t2
        bne lc
        lda t1
        clc
        adc #16
        sta t1
        lsr
        lsr
        lsr
        lsr
        cmp lvH
        bcc lr
        lda lvY                 // the robots
        asl
        asl
        asl
        asl
        ora lvX
        sta botPos
        lda lvDir
        sta botDir
        lda lvBY
        asl
        asl
        asl
        asl
        ora lvBX
        sta botPos+1
        lda lvBDir
        sta botDir+1
        lda lvBots
        sta nbots
        lda #0
        ldx #1
!:      sta botHold,x
        sta botA,x
        sta botPc,x
        sta botRet,x
        dex
        bpl !-
        sta rcur
        sta rsteps
        sta rsteps+1
        sta rstatus
        sta layerN
        rts
}

clearProg: {
        ldx #33
        lda #0
!:      sta prog,x
        sta progAlt,x
        dex
        bpl !-
        sta progN
        sta cursor
        sta edBot
        rts
}

// the puzzle's reference solution as the program (tests and demos)
loadSol: {
        jsr clearProg
        AddPtr(lp, LV_SOLA, tp)
        ldy #31
!:      lda (tp),y
        sta prog,y
        dey
        bpl !-
        AddPtr(lp, LV_SOLB, tp)
        ldy #31
!:      lda (tp),y
        sta progAlt,y
        dey
        bpl !-
        jmp calcN
}

// CRSR RIGHT with two robots: the editor switches to the other robot's program
swapProg: {
        lda nbots
        cmp #2
        bne out
        ldx #33
!:      lda prog,x
        ldy progAlt,x
        sta progAlt,x
        tya
        sta prog,x
        dex
        bpl !-
        lda edBot
        eor #1
        sta edBot
        jsr calcN
        lda #0
        sta cursor
        jmp editDraw
out:    rts
}

// A = the lines of both programs
totalN: {
        ldx #0
!:      lda progAlt,x
        beq d
        inx
        inx
        cpx #32
        bne !-
d:      txa
        lsr
        clc
        adc progN
        rts
}

// progN = the lines before the first END
calcN: {
        ldx #0
!:      lda prog,x
        beq d
        inx
        inx
        cpx #32
        bne !-
d:      txa
        lsr
        sta progN
        rts
}

// the X characters at (tp), without the spaces at the end, centred in cbuf (X wide)
centre: {
        stx t0
        lda #32
!:      dex
        sta cbuf,x
        bne !-
        ldy t0
!:      dey
        bmi empty
        lda (tp),y
        cmp #32
        beq !-
        iny
        sty t1                  // the length
        lda t0
        sec
        sbc t1
        lsr
        tax
        ldy #0
!:      lda (tp),y
        sta cbuf,x
        inx
        iny
        cpy t1
        bne !-
empty:  rts
}

// =====================================================================
//  modes, keys and the editor
// =====================================================================

// mode A: the band's text, the program's marker, the counts
setMode: {
        sta mode
        lda #1
        sta runT
        lda demo                // the demo: its own text
        beq !+
        ldx #<bandDemo
        ldy #>bandDemo
        jmp set
!:      jsr modeIdx             // the band's text: from its start when it changes
        cmp #0
        bne !+
        lda lvZone              // editing: the zone's own text
        clc
        adc #10
!:      cmp #SOLVED+3
        bne !+
        lda lastMedal           // solved: the medal
        clc
        adc #6
!:      tax
        lda bandHi,x
        tay
        lda bandLo,x
        tax
set:    cpx msgP
        bne !+
        cpy msgP+1
        beq same
!:      stx msgP
        sty msgP+1
        lda #0
        sta msgI
same:   jsr drawProg
        jmp drawStatus
}

// A = 0-3 the mode, 4-6 done: solved, failed, too long
modeIdx: {
        lda mode
        cmp #DONE
        bcc !+
        lda rstatus
        clc
        adc #3
!:      rts
}

// a key: A = code (+ SHIFT)
handleKey: {
        sta key
        ldx #0                  // a key: the demo waits again
        stx demoT
        stx demoT+1
        ldx demo                // during the demo: back to the title
        beq !+
        jmp demoStop
!:      and #$7f
        tax
        lda mode
        cmp #CARD
        bcc !+
        jmp menuKey
!:      cpx #K_N
        beq np
        cpx #K_P
        bne !+
np:     lda lvl                 // the workshop's room: N and P go back to building it
        cmp #NLEVELS
        bcc !+
        jsr saveGame
        jmp wsEdit
!:      cpx #K_N
        bne !+
        jmp nextKey
!:      cpx #K_P
        bne !+
        jmp prevKey
!:      cpx #K_STOP
        bne !+
        jsr saveGame
        jmp showTitle
!:      cpx #K_F7
        bne !+
        jsr saveGame
        jmp toEdit
!:      cpx #K_TIP
        bne !+
        jmp tipKey
!:      lda mode
        beq edit
        cmp #DONE
        bne running
        rts
running:
        cpx #K_F1
        bne !+
        lda #RUN
        jmp setMode
!:      cpx #K_F3
        bne !+
        lda #FAST
        jmp setMode
!:      cpx #K_F5
        bne out
        lda #STEP
        jsr setMode
        jmp doStep
out:    rts

edit:   cpx #K_F1
        bne !+
        lda #RUN
        jmp setMode
!:      cpx #K_F3
        bne !+
        lda #FAST
        jmp setMode
!:      cpx #K_F5
        bne !+
        lda #STEP
        jsr setMode
        jmp doStep
!:      cpx #K_DOWN
        bne !+
        lda key
        bmi up
        jmp curDown
up:     jmp curUp
!:      cpx #K_PLUS
        bne !+
        jmp argUp
!:      cpx #K_MINUS
        bne !+
        jmp argDown
!:      cpx #K_DEL
        bne !+
        jmp delLine
!:      cpx #K_HOME
        bne !+
        lda key
        bpl out
        jsr clearProg           // SHIFT + CLR HOME: a new program
        jmp editDraw
!:      cpx #K_RIGHT
        bne !+
        jmp swapProg
!:      lda lvZone              // an instruction: only those of this zone
        asl
        asl
        asl
        asl
        clc
        adc keyOp,x
        tay
        lda keyOp,x
        beq out
        lda zoneOps,y
        beq err
        lda keyOp,x
        jmp insLine
err:    lda #SFX_ERR
        jmp sfxRun
}

// =====================================================================
//  the progress on disk (KERNAL)
// =====================================================================
.const SETLFS = $ffba
.const SETNAM = $ffbd
.const OPEN   = $ffc0
.const CLOSE  = $ffc3
.const LOAD   = $ffd5
.const SAVE   = $ffd8

// at the start, with the KERNAL on: BYTEWERK.SAV into saveBuf (no file, or no mark: nothing solved)
loadGame: {
        lda $ba                 // the drive the game came from (8 if none)
        cmp #8
        bcs !+
        lda #8
!:      sta dev
        lda #fnLen
        ldx #<fnName
        ldy #>fnName
        jsr SETNAM
        lda #1
        ldx dev
        ldy #0                  // to the address in X, Y
        jsr SETLFS
        lda #0
        ldx #<saveBuf
        ldy #>saveBuf
        jsr LOAD
        bcs bad
        ldx #1
!:      lda saveBuf,x
        cmp mark,x
        bne bad
        dex
        bpl !-
        lda saveBuf+2
        cmp #'1'
        bcc bad
        cmp #'4'+1
        bcs bad
        cmp #'4'
        beq !+
        lda #$36                // BASIC off: oldSave lies under it
        sta $01
        jsr oldSave
!:      lda mark+2              // saved again as BW4 (a 1.0 or 1.1 save keeps the workshop's first room)
        sta saveBuf+2
        rts
bad:    ldx #2                  // no progress
!:      lda mark,x
        sta saveBuf,x
        dex
        bpl !-
        ldx #NSLOT-1
        lda #0
!:      sta medal,x
        dex
        bpl !-
        rts
}

// a better medal since the last save: the progress to disk; the raster IRQ (music, band) waits meanwhile
saveGame: {
        lda saveReq
        beq out
        lda noSave
        bne out
        lda #0
        sta saveReq
        ldx #15
!:      lda txtSaving,x
        sta SCREEN + 23*40 + 24,x
        dex
        bpl !-
        sei
        lda #0
        sta $d01a
        sta $d418               // silence
        lda #$ff
        sta $d019
        lda #$36                // the KERNAL on (no IRQ source is on)
        sta $01
        lda #scrLen             // scratch the old file
        ldx #<scrCmd
        ldy #>scrCmd
        jsr SETNAM
        lda #15
        ldx dev
        ldy #15
        jsr SETLFS
        jsr OPEN
        lda #15
        jsr CLOSE
        lda #fnLen
        ldx #<fnName
        ldy #>fnName
        jsr SETNAM
        lda #1
        ldx dev
        ldy #0
        jsr SETLFS
        lda #<saveBuf
        sta $fb
        lda #>saveBuf
        sta $fc
        lda #$fb
        ldx #<saveEnd
        ldy #>saveEnd
        jsr SAVE
        sei
        lda #$35
        sta $01
        lda #$1f
        sta $d418
        lda #$01
        sta $d01a
        asl $d019
        cli
        jmp drawStatus
out:    rts
}

mark:       .text "BW4"           // "BW1" (1.0: medals), "BW2" (medals, melodies) and "BW3" (1.2) load too

.encoding "petscii_upper"       // what the drive reads
fnName:     .text "BYTEWERK.SAV"
.label fnLen = * - fnName
scrCmd:     .text "S0:BYTEWERK.SAV"
.label scrLen = * - scrCmd
.encoding "screencode_upper"

// carry set: puzzle A is open (solved, or at most one after the first unsolved one); A stays
isOpen: {
        sta t0
        ldx #0
!:      lda medal,x
        beq f
        inx
        cpx #NLEVELS
        bne !-
        lda t0
        sec
        rts
f:      inx
        cpx t0
        lda t0
        rts
}

// =====================================================================
//  the demo: after DEMOWAIT frames on the title, the robot plays puzzles
//  with their reference solutions (only solved ones, or the first three:
//  it gives nothing away); a key goes back to the title
// =====================================================================
.const DEMOWAIT = 1250          // frames on the title (PAL 25 s, NTSC 21 s)
.const DEMOHOLD = 300           // frames after a solution: the fanfare and the melody
.const DEMORUNS = 2             // puzzles each time
.const NODEMO = $cffe           // outside the program: the test tools write it before it loads

demoTick: {
        lda demo
        bne on
        lda mode
        cmp #TITLE
        bne reset
        lda noSave              // (the tests: never)
        bne reset
        lda NODEMO              // (nor when the test tools wrote $5a, $a5 there: tools/vmtest.py)
        cmp #$5a
        bne !+
        lda NODEMO+1
        cmp #$a5
        beq reset
!:      inc demoT
        bne !+
        inc demoT+1
!:      lda demoT+1
        cmp #>DEMOWAIT
        bcc out
        bne go
        lda demoT
        cmp #<DEMOWAIT
        bcc out
go:     lda #DEMORUNS
        sta demoN
        jmp demoNext
reset:  lda #0
        sta demoT
        sta demoT+1
out:    rts
on:     lda mode
        cmp #DONE
        bne out
        inc demoW
        bne !+
        inc demoW+1
!:      lda demoW
        cmp #<DEMOHOLD
        bne out
        lda demoW+1
        cmp #>DEMOHOLD
        bne out
        dec demoN
        bne demoNext
        jmp demoStop
}

// the next puzzle of demoList that may be shown, run with its reference solution
demoNext: {
        lda #0
        sta demoW
        sta demoW+1
!:      ldx demoI
        ldy demoList,x
        inx
        cpx #NDEMO
        bcc !+
        ldx #0
!:      stx demoI
        cpy #3
        bcc ok
        lda medal,y
        beq !--
ok:     lda #1
        sta demo
        tya
        jsr setLevel
        jsr loadSol
        lda #RUN
        jsr setMode
        jmp drawAll
}

demoStop: {
        lda #0
        sta demo
        sta demoT
        sta demoT+1
        jmp showTitle
}

demoList:   .byte 1, 7, 12, 18, 26, 9, 28, 2, 0, 20
.label NDEMO = * - demoList

// back to the program: the room as at the start
toEdit: {
        lda mode                // from a run: a sound
        beq !+
        lda #SFX_STOP
        jsr sfxRun
!:      jsr resetRoom
        lda #EDIT
        jsr setMode
        jmp drawRoom
}


// RUN: a step on every eighth note of the music (2 rows), with its note;
// FAST: FASTSTEPS steps a frame, the last sound on every eighth; SOLVED: the program's melody
runLogic: {
        jsr eighth
        ror t3                  // bit 7: a new eighth
        lda mode
        cmp #RUN
        bne f
        bit t3
        bpl out
        jsr doStep
        lda snd
        jmp robotNote
f:      cmp #FAST
        bne d
    .for (var i = 0; i < FASTSTEPS; i++) {
        jsr doStep
    }
        bit t3
        bpl out
        lda lastSnd
        ldx #0
        stx lastSnd
        jmp robotNote
d:      cmp #DONE
        bne e
        bit t3
        bpl out
        jmp layerTick
e:      cmp #ENDM
        bne out
        bit t3
        bpl out
        jmp endNote
out:    rts
}

// carry set: the player has just started an even row (an eighth note)
eighth: {
        lda rowN
        cmp lastRow
        beq no
        sta lastRow
        lsr
        bcs no
        sec
        rts
no:     clc
        rts
}

doStep: {
        lda #SND_NONE
        sta snd
        lda mode
        cmp #DONE
        beq out
        jsr vmStep
        inc dirty
        lda snd                 // the program's melody: one sound per step (rests too)
        beq !+
        sta lastSnd
!:      ldx layerN
        cpx #LAYERMAX
        bcs !+
        sta layer,x
        inc layerN
!:      lda rstatus
        beq out
        cmp #SOLVED
        bne f
        jsr wonLevel
        jmp d
f:      lda #SFX_FAIL
        jsr sfxRun
d:      lda #DONE
        jmp setMode
out:    rts
}

// the puzzle is solved: mark it, the music may grow, a fanfare, then the program's melody as a layer
wonLevel: {
        lda #3                  // the medal: gold, one less for each par missed
        sta lastMedal
        jsr totalN
        cmp parL
        beq !+
        bcc !+
        dec lastMedal
!:      lda rsteps+1
        cmp parS+1
        bcc ok
        bne miss
        lda rsteps
        cmp parS
        bcc ok
        beq ok
miss:   dec lastMedal
ok:     lda demo                // (the demo: nothing is kept)
        bne keep
        ldx lvl                 // the best one is kept (and saved), with its melody
        cpx #NLEVELS            // (the workshop's room: no medal)
        bcs keep
        lda lastMedal
        cmp medal,x
        bcc keep
        beq same
        sta medal,x
new:    jsr packMel
        lda #1
        sta saveReq
        bne keep
same:   txa                     // as good as the best: its melody only if there is none yet (a 1.0 save)
        jsr melPtr
        ldy #15
        lda #0
!:      ora (mel),y
        dey
        bpl !-
        tay
        beq new
keep:   jsr music
        lda #SFX_SOLVED         // gold has its own fanfare
        ldx lastMedal
        cpx #3
        bne !+
        lda #SFX_GOLD
!:      jsr sfxRun
        lda #LAYERWAIT
        sta layerW
        lda #0
        sta layerI
        rts
}

// the melody of this run (layer, its first 32 sounds; a shorter one repeats) as puzzle lvl's melody
packMel: {
        lda lvl
        jsr melPtr
        ldx #0
        ldy #0
!:      lda layer,x
        asl
        asl
        asl
        asl
        sta t0
        jsr next
        lda layer,x
        ora t0
        sta (mel),y
        jsr next
        iny
        cpy #16
        bne !-
        rts
next:   inx
        cpx layerN
        bcc !+
        ldx #0
!:      rts
}

// mel = the melody of puzzle A
melPtr: {
        sta mel
        lda #0
        sta mel+1
    .for (var i = 0; i < 4; i++) {
        asl mel
        rol mel+1
    }
        lda mel
        clc
        adc #<melody
        sta mel
        lda mel+1
        adc #>melody
        sta mel+1
        rts
}

// after a solution, on every eighth: the next sound of the program's melody (it starts on a bar)
layerTick: {
        lda rstatus
        cmp #SOLVED
        bne out
        lda layerW
        beq !+
        dec layerW
        rts
!:      ldx layerI
        bne play
        lda rowN
        bne out
play:   lda layer,x
        inx
        cpx layerN
        bcc !+
        ldx #0
!:      stx layerI
        jmp robotNote
out:    rts
}

// the robot's sound A (SND_...) on voice 3: a note on the chord of this bar
robotNote: {
        tax
        beq out
        lda sbar                // the zone's chord of this bar
        and #3
        sta t2
        lda lvZone
        asl
        asl
        ora t2
        tay
        lda chordRoot,y
        clc
        adc sndStep,x
        sta t2
        lda sndThird,x
        beq !+
        lda t2
        clc
        adc chordThird,y
        sta t2
!:      ldy sndIns,x
        lda sndGate,x
        tax
        lda t2
        jmp sfxNote
out:    rts
}

// the zone's music: its section grows with the puzzles solved in the zone (0; 1-2; 3 and more)
music: {
        lda #0
        sta t0
        ldx #NLEVELS-1
!:      lda lvlZone,x
        cmp lvZone
        bne n
        lda medal,x
        beq n
        inc t0
n:      dex
        bpl !-
        lda lvZone              // the zone's three sections
        asl
        adc lvZone
        tax
        lda t0
        beq st
        inx
        cmp #3
        bcc st
        inx
st:     txa
}
// section A: start it (unless it plays already)
playSect: {
        cmp curSect
        beq out
        sta curSect
        sei
        jsr mInit
        cli
out:    rts
}

// instruction A at the cursor; the lines below move down
insLine: {
        sta op
        lda progN
        cmp #16
        bcs full
        lda cursor
        cmp progN
        bcc !+
        lda progN
        sta cursor
!:      lda cursor
        asl
        sta t0
        ldx #29
!:      cpx t0
        bcc ins
        lda prog,x
        sta prog+2,x
        dex
        bpl !-
ins:    ldx t0
        lda op
        sta prog,x
        tay
        lda defArg,y
        sta prog+1,x
        lda cursor
        cmp #15
        bcs !+
        inc cursor
!:      ldx op                  // its sound
        lda opSnd,x
        jsr robotNote
        jsr calcN
        jmp editDraw
full:   lda #SFX_ERR
        jmp sfxRun
}

// delete the line at the cursor (on the empty line after the program: the line above it)
delLine: {
        lda cursor
        cmp progN
        bcc del
        beq !+
        rts
!:      lda cursor
        beq out
        dec cursor
del:    lda cursor
        asl
        tax
!:      cpx #30                 // (the last line: nothing to move up)
        bcs z
        lda prog+2,x
        sta prog,x
        inx
        bne !-
z:      lda #0
        sta prog+30
        sta prog+31
        jsr calcN
        lda cursor
        cmp progN
        bcc !+
        lda progN
        sta cursor
!:      lda #SFX_DEL
        jsr sfxRun
        jmp editDraw
out:    rts
}

curDown: {
        lda cursor
        cmp progN
        bcs out
        cmp #15
        bcs out
        inc cursor
        jmp editDraw
out:    rts
}

curUp: {
        lda cursor
        beq out
        dec cursor
        jmp editDraw
out:    rts
}

// the argument of the line at the cursor one up / down (wraps around)
argUp: {
        jsr argLine
        bcs out
        lda prog+1,x
        cmp amax
        bcs wrap
        adc #1
        bne st
wrap:   lda argMin,y
st:     sta prog+1,x
        lda #SFX_TICK
        jsr sfxRun
        jmp editDraw
out:    rts
}

argDown: {
        jsr argLine
        bcs out
        lda prog+1,x
        cmp argMin,y
        beq wrap
        bcc wrap
        sbc #1
        jmp st
wrap:   lda amax
st:     sta prog+1,x
        lda #SFX_TICK
        jsr sfxRun
        jmp editDraw
out:    rts
}

// X = the cursor's line * 2 (on the empty line after the program: the line above it),
// Y = the kind of its argument; carry set: no argument
argLine: {
        lda cursor
        cmp progN
        bcc !+
        tax
        beq none
        dex
        txa
!:      asl
        tax
        ldy prog,x
        lda argKind,y
        beq none
        tay
        lda argMax,y
        sta amax
        cpy #1                  // a thing: ROBOT only with two robots
        bne !+
        lda nbots
        cmp #2
        beq !+
        dec amax
!:      clc
        rts
none:   sec
out:    rts
}

editDraw: {
        jsr drawProg
        jmp drawStatus
}

// ---------------------------------------------------------------------
// the keyboard: one new key a frame into keyQ (cursor, +, - and DEL repeat)
keyScan: {
        lda #$ff
        sta $dc02
        lda #0
        sta $dc03
        sta t0                  // SHIFT
        lda #%11111101          // left SHIFT: row 1, column 7
        sta $dc00
        lda $dc01
        and #$80
        bne !+
        lda #SHIFT
        sta t0
!:      lda #%10111111          // right SHIFT: row 6, column 4
        sta $dc00
        lda $dc01
        and #$10
        bne !+
        lda #SHIFT
        sta t0
!:      ldx #0
row:    lda rowSel,x
        sta $dc00
        lda $dc01
        eor #$ff
        and rowMask,x
        bne found
        inx
        cpx #8
        bne row
        lda #$ff                // no key
        sta lastKey
        bne out
found:  ldy #0
!:      lsr
        bcs got
        iny
        bne !-
got:    sty t1
        txa
        asl
        asl
        asl
        ora t1
        cmp lastKey
        beq held
        sta lastKey
        lda #0
        sta keyCnt
        lda lastKey
        ora t0
        jsr pushKey
        jmp out
held:   tax
        lda rptKey,x
        beq out
        inc keyCnt
        lda keyCnt
        cmp #20
        bcc out
        lda #16
        sta keyCnt
        lda lastKey
        ora t0
        jsr pushKey
out:    lda #$ff
        sta $dc00
        rts
}

pushKey: {
        ldx keyN
        cpx #16
        bcs !+
        sta keyQ,x
        inc keyN
!:      rts
}

// carry clear: A = the next key from keyQ
getKey: {
        lda keyN
        bne !+
        sec
        rts
!:      lda keyQ
        pha
        ldx #0
!:      lda keyQ+1,x
        sta keyQ,x
        inx
        cpx #15
        bne !-
        dec keyN
        pla
        clc
        rts
}

// ---------------------------------------------------------------------
// tools/vmtest.py: it writes testLvl (and prog), then testCmd, and waits for testDone
//   1: puzzle testLvl with the program in prog, run to the end (results: rstatus ...)
//   2: puzzle testLvl with its reference solution, editing
//   3: puzzle testLvl with an empty program, editing (then keys into keyQ)
testHook: {
        lda testCmd
        bne !+
        rts
!:      ldx #0
        stx testCmd
        stx demo
        ldx #1
        stx noSave
        cmp #1
        bne c2
        lda testLvl
        jsr setLevel
        jsr calcN
        lda #STEP
        sta mode
!:      jsr vmStep
        lda rstatus
        beq !-
        lda #DONE
        jsr setMode
        jsr drawAll
        jmp fin
c2:     cmp #2
        bne c3
        lda testLvl
        jsr setLevel
        jsr loadSol
        lda #EDIT
        jsr setMode
        jsr drawAll
        jmp fin
c3:     lda testLvl
        jsr newLevel
fin:    lda #1
        sta testDone
        rts
}

// =====================================================================
//  the screen
// =====================================================================
drawAll: {
        jsr clearScr
        AddPtr(lp, LV_TASK, tp) // the task, centred
        ldx #40
        jsr centre
        ldx #39
!:      lda cbuf,x
        sta SCREEN,x
        dex
        bpl !-
        Print(PROGROW-1, PROGCOL+1, txtProg, 16, C_HEAD)
        Print(19, 24, txtHead, 16, C_DIM)
        Print(20, 24, txtLines, 6, C_HEAD)
        Print(21, 24, txtSteps, 6, C_HEAD)
        Print(24, 0, txtHelp, 40, C_DIM)
        Print(18, 24, txtPuzzle, 16, C_HEAD)
        Print(22, 24, txtBest, 5, C_HEAD)
        lda #1
        sta colr
        lda #0
        sta num+1
        ldx lvl
        inx
        stx num
        SetSp(18, 30)
        jsr dec3
        lda lvl
        cmp #NLEVELS
        bcc !+
        Print(18, 24, txtWsHead, 16, C_HEAD)
!:      jsr drawPipe
        jsr drawRoom
        jsr drawProg
        jmp drawStatus
}

// the room: a tile of 2 x 2 characters per cell
drawRoom: {
        jsr zonePal
        lda #0
        sta t1                  // y
ly:     lda t1
        asl
        clc
        adc oy
        tax
        lda rowLo,x
        clc
        adc ox
        sta sp
        sta cp
        lda rowHi,x
        adc #0
        sta sp+1
        clc
        adc #>($d800-SCREEN)
        sta cp+1
        lda t1
        asl
        asl
        asl
        asl
        sta t2                  // the cell
        lda #0
        sta cx                  // the column: 2 * x
lx:     ldx t2
        jsr cellTile
        sta t3
        ldy cx
        sta (sp),y
        lda colr
        sta (cp),y
        iny
        lda t3
        clc
        adc #1
        sta (sp),y
        lda colr
        sta (cp),y
        tya
        clc
        adc #39
        tay
        lda t3
        adc #2
        sta (sp),y
        lda colr
        sta (cp),y
        iny
        lda t3
        clc
        adc #3
        sta (sp),y
        lda colr
        sta (cp),y
        inc t2
        inc cx
        inc cx
        lda t2
        and #15
        cmp lvW
        bne lx
        inc t1
        lda t1
        cmp lvH
        bne ly
        rts
}

// a pipe down column 22 between the room and the panel (rows 1-23), with joints in the zone's colour
drawPipe: {
        ldx #23
loop:   ldy rowLo,x
        sty sp
        sty cp
        lda rowHi,x
        sta sp+1
        clc
        adc #>($d800-SCREEN)
        sta cp+1
        ldy #22
        lda #C_PIPEV
        cpx #1
        beq j
        cpx #12
        beq j
        cpx #23
        bne put
j:      lda #C_PIPEJ
put:    sta (sp),y
        ldy lvZone
        lda zoneWallMC,y
        ldy #22
        sta (cp),y
        dex
        bne loop
        rts
}

// the zone's two shared colours ($d022 dark, $d023 light: tools/tiles.py)
zonePal: {
        ldx lvZone
        lda zoneD022,x
        sta $d022
        lda zoneD023,x
        sta $d023
        rts
}

// the title's and the end's
titlePal: {
        lda #TD022
        sta $d022
        lda #TD023
        sta $d023
        rts
}

// cell X: A = its tile's first character, colr = its colour
cellTile: {
        cpx botPos              // robot A
        bne !+
        ldy botHold
        lda holdCol,y
        ldy botDir
        jmp rob
!:      lda nbots               // robot B
        cmp #2
        bne cell
        cpx botPos+1
        bne cell
        ldy botHold+1
        lda holdColB,y
        ldy botDir+1
rob:    sta colr
        tya
        asl
        asl
        clc
        adc #T_ROBOTN
        rts
cell:   lda grid,x
        cmp #1
        bne !+
        ldy lvZone              // the zone's wall
        lda zoneWallMC,y
        sta colr
        lda zoneWall,y
        rts
!:      ldy items,x
        beq !+
        lda holdCol,y           // a crate: the robot's colour when it holds one
        sta colr
        lda grid,x
        beq cr
        lda #T_CRATEL
        rts
cr:     lda #T_CRATE
        rts
!:      lda grid,x
        beq fl
        lda #MC_LIFT
        sta colr
        lda #T_LIFT
        rts
fl:     ldy lvZone
        lda zoneFloorCol,y
        sta colr
        lda #T_FLOOR
        rts
}

// the program, 16 lines: marker, number, instruction, argument
drawProg: {
        lda #32                 // two robots: whose program it is
        ldx nbots
        cpx #2
        bne !+
        lda edBot
        clc
        adc #1                  // A or B
!:      sta SCREEN + (PROGROW-1)*40 + PROGCOL+1+PROGLET
        lda mode                // the marker: the cursor, or the line that runs next
        bne !+
        lda cursor
        ldx #C_CURSOR
        bne mk
!:      ldx edBot
        lda botPc,x
        ldx #C_PC
mk:     sta markLine
        stx markCol
        lda #0
        sta t1
loop:   ldx #16
        lda #32
!:      sta lineBuf,x
        dex
        bpl !-
        lda #C_LINE
        sta colr
        lda t1
        cmp markLine
        bne nm
        lda #62                 // >
        sta lineBuf
        lda markCol
        sta colr
nm:     ldx t1                  // the number, from 01
        inx
        txa
        ldy #1
        cmp #10
        bcs !+
        lda #48
        sta lineBuf,y
        iny
        txa
!:      jsr putNum
        lda t1
        cmp progN
        bcc txt
        lda colr                // after the program: only the number, dim
        cmp #C_LINE
        bne put
        lda #C_DIM
        sta colr
        jmp put
txt:    asl
        tax
        lda prog,x
        sta op
        lda prog+1,x
        sta arg
        ldy op
        lda opOff,y
        tax
        ldy #0
!:      lda opNames,x
        sta lineBuf+4,y
        inx
        iny
        cpy #7
        bne !-
        ldx op
        lda opLen,x
        clc
        adc #5
        tay                     // where the argument goes
        lda argKind,x
        beq put
        cmp #1
        bne k2
        lda arg                 // a thing: 5 characters
        asl
        asl
        clc
        adc arg
        tax
        lda #5
        sta t2
!:      lda thingNames,x
        sta lineBuf,y
        inx
        iny
        dec t2
        bne !-
        beq put
k2:     cmp #2
        bne k3
        ldx arg                 // a line: counted from 1
        inx
        txa
        jsr putNum
        jmp put
k3:     lda arg                 // a number
        ora #48
        sta lineBuf,y
put:    lda t1
        clc
        adc #PROGROW
        tax
        lda rowLo,x
        clc
        adc #PROGCOL
        sta sp
        sta cp
        lda rowHi,x
        adc #0
        sta sp+1
        clc
        adc #>($d800-SCREEN)
        sta cp+1
        ldy #16
!:      lda lineBuf,y
        sta (sp),y
        lda colr
        sta (cp),y
        dey
        bpl !-
        lda colr                // a plain line: its number in another colour
        cmp #C_LINE
        bne !+
        lda #C_NUM
        ldy #2
        sta (cp),y
        dey
        sta (cp),y
!:      inc t1
        lda t1
        cmp #16
        beq !+
        jmp loop
!:      rts
}

// A (1-19) as digits into lineBuf,y (y moves on)
putNum: {
        cmp #10
        bcc !+
        sbc #10
        tax
        lda #49
        sta lineBuf,y
        iny
        txa
!:      ora #48
        sta lineBuf,y
        iny
        rts
}

// the counts and the mode
drawStatus: {
        lda #1
        sta colr
        lda #0
        sta num+1
        jsr totalN
        sta num
        SetSp(20, 30)
        jsr dec3
        lda parL
        sta num
        SetSp(20, 35)
        jsr dec3
        lda rsteps
        sta num
        lda rsteps+1
        sta num+1
        SetSp(21, 30)
        jsr dec3
        lda parS
        sta num
        lda parS+1
        sta num+1
        SetSp(21, 35)
        jsr dec3
        lda lvl                 // the workshop's room has no par
        cmp #NLEVELS
        bcc !+
        lda #32
        ldx #2
w:      sta SCREEN + 20*40 + 35,x
        sta SCREEN + 21*40 + 35,x
        dex
        bpl w
!:      ldx lvl                 // the best medal
        ldy medal,x
        lda medalTxtCol,y
        sta colr
        lda r6,y
        tay
        ldx #0
!:      lda medalText,y
        sta SCREEN + 22*40 + 33,x
        lda colr
        sta $d800 + 22*40 + 33,x
        iny
        inx
        cpx #6
        bne !-
        jsr modeIdx
        tay
        lda modeCol,y
        sta colr
        tya
        asl
        asl
        asl
        asl
        tay
        ldx #0
!:      lda modeText,y
        sta SCREEN + 23*40 + 24,x
        lda colr
        sta $d800 + 23*40 + 24,x
        iny
        inx
        cpx #16
        bne !-
        rts
}

// num (< 1000) as 3 digits at (sp), in colour colr
dec3: {
        ldx #0
h:      lda num
        sec
        sbc #100
        tay
        lda num+1
        sbc #0
        bcc hd
        sta num+1
        sty num
        inx
        bne h
hd:     lda #32
        cpx #0
        beq !+
        txa
        ora #48
!:      sta lineBuf
        lda num
        ldx #0
!:      cmp #10
        bcc td
        sbc #10
        inx
        bne !-
td:     ora #48
        sta lineBuf+2
        lda #32
        cpx #0
        bne !+
        ldy lineBuf             // no hundreds and no tens: a space
        cpy #32
        beq tt
!:      txa
        ora #48
tt:     sta lineBuf+1
        ldy #2
!:      lda lineBuf,y
        sta (sp),y
        lda colr
        sta (cp),y
        dey
        bpl !-
        rts
}

// =====================================================================
//  the borders (src/bordertest.asm, step 0)
// =====================================================================

// line 249: 24 rows (the bottom border stays open), the band's sprites
irqA: {
        sta za
        stx zx
        sty zy
        lda #$13                // 24 rows, screen on, y scroll 3
        sta $d011
        lda #0                  // the bars end: a black border below them
        sta $d020
        lda #BANDY
    .for (var i = 0; i < 8; i++) {
        sta $d001 + i*2
    }
        lda #7                  // yellow LEDs
    .for (var i = 0; i < 8; i++) {
        sta $d027 + i
    }
    .for (var i = 0; i < 8; i++) {
        lda #SPRBAND/64 + i
        sta SCREEN + $3f8 + i
    }
        lda #$ff
        sta $d017               // y-expanded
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

// NTSC, line 35: the name's sprite pointers
irqOn: {
        sta za
        stx zx
        sty zy
        lda statOn              // the name, or the status strip while the robots run
        beq !+
        jsr statPtrs
        jsr statCols
        jmp !++
!:      jsr topPtrs
!:      jsr barsOn
        asl $d019
        jsr fxTick
        jsr mTick               // NTSC: the music here (after the band, line 35 comes too soon for it)
        lda za
        ldx zx
        ldy zy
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
        lda #$1b                // 25 rows again
        sta $d011
        lda ntsc                // NTSC: the band's sprites run on to line 34
        bne !+
        jsr statYC              // PAL: the status strip, then the name (irqTop)
        lda #<irqTop
        ldx #>irqTop
        ldy #TOPLINE
        bne set
!:      jsr topYC
        lda #SPREMPTY/64        // their last rows would show the band's letters again
    .for (var i = 0; i < 8; i++) {
        sta SCREEN + $3f8 + i
    }
        lda #<irqOn
        ldx #>irqOn
        ldy #LINEON
set:    sta $fffe
        stx $ffff
        sty $d012
        inc frame
        lda ntsc
        bne !+
        jsr mTick               // PAL: the music (NTSC: in irqOn)
!:      asl $d019
        lda za
        ldx zx
        ldy zy
        rti
}
.errorif floor(irqB2/256) != floor(*/256), "irqB2 must stay in one page (branch timing)"

.macro Band(D, P, N) {
        Delay(D)
        ldx #0
loop:   lda bandCol,x
        Delay(P)
        dec $d016               // 38 columns, written at cycle 56
        sta $d021               // waits for the sprite DMA, then: this line's colour
        inc $d016               // 40 columns again
        inx
        cpx #N
        bne loop
}

// the name strip in the top border: y, colours, no y-expansion
topYC: {
        ldx #7
!:      txa
        asl
        tay
        lda #TOPY
        sta $d001,y
        lda topSprCol,x
        sta $d027,x
        dex
        bpl !-
        lda #0
        sta $d017
        rts
}

topPtrs: {
        ldx #7
!:      txa
        clc
        adc #SPRTOP/64
        sta SCREEN+$3f8,x
        dex
        bpl !-
        rts
}

// the LED band: one bit (2 pixels) to the left per frame
scroll: {
        lda bitsLeft
        bne go
        ldy msgI                // the next character
        lda (msgP),y
        bne !+
        ldy #0
        sty msgI
        lda (msgP),y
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
                rol SPRBAND + s*64 + (BANDROW+r)*3 + b
            }
        }
    }
        rts
}

// fp = the font bytes of screen code A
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
        adc #>FONT
        sta fp+1
        rts
}

// 24 characters of (tp) into the 8 sprites at (bp), rows 6-13
render: {
        lda #0
        sta ci
loopC:  ldy ci
        lda (tp),y
        jsr fontPtr
        ldx ci
        lda chOffL,x
        clc
        adc bp
        sta dp
        lda chOffH,x
        adc bp+1
        sta dp+1
        ldx #0
row:    txa
        tay
        lda (fp),y
        ldy r3,x
        sta (dp),y
        inx
        cpx #8
        bne row
        inc ci
        lda ci
        cmp #24
        bne loopC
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
.errorif * > SPRBAND, "the code runs into the sprites at $2000"

// =====================================================================
*=SPREMPTY+64 "Player"
#import "../intro/src/player.asm"
.errorif * > FONT, "the player runs into the characters at $3000"

// =====================================================================
*=FONT "Font"
        Font()                  // 0-63: the game's own letters, digits and signs (tools/font.py)

*=FONT+$200 "Small characters"
        Smalls()                // 64-127: the logo's blocks, the lamps, the cursor, the pipes

*=FONT+$400 "Tiles"
        Tiles()                 // 128-191

// =====================================================================
*=$4000 "Data"

// the VM's state (tools/vmtest.py reads it through the monitor)
rstatus:    .byte 0
rsteps:     .word 0
rcur:       .byte 0             // the robot whose turn is next
botPos:     .byte 0, 0          // per robot (A, B): y * 16 + x
botDir:     .byte 0, 0
botHold:    .byte 0, 0
botA:       .byte 0, 0
botPc:      .byte 0, 0
botN:       .byte 0, 0          // its program's lines
botRet:     .byte 0, 0          // the line after its last CALL (BACK goes on there)
nbots:      .byte 1
edBot:      .byte 0             // the robot whose program the editor has (in prog; the other one in progAlt)
rpos:       .byte 0             // the robot that runs now: y * 16 + x
rdir:       .byte 0
rhold:      .byte 0
ra:         .byte 0
rpc:        .byte 0
rret:       .byte 0
rbot:       .byte 0
otherPos:   .byte 0
progN:      .byte 0
prog:       .fill 34, 0         // 16 lines of (op, arg), then an END
progAlt:    .fill 34, 0
grid:       .fill 160, 0
items:      .fill 160, 0
testCmd:    .byte 0
testLvl:    .byte 0
testDone:   .byte 0
keyQ:       .fill 16, 0
keyN:       .byte 0
mode:       .byte 0
cursor:     .byte 0
lvl:        .byte 0
lvHead:     .fill LVHEAD, 0     // w h x y dir goal par lines, par steps, robots, robot B (x y dir), zone
.label lvW = lvHead
.label lvH = lvHead+1
.label lvX = lvHead+2
.label lvY = lvHead+3
.label lvDir = lvHead+4
.label goal = lvHead+5
.label parL = lvHead+6
.label parS = lvHead+7
.label lvBots = lvHead+9
.label lvBX = lvHead+10
.label lvBY = lvHead+11
.label lvBDir = lvHead+12
.label lvZone = lvHead+13
ox:         .byte 0
oy:         .byte 0
runT:       .byte 0
lastKey:    .byte 0
keyCnt:     .byte 0
lastSnd:    .byte 0
lastRow:    .byte 0
layer:      .fill LAYERMAX, 0   // the sounds of the last run, one per step
layerN:     .byte 0
layerI:     .byte 0
layerW:     .byte 0
// the progress, saved to disk as BYTEWERK.SAV: a mark, then the best medal per puzzle
.errorif NLEVELS > NSLOT, "BYTEWERK.SAV: no room for every puzzle"
saveBuf:    .text "BW4"
medal:      .fill NSLOT, 0      // (NLEVELS used) 0 none, 1 bronze, 2 silver, 3 gold
melody:     .fill NSLOT*16, 0   // per puzzle: the melody of its best solution, 32 sounds, 2 per byte (high 4 bits first)
// the workshop's room: the goal, robot A, robot B, then its inside (9 x 8 cells: grid | item * 4)
wsGoal:     .byte 1
wsAX:       .byte 2
wsAY:       .byte 4
wsADir:     .byte 1
wsBots:     .byte 1
wsBX:       .byte 0
wsBY:       .byte 0
wsBDir:     .byte 0
wsCell:     .fill 72, (i == 3*9+4) ? 4 : (i == 3*9+7) ? 2 : 0
.label saveEnd = *
.errorif NLEVELS != 36, "txtPuzzle says OF 36"
demo:       .byte 0             // the demo runs
demoT:      .word 0             // frames on the title without a key
demoW:      .word 0             // frames since the demo's puzzle was done
demoN:      .byte 0             // the demo's puzzles still to come
demoI:      .byte 0             // the next one in demoList
lastMedal:  .byte 0             // the medal of the last solution: 1 bronze, 2 silver, 3 gold
saveReq:    .byte 0             // a better medal: save before the next puzzle
noSave:     .byte 0             // the tests: never save
dev:        .byte 8             // the drive
curSect:    .byte $ff
// the sound of an instruction while typing it
opSnd:      .byte SND_NONE, SND_MOVE, SND_TURNL, SND_TURNR, SND_GRAB, SND_DROP, SND_YES, SND_YES, SND_NONE
            .byte SND_ADD, SND_SUB, SND_YES, SND_NONE, SND_NONE, SND_NONE
cbuf:       .fill 40, 32
lineBuf:    .fill 17, 32

delta:      .byte $f0, 1, 16, $ff               // north, east, south, west
opL:        .byte 0, <opMove, <opTurnL, <opTurnR, <opGrab, <opDrop, <opIfSee, <opIfHold
            .byte <opJump, <opAdd, <opSub, <opIfZero, <opWait, <opCall, <opBack
opH:        .byte 0, >opMove, >opTurnL, >opTurnR, >opGrab, >opDrop, >opIfSee, >opIfHold
            .byte >opJump, >opAdd, >opSub, >opIfZero, >opWait, >opCall, >opBack

// the instructions: name, its length, the kind of argument (1 thing, 2 line, 3 number), the first argument
#if NL
    #import "lang_nl.asm"
#else
    #import "lang_en.asm"
#endif
.const NOPS = 15                // END and 14 instructions
opOff:      .fill NOPS, i == 0 ? 0 : (i-1)*7
argKind:    .byte 0, 0, 0, 0, 0, 0, 1, 1, 2, 3, 3, 0, 0, 2, 0
defArg:     .byte 0, 0, 0, 0, 0, 0, 2, 2, 0, 1, 1, 0, 0, 0, 0
argMin:     .byte 0, 0, 0, 1
argMax:     .byte 0, 6, 15, 9

// the keys: an instruction per letter, and which keys repeat
keyOp:      .fill 64, km.containsKey(i) ? km.get(i) : 0
rptKey:     .fill 64, (i == K_DEL || i == K_DOWN || i == K_PLUS || i == K_MINUS) ? 1 : 0
rowSel:     .fill 8, 255 - (1 << i)
rowMask:    .byte $ff, $7f, $ff, $ff, $ff, $ff, $ef, $ff    // without the SHIFT keys

holdCol:    .byte MC_ROBA, MC_RED, MC_BLUE  // the robot (holding nothing, red, blue), the crates
holdColB:   .byte MC_ROBB, MC_RED, MC_BLUE  // robot B
zoneWall:   .byte T_WALL, T_WALL2, T_WALL3, T_WALL4, T_WALL5, T_WALL6    // per zone
zoneWallMC: .fill ZWALL.size(), ZWALL.get(i)   // its wall's colour RAM (multicolour, tools/tiles.py)
zoneFloorCol: .fill ZFLOOR.size(), ZFLOOR.get(i)
zoneD022:   .fill ZD022.size(), ZD022.get(i)
zoneD023:   .fill ZD023.size(), ZD023.get(i)
zoneTxtCol: .byte 1, 7, 3, 5, 4, 2  // its name at the end
cardZone:   .byte $ff           // the zone whose card was shown last
helpPg:     .byte 0
endBar:     .byte 0
rowLo:      .fill 25, <(SCREEN + i*40)
rowHi:      .fill 25, >(SCREEN + i*40)
sprXL:      .fill 8, <(SPRX + i*48)
chOffL:     .fill 24, <(floor(i/3)*64 + mod(i, 3) + 6*3)
chOffH:     .fill 24, >(floor(i/3)*64 + mod(i, 3) + 6*3)
r3:         .fill 8, i*3
topSprCol:  .byte 1, 15, 12, 11, 11, 12, 15, 1

medalCol:   .byte 11, 8, 15, 7      // the sprites' (the status strip)
medalTxtCol: .byte 6, 2, 1, 7       // the text's (0-7)
medalLamp:  .byte C_LAMPE, C_LAMPO, C_LAMPS, C_LAMPO   // the title's lamps: none, bronze, silver, gold
medalLampCol: .byte 8+1, 8+2, 8+1, 8+7
r6:         .byte 0, 6, 12, 18
modeCol:    .byte 1, 5, 5, 5, 7, 2, 2

// the band's texts: the modes (modeIdx: 0-6), the medals (7-9), editing per zone (10-15)
bandLo:     .byte 0, <bandRun, <bandRun, <bandStep, <bandSolved, <bandFailed, <bandLong
            .byte <bandBronze, <bandSilver, <bandGold
            .byte <bandEdit0, <bandEdit1, <bandEdit2, <bandEdit3, <bandEdit4, <bandEdit5
bandHi:     .byte 0, >bandRun, >bandRun, >bandStep, >bandSolved, >bandFailed, >bandLong
            .byte >bandBronze, >bandSilver, >bandGold
            .byte >bandEdit0, >bandEdit1, >bandEdit2, >bandEdit3, >bandEdit4, >bandEdit5
.errorif NZONES != 6, "bandLo: an editing text per zone"

.align $100
bandCol:
        .byte 6, 6, 14, 14, 3, 3, 1, 1, 3, 3, 14, 14, 6, 6, 11, 11
        .byte 4, 4, 10, 10, 7, 7, 1, 1, 7, 7, 10, 10, 4, 4, 11, 11
        .byte 9, 9, 8, 8, 7, 7, 8, 8, 9, 9
.errorif * - bandCol != BANDN, "bandCol: one colour per line"

#import "gen/levels.asm"
#import "gen/music.asm"

#import "gen/texts.asm"


// a save of 1.0-1.2 (BW1-BW3: 32 medals, 32 melodies, the room) into this layout (NSLOT of each): the room and the
// melodies move up, the new puzzles have none
.const OLDMEL = 3 + 32                  // in the old file: the melodies, then the workshop's room
.const OLDWS = OLDMEL + 32*16
.const WSLEN = saveEnd - wsGoal
oldSave: {
        lda saveBuf+2
        cmp #'3'
        bne mel
        ldx #WSLEN-1            // BW3: the room (in a BW1 or BW2 file it was never there: the first room stays)
ws:     lda saveBuf+OLDWS,x
        sta wsGoal,x
        dex
        bpl ws
mel:    lda saveBuf+2
        cmp #'2'
        bcc z
        lda #<(saveBuf+OLDMEL+32*16-1)  // BW2, BW3: the melodies, from the last byte down (they overlap)
        sta tp
        lda #>(saveBuf+OLDMEL+32*16-1)
        sta tp+1
        lda #<(melody+32*16-1)
        sta sp
        lda #>(melody+32*16-1)
        sta sp+1
        ldx #2                  // 512 bytes: 2 x 256
        lda #0
        sta t0
mv:     ldy #0
        lda (tp),y
        sta (sp),y
        lda tp
        bne !+
        dec tp+1
!:      dec tp
        lda sp
        bne !+
        dec sp+1
!:      dec sp
        dec t0
        bne mv
        dex
        bne mv
z:      ldx #NSLOT-32-1         // the new puzzles: no medal, no melody
        lda #0
!:      sta medal+32,x
        dex
        bpl !-
        ldx #(NSLOT-32)*16-1
!:      sta melody+32*16,x
        dex
        bpl !-
        rts
}

// =====================================================================
//  the tips: ? (or the stick up after a run) puts the puzzle's next tip
//  in the band, the first and the second in turn
// =====================================================================
tipKey: {
        lda mode
        beq ok
        cmp #DONE
        bne out
ok:     ldx lvl
        cpx #NLEVELS            // the workshop's room has none
        bcs err
        cpx tipLvl              // another puzzle: its first tip first
        beq !+
        stx tipLvl
        lda #0
        sta tipN
!:      txa
        asl
        ora tipN
        tax
        lda hintLo,x
        ldy hintHi,x
        tax
        tya
        stx msgP
        sta msgP+1
        lda #0
        sta msgI
        lda tipN
        eor #1
        sta tipN
        lda #SFX_PAGE
        jmp sfxRun
err:    lda #SFX_ERR
        jmp sfxRun
out:    rts
}
tipLvl: .byte $ff
tipN:   .byte 0

// =====================================================================
//  the room code (C in the workshop): the room as letters and digits to
//  share, and a code typed in becomes the room. tools/roomcode.py does the
//  same. The bits, high bit first: the goal (2), two robots (1), robot A's
//  cell (7: y * 9 + x of the inside) and direction (2), robot B's (only with
//  two), then the 72 cells: floor 0, wall 10, lift 1100, red 1101, blue
//  1110, red on a lift 11110, blue on a lift 11111. Five bits a symbol
//  (zeros fill the last one), then a check symbol.
// =====================================================================
.const CODEMAX = 80             // symbols (the longest room: 76)
.const CODEROW = 7              // this room's code: rows 7-9
.const INROW = 15               // the code typed in: rows 15-17

codeOpen: {
        lda #CODEM
        sta mode
        jsr clearScr
        jsr titlePal
        lda #<txtCodeName
        sta tp
        lda #>txtCodeName
        sta tp+1
        jsr topName
        lda #<txtCodeThis
        sta tp
        lda #>txtCodeThis
        sta tp+1
        lda #3
        sta colr
        lda #12
        ldx #CODEROW-2
        ldy #2
        jsr printAt
        lda #<txtCodeType
        sta tp
        lda #>txtCodeType
        sta tp+1
        lda #12
        ldx #INROW-2
        ldy #2
        jsr printAt
        jsr codeEnc
        lda #<codeSym
        sta tp
        lda #>codeSym
        sta tp+1
        lda codeN
        ldx #CODEROW
        ldy #1
        jsr drawSyms
        lda #0
        sta inN
        jsr drawIn
        lda #<bandCode
        ldx #>bandCode
        jmp setBand
}

// the keys on the code's screen
codeKey: {
        cpx #K_STOP
        bne !+
        jmp wsEdit
!:      cpx #K_DEL
        bne !+
        lda inN
        beq out
        dec inN
        jmp drawIn
!:      cpx #K_RETURN
        bne !+
        jmp codeIn
!:      lda keyChar,x
        beq out
        ldy inN
        cpy #CODEMAX
        bcs out
        sec
        sbc #1
        sta inSym,y
        inc inN
        lda #SFX_TICK
        jsr sfxRun
        jmp drawIn
out:    rts
}

// the typed symbols, and a cursor after them
drawIn: {
        lda #<inSym
        sta tp
        lda #>inSym
        sta tp+1
        lda inN
        ldx #INROW
        ldy #7
        jmp drawSyms
}

// A symbols of (tp) from row X on: groups of 5, 6 groups a row (columns 2-36), in colour Y; where you type
// (inSym) a cursor after them
drawSyms: {
        sta t3
        sty colr
        stx t2
        ldy #0                  // the three rows: empty
        jsr rowCol
        ldy #119
!:      lda #32
        sta (sp),y
        lda colr
        sta (cp),y
        dey
        bpl !-
        lda #0
        sta t0                  // the symbol
        sta t1                  // its place on the row
nx:     lda t1
        cmp #30
        bcc !+
        lda #0
        sta t1
        inc t2
!:      lda t1                  // column 2 + t1 + t1 / 5
        jsr div5
        clc
        adc t1
        adc #2
        tay
        ldx t2
        jsr rowCol
        ldy t0
        cpy t3
        beq cur
        lda (tp),y
        tax
        lda codeAlpha,x
        ldy #0
        sta (sp),y
        inc t0
        inc t1
        jmp nx
cur:    lda tp
        cmp #<inSym
        bne out
        lda tp+1
        cmp #>inSym
        bne out
        cpy #CODEMAX
        bcs out
        lda #'-'
        ldy #0
        sta (sp),y
out:    rts
}
// A = A / 5 (A < 40)
div5: {
        ldx #0
!:      cmp #5
        bcc d
        sbc #5
        inx
        bne !-
d:      txa
        rts
}

// the room (wsGoal ... wsCell) as symbols: codeSym, codeN
codeEnc: {
        lda #0
        sta codeN
        sta cAcc
        sta cBits
        lda wsGoal
        ldx #2
        jsr putBits
        ldx wsBots
        dex
        txa
        ldx #1
        jsr putBits
        lda wsAX
        ldy wsAY
        jsr cellOf
        ldx #7
        jsr putBits
        lda wsADir
        ldx #2
        jsr putBits
        lda wsBots
        cmp #2
        bne cells
        lda wsBX
        ldy wsBY
        jsr cellOf
        ldx #7
        jsr putBits
        lda wsBDir
        ldx #2
        jsr putBits
cells:  lda #0
        sta cI
!:      ldy cI
        ldx wsCell,y
        lda cellBits,x
        pha
        lda cellLen,x
        tax
        pla
        jsr putBits
        inc cI
        lda cI
        cmp #72
        bne !-
!:      lda cBits               // zeros fill the last symbol
        beq chk
        lda #0
        ldx #1
        jsr putBits
        jmp !-
chk:    jsr codeSum
        ldy codeN
        sta codeSym,y
        inc codeN
        rts
}

// A = the inside's cell of x A, y Y (1-9, 1-8): (y - 1) * 9 + x - 1
cellOf: {
        sta t0
        dey
        tya
        asl
        asl
        asl
        sty t1
        clc
        adc t1
        adc t0
        sec
        sbc #1
        rts
}

// the low X bits of A, high bit first, into codeSym (5 a symbol)
putBits: {
        stx t1
        sta t0
        lda #8
        sec
        sbc t1
        tax
        beq go
!:      asl t0
        dex
        bne !-
go:     ldx t1
loop:   asl t0
        rol cAcc
        inc cBits
        lda cBits
        cmp #5
        bne !+
        ldy codeN
        lda cAcc
        sta codeSym,y
        inc codeN
        lda #0
        sta cAcc
        sta cBits
!:      dex
        bne loop
        rts
}

// A = the check symbol of codeSym[0 .. codeN-1]: rotate 5 bits left, then xor the symbol
codeSum: {
        lda #0
        ldx #0
!:      cpx codeN
        beq d
        asl
        cmp #32
        bcc !+
        and #31
        ora #1
!:      eor codeSym,x
        inx
        bne !--
d:      rts
}

// RETURN: the typed code into the room, if it is right
codeIn: {
        ldx inN                 // the typed symbols into codeSym: the check over all but the last
        cpx #2
        bcc bad
        dex
        stx codeN
!:      lda inSym,x
        sta codeSym,x
        dex
        bpl !-
        jsr codeSum
        ldx codeN
        cmp codeSym,x
        bne bad
        lda #0
        sta rI
        sta rBits
        sta rEnd
        ldx #2                  // the goal: 1-3
        jsr getBits
        bcs bad
        beq bad
        sta nGoal
        ldx #1
        jsr getBits
        bcs bad
        clc
        adc #1
        sta nBots
        ldx #7
        jsr getBits
        bcs bad
        sta nA
        cmp #72
        bcs bad
        ldx #2
        jsr getBits
        bcs bad
        sta nADir
        jmp two
bad:    lda #SFX_ERR            // (here: in reach of every branch)
        jsr sfxRun
        lda #<bandCodeBad
        ldx #>bandCodeBad
        jmp setBand
two:    lda #0
        sta nB
        sta nBDir
        lda nBots
        cmp #2
        bne cells
        ldx #7
        jsr getBits
        bcs bad
        sta nB
        cmp #72
        bcs bad
        cmp nA
        beq bad
        ldx #2
        jsr getBits
        bcs bad
        sta nBDir
cells:  lda #0
        sta cI
!:      jsr getCell
        bcs bad
        ldy cI
        sta nCell,y
        inc cI
        lda cI
        cmp #72
        bne !-
                                // the rest: only zeros in the last symbol, no symbol left over, the robots on floor
!:      lda rBits
        beq !+
        ldx #1
        jsr getBits
        bne bad
        jmp !-
!:      lda rI
        cmp codeN
        bne bad
        ldx nA
        lda nCell,x
        bne bad
        lda nBots
        cmp #2
        bne !+
        ldx nB
        lda nCell,x
        bne bad
!:      lda nGoal
        sta wsGoal
        lda nBots
        sta wsBots
        lda nA
        jsr xyOf
        stx wsAX
        sty wsAY
        lda nADir
        sta wsADir
        lda nB
        jsr xyOf
        stx wsBX
        sty wsBY
        lda nBDir
        sta wsBDir
        ldx #71
!:      lda nCell,x
        sta wsCell,x
        dex
        bpl !-
        lda #1
        sta wsDirty
        lda #SFX_CARD
        jsr sfxRun
        jmp wsEdit
}

// X, Y = x, y (1-9, 1-8) of the inside's cell A
xyOf: {
        ldy #1
!:      cmp #9
        bcc !+
        sbc #9
        iny
        bne !-
!:      tax
        inx
        rts
}

// A = the next X bits of codeSym (high bit first); carry set: there were not enough (Z: A is 0)
getBits: {
        lda #0
        sta t0
!:      jsr getBit
        rol t0
        dex
        bne !-
        lda rEnd
        cmp #1
        lda t0
        rts
}
// carry = the next bit (none left: rEnd)
getBit: {
        lda rBits
        bne have
        ldy rI
        cpy codeN
        bcc !+
        lda #1
        sta rEnd
        clc
        rts
!:      lda codeSym,y
        asl
        asl
        asl
        sta rAcc
        inc rI
        lda #5
        sta rBits
have:   dec rBits
        asl rAcc
        rts
}

// A = the next cell (carry set: no bits left)
getCell: {
        ldx #1
        jsr getBits
        bcs out
        beq floor
        ldx #1
        jsr getBits
        bcs out
        beq wall
        ldx #2
        jsr getBits
        bcs out
        cmp #3
        beq more
        tax
        lda cellOf3,x
        clc
        rts
more:   ldx #1
        jsr getBits
        bcs out
        tax
        lda cellOf5,x
        clc
        rts
wall:   lda #1
        clc
        rts
floor:  lda #0
        clc
out:    rts
}
cellOf3: .byte 2, 4, 8          // 1100 lift, 1101 red, 1110 blue
cellOf5: .byte 6, 10            // 11110 red on a lift, 11111 blue on a lift
// per cell (grid | item * 4): its bits and how many
cellBits: .byte 0, 2, 12, 0, 13, 0, 30, 0, 14, 0, 31
cellLen:  .byte 1, 2, 4, 1, 4, 1, 5, 1, 4, 1, 5
// the symbols: no I, O, 0 or 1 (they look alike); keyChar: the symbol + 1 of a key
codeAlpha: .text "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
.var alpha = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
.var keyCodes = Hashtable().put("A",10).put("B",28).put("C",20).put("D",18).put("E",14).put("F",21).put("G",26)
.eval keyCodes.put("H",29).put("J",34).put("K",37).put("L",42).put("M",36).put("N",39).put("P",41).put("Q",62)
.eval keyCodes.put("R",17).put("S",13).put("T",22).put("U",30).put("V",31).put("W",9).put("X",23).put("Y",25)
.eval keyCodes.put("Z",12).put("2",59).put("3",8).put("4",11).put("5",16).put("6",19).put("7",24).put("8",27)
.eval keyCodes.put("9",32)
.var keyTab = List()
.for (var i = 0; i < 64; i++) { .eval keyTab.add(0) }
.for (var i = 0; i < 32; i++) { .eval keyTab.set(keyCodes.get(alpha.charAt(i)), i + 1) }
keyChar: .fill 64, keyTab.get(i)
codeSym: .fill CODEMAX, 0
codeN:  .byte 0
inSym:  .fill CODEMAX, 0
inN:    .byte 0
cAcc:   .byte 0
cBits:  .byte 0
cI:     .byte 0
rI:     .byte 0
rBits:  .byte 0
rAcc:   .byte 0
rEnd:   .byte 0
nGoal:  .byte 0
nBots:  .byte 0
nA:     .byte 0
nADir:  .byte 0
nB:     .byte 0
nBDir:  .byte 0
nCell:  .fill 72, 0

// =====================================================================
//  the joystick in port 2 ($dc00, the keyboard's rows: it only gives a
//  false key when a key is held as well). Every move becomes a key code
//  (joyMap, per mode) that goes into keyQ like a real key; left and right
//  in the editor change the line's instruction (cycleOp). A direction
//  repeats when it is held; FIRE alone counts when it is let go, so FIRE
//  with a direction (joyMap's second half) does not also run the program.
// =====================================================================
.const J_NEXT = $fe             // joyMap: the next instruction (cycleOp)
.const J_PREV = $fd             //         the one before
.const J_DONE = $fc             //         solved: N, else F7
.const J_NONE = $ff

joyTick: {
        lda joyFakeN            // (tools/joytest.py: joyFake for joyFakeN frames)
        beq !+
        dec joyFakeN
        lda joyFake
        jmp have
!:      lda #$ff
        sta $dc00
        lda $dc00
        eor #$ff
have:   and #$1f
        sta joyNow                  // bits: 0 up, 1 down, 2 left, 3 right, 4 fire
        eor joyOld              // FIRE pressed now: no direction with it yet
        and joyNow
        and #$10
        beq !+
        lda #0
        sta joyUsed
!:      lda joyNow
        and #$0f
        beq nodir
        sta joyDir
        lda joyOld
        and #$0f
        cmp joyDir
        bne new
        inc joyCnt              // held: it repeats
        lda joyCnt
        cmp #24
        bcc fire
        lda #16
        sta joyCnt
        bne ev
new:    lda #0
        sta joyCnt
ev:     ldx #0                  // the first direction of joyDir
!:      lsr joyDir
        bcs !+
        inx
        bne !-
!:      lda joyNow
        and #$10
        beq !+
        inx                     // with FIRE: the second half
        inx
        inx
        inx
        lda #1
        sta joyUsed
!:      jsr joyKey
        jmp fire
nodir:  sta joyCnt
fire:   lda joyNow                  // FIRE let go now, without a direction: its own key
        eor #$ff
        and joyOld
        and #$10
        beq out
        lda joyUsed
        bne out
        ldx #8
        jsr joyKey
out:    lda joyNow
        sta joyOld
        rts
}

// event X (0-3 up down left right, 4-7 the same with FIRE, 8 FIRE): its key in this mode
joyKey: {
        lda mode
        asl
        asl
        asl
        adc mode                // 9 a mode
        stx t2
        adc t2
        tax
        lda joyMap,x
        cmp #J_NONE
        beq out
        cmp #J_NEXT
        beq next
        cmp #J_PREV
        beq prev
        cmp #J_DONE
        bne key
        lda rstatus             // solved: the next puzzle; else back to the program
        cmp #SOLVED
        beq !+
        lda #K_F7
        bne key
!:      lda #K_N
key:    jmp pushKey
next:   lda #1
        jmp cycleOp
prev:   lda #$ff
        jmp cycleOp
out:    rts
}

// the instruction of the line at the cursor: the next one (A = 1) or the one before (A = $ff) of this zone;
// on the empty line after the program a new one (the zone's first, or its last)
cycleOp: {
        sta t3
        lda demo
        bne out
        lda cursor
        cmp progN
        bcc line
        lda #0                  // a new line
        ldx t3
        bpl !+
        lda #NOPS
!:      jsr nextOp
        jmp insLine
line:   asl
        tax
        stx t2
        lda prog,x
        jsr nextOp
        ldx t2
        sta prog,x
        tay
        lda defArg,y
        sta prog+1,x
        lda opSnd,y             // its sound
        jsr robotNote
        jmp editDraw
out:    rts
}

// A = the zone's next instruction after A in direction t3 (wraps around 1 ... NOPS-1)
nextOp: {
        sta t1
loop:   lda t1
        clc
        adc t3
        bne !+
        lda #NOPS-1
!:      cmp #NOPS
        bcc !+
        lda #1
!:      sta t1
        lda lvZone
        asl
        asl
        asl
        asl
        ora t1
        tay
        lda zoneOps,y
        beq loop
        lda t1
        rts
}

joyOld:     .byte 0
joyCnt:     .byte 0
joyUsed:    .byte 0
joyNow:     .byte 0             // this frame's stick (its own: what a key does may change t0 ...)
joyDir:     .byte 0
joyFake:    .byte 0             // the tests' joystick
joyFakeN:   .byte 0
// per mode (EDIT RUN FAST STEP DONE CARD TITLE HELP ENDM WSHOP CODEM): up, down, left, right; the same with FIRE;
// FIRE
joyMap:
        .byte K_DOWN|SHIFT, K_DOWN, J_PREV, J_NEXT, K_PLUS, K_MINUS, K_DEL, K_RIGHT, K_F1        // EDIT
        .byte J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, K_F7              // RUN
        .byte J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, K_F7              // FAST
        .byte J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, K_F7              // STEP
        .byte K_TIP, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, K_F7, J_NONE, J_DONE               // DONE
        .byte J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, K_SPACE           // CARD
        .byte J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, K_SPACE           // TITLE
        .byte J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, K_SPACE           // HELP
        .byte J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, K_SPACE           // ENDM
        .byte K_DOWN|SHIFT, K_DOWN, K_RIGHT|SHIFT, K_RIGHT, J_NONE, J_NONE, J_NONE, J_NONE, K_F1  // WSHOP
        .byte J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, J_NONE, K_STOP            // CODEM
.errorif * - joyMap != 9 * 11, "joyMap: 9 events for each of the 11 modes"

// =====================================================================
//  around the puzzles: the zone cards, the title, the help, the end
// =====================================================================

clearScr: {
        ldx #0
!:      lda #32
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #1
        sta $d800,x
        sta $d900,x
        sta $da00,x
        sta $dae8,x
        inx
        bne !-
        rts
}

// sp, cp = row X, column Y (screen and colour RAM)
rowCol: {
        tya
        clc
        adc rowLo,x
        sta sp
        sta cp
        lda rowHi,x
        adc #0
        sta sp+1
        clc
        adc #>($d800-SCREEN)
        sta cp+1
        rts
}

// A characters of (tp) at row X, column Y, in colour colr
printAt: {
        sta t0
        jsr rowCol
        ldy #0
!:      lda (tp),y
        sta (sp),y
        lda colr
        sta (cp),y
        iny
        cpy t0
        bne !-
        rts
}

// tp += A
addTp: {
        clc
        adc tp
        sta tp
        bcc !+
        inc tp+1
!:      rts
}

// tile A (2 x 2 characters) at row X, column Y, in colour colr
putTile: {
        sta t2
        jsr rowCol
        ldy #0
        jsr two
        ldy #40
two:    lda t2
        sta (sp),y
        lda colr
        sta (cp),y
        iny
        inc t2
        lda t2
        sta (sp),y
        lda colr
        sta (cp),y
        inc t2
        rts
}

// tile A all around the screen (rows 1-22), in colour colr
frameTiles: {
        sta t3
        lda #0
        sta t1
top:    ldx #1
        ldy t1
        lda t3
        jsr putTile
        ldx #21
        ldy t1
        lda t3
        jsr putTile
        lda t1
        clc
        adc #2
        sta t1
        cmp #40
        bcc top
        lda #3
        sta t1
side:   ldx t1
        ldy #0
        lda t3
        jsr putTile
        ldx t1
        ldy #38
        lda t3
        jsr putTile
        lda t1
        clc
        adc #2
        sta t1
        cmp #21
        bcc side
        rts
}

// the 24 characters at (tp) (at most 19 used), centred, in the top border
// (the top border is open at the top only: characters 2-20 of the 24 show, so the name is centred there)
topName: {
        lda #32
        sta cbuf+21
        sta cbuf+22
        sta cbuf+23
        ldx #21
        jsr centre
        ldx #22
!:      lda cbuf-1,x
        sta cbuf,x
        dex
        bne !-
        lda #32
        sta cbuf
        lda #<cbuf
        sta tp
        lda #>cbuf
        sta tp+1
        lda #<SPRTOP
        sta bp
        lda #>SPRTOP
        sta bp+1
        jmp render
}

// the band's text: A low, X high
setBand: {
        sta msgP
        stx msgP+1
        lda #0
        sta msgI
        rts
}

// N: the next puzzle, if it is open; after the last one, solved: the end
nextKey: {
        ldx lvl
        inx
        cpx #NLEVELS
        bcc n
        lda mode
        cmp #DONE
        bne w
        lda rstatus
        cmp #SOLVED
        bne w
        jsr saveGame
        jmp showEnd
w:      ldx #0
n:      txa
        jsr isOpen
        bcc no
        pha
        jsr saveGame
        pla
        jmp newLevel
no:     rts
}

// P: the puzzle before
prevKey: {
        lda lvl
        beq out
        jsr saveGame
        lda lvl
        sec
        sbc #1
        jmp newLevel
out:    rts
}

// the keys on the card, the title, the help and the end (X = the key)
menuKey: {
        lda mode
        cmp #WSHOP
        bne !+
        jmp wsKey
!:      cmp #CODEM
        bne !+
        jmp codeKey
!:      cmp #CARD
        bne t
        cpx #K_STOP
        beq title
        cpx #K_SPACE
        beq !+
        cpx #K_F1
        bne out
!:      jmp closeCard
t:      cmp #TITLE
        bne h
        cpx #K_F1
        beq play
        cpx #K_SPACE
        beq play
        cpx #K_F5
        bne !+
        jmp wsOpen
!:      cpx #K_F3
        bne out
        lda #0
        jmp showHelp
play:   jmp startPlay
h:      cmp #HELP
        bne e
        cpx #K_STOP
        beq title
        cpx #K_SPACE
        beq !+
        cpx #K_F1
        bne out
!:      ldx helpPg
        inx
        cpx #NHELP
        bcs title
        txa
        jmp showHelp
e:      cpx #K_SPACE            // the end
        beq title
        cpx #K_STOP
        bne out
title:  jmp showTitle
out:    rts
}

// F1 on the title: the first unsolved puzzle (all solved: the first)
startPlay: {
        ldx #0
!:      lda medal,x
        beq f
        inx
        cpx #NLEVELS
        bne !-
        ldx #0
f:      txa
        jmp newLevel
}

// the zone's card: its wall all around, its name, what is new there
showCard: {
        lda #SFX_CARD
        jsr sfxRun
        lda lvZone
        sta cardZone
        lda #CARD
        sta mode
        jsr clearScr
        jsr zonePal
        ldx lvZone
        lda zoneWallMC,x
        sta colr
        lda zoneWall,x
        jsr frameTiles
        lda #<txtZone
        sta tp
        lda #>txtZone
        sta tp+1
        lda #7
        sta colr
        lda #6
        ldx #5
        ldy #17
        jsr printAt
        lda lvZone
        clc
        adc #'1'
        sta SCREEN + 5*40 + 22
        ldx lvZone              // its name, centred
        lda zoneNameLo,x
        sta tp
        lda zoneNameHi,x
        sta tp+1
        ldx #24
        jsr centre
        lda #<cbuf
        sta tp
        lda #>cbuf
        sta tp+1
        lda #1
        sta colr
        lda #24
        ldx #7
        ldy #8
        jsr printAt
        ldx lvZone
        lda cardLo,x
        sta tp
        lda cardHi,x
        sta tp+1
        lda #3
        sta colr
        lda #10
        sta t1
!:      lda #CARDW
        ldx t1
        ldy #3
        jsr printAt
        lda #CARDW
        jsr addTp
        inc t1
        lda t1
        cmp #10+CARDH
        bne !-
        lda #<txtSpace
        sta tp
        lda #>txtSpace
        sta tp+1
        lda #C_DIM
        sta colr
        lda #18
        ldx #18
        ldy #11
        jsr printAt
        ldx lvZone
        lda zoneNameLo,x
        sta tp
        lda zoneNameHi,x
        sta tp+1
        jsr topName
        lda #<bandCard
        ldx #>bandCard
        jmp setBand
}

// SPACE on the card: the puzzle
closeCard: {
        AddPtr(lp, LV_NAME, tp)
        jsr topName
        lda #EDIT
        jsr setMode
        jmp drawAll
}

// the logo, rows 2-6
drawLogo: {
        ldx #200
!:      lda logo-1,x
        sta SCREEN + 2*40 - 1,x
        dex
        bne !-
        lda #0
}
// the logo's rows in the colours from logoCols + A
logoCol: {
        sta t1
        lda #0
        sta t2
row:    lda t2
        clc
        adc t1
        and #7
        tax
        lda logoCols,x
        pha
        lda t2
        clc
        adc #2
        tax
        ldy #0
        jsr rowCol
        pla
        ldy #39
!:      sta (cp),y
        dey
        bpl !-
        inc t2
        lda t2
        cmp #5
        bne row
        rts
}

// the zones (rows 10-15), and a block per puzzle in its medal's colour
drawZones: {
        lda #<zoneList
        sta tp
        lda #>zoneList
        sta tp+1
        lda #1
        sta colr
        lda #10
        sta t1
!:      lda #24
        ldx t1
        ldy #5
        jsr printAt
        lda #24
        jsr addTp
        inc t1
        lda t1
        cmp #10+NZONES
        bne !-
        lda #0                  // the medals
        sta t3                  // the puzzle
        sta t1                  // its place in the zone
        lda #$ff
        sta t2                  // the zone before
med:    ldx t3
        lda lvlZone,x
        cmp t2
        beq !+
        sta t2
        lda #0
        sta t1
!:      lda t2
        clc
        adc #10
        tax
        lda t1
        clc
        adc #30
        tay
        jsr rowCol
        ldy #0
        ldx t3
        lda medal,x
        tax
        lda medalLamp,x
        sta (sp),y
        lda medalLampCol,x
        sta (cp),y
        inc t1
        inc t3
        lda t3
        cmp #NLEVELS
        bne med
        rts
}

showTitle: {
        lda #TITLE
        sta mode
        lda #$ff
        sta cardZone
        lda #SEC_TITLE
        jsr playSect
        jsr clearScr
        jsr titlePal
        jsr drawLogo
        jsr drawZones
        lda #<txtSub
        sta tp
        lda #>txtSub
        sta tp+1
        lda #3
        sta colr
        lda #34
        ldx #8
        ldy #3
        jsr printAt
        lda #<txtKeys
        sta tp
        lda #>txtKeys
        sta tp+1
        lda #7
        sta colr
        lda #38
        ldx #18
        ldy #1
        jsr printAt
        lda #6                  // the scene: the robot at the lift, a crate waiting at the other end
        sta tbX
        lda #2
        sta tbDir
        lda #0
        sta tbHold
        lda #T_CRATEL
        sta tbLift
        lda #TB_L-4             // the ground under it: bricks
        sta t3
!:      lda #ZWALL.get(0)
        sta colr
        lda #T_WALL
        ldx #22
        ldy t3
        jsr putTile
        lda t3
        clc
        adc #2
        sta t3
        cmp #TB_R+6
        bne !-
        jsr titleDraw
        lda #<txtTitleName
        sta tp
        lda #>txtTitleName
        sta tp+1
        jsr topName
        lda #<bandTitle
        ldx #>bandTitle
        jmp setBand
}

// help page A
showHelp: {
        sta helpPg
        lda #SFX_PAGE
        jsr sfxRun
        lda helpPg
        lda #HELP
        sta mode
        jsr clearScr
        ldx helpPg
        lda helpLo,x
        sta tp
        lda helpHi,x
        sta tp+1
        lda #7
        sta colr
        lda #HELPW
        ldx #2
        ldy #1
        jsr printAt
        jsr titlePal
        ldx #37                 // a pipe under the heading
!:      lda #C_PIPEH
        sta SCREEN + 3*40 + 1,x
        lda #8+1
        sta $d800 + 3*40 + 1,x
        dex
        bpl !-
        lda #1
        sta colr
        lda #4
        sta t1
!:      lda #HELPW
        jsr addTp
        lda #HELPW
        ldx t1
        ldy #1
        jsr printAt
        inc t1
        lda t1
        cmp #4+HELPH-1
        bne !-
        lda #<txtHelpName
        sta tp
        lda #>txtHelpName
        sta tp+1
        jsr topName
        lda #<bandHelp
        ldx #>bandHelp
        jmp setBand
}

// the end: the symphony; every 12 bars another zone lights up, then the logo
showEnd: {
        lda #ENDM
        sta mode
        lda #SEC_END
        jsr playSect
        jsr clearScr
        jsr titlePal
        jsr drawLogo
        jsr drawZones
        lda #<endText
        sta tp
        lda #>endText
        sta tp+1
        lda #3
        sta colr
        lda #17
        sta t1
!:      lda #ENDW
        ldx t1
        ldy #1
        jsr printAt
        lda #ENDW
        jsr addTp
        inc t1
        lda t1
        cmp #17+NEND
        bne !-
        lda #$ff
        sta endBar
        jsr endTick
        lda #<txtEndName
        sta tp
        lda #>txtEndName
        sta tp+1
        jsr topName
        lda #<bandEnd
        ldx #>bandEnd
        jmp setBand
}

// every frame at the end: on a new bar, the zones up to this one in their colours (the rest dim), and the
// block of the puzzle whose melody plays in white
endTick: {
        lda sbar
        cmp endBar
        beq out
        sta endBar
        jsr endPos
        stx t3                  // the zone of this bar (NZONES: the finale, all of them)
        lsr
        sta t0
        lda #$ff
        cpx #NZONES
        bcs !+
        jsr times6
        adc t0
!:      sta t0                  // the puzzle whose melody plays ($ff: none)
        jsr endBlocks
        lda #0
        sta t1
z:      ldx t1
        lda #C_DIM
        cpx t3
        beq on
        bcs dim
on:     lda zoneTxtCol,x
dim:    pha
        txa
        clc
        adc #10
        tax
        ldy #0
        jsr rowCol
        pla
        ldy #5
!:      sta (cp),y
        iny
        cpy #29
        bne !-
        inc t1
        lda t1
        cmp #NZONES
        bne z
        lda t3                  // the finale: the logo's colours move on every bar
        cmp #NZONES
        bcc out
        lda endBar
        jmp logoCol
out:    rts
}

// A = X * 6 (carry clear)
times6: {
        txa
        asl
        sta t2
        asl
        adc t2
        rts
}

// bar A of the end: X = its zone (NZONES: the finale), A = the bar in that zone
endPos: {
        ldx #0
!:      cmp #END_ZONE_BARS
        bcc d
        sbc #END_ZONE_BARS
        inx
        cpx #NZONES
        bne !-
d:      rts
}

// the blocks of the puzzles in their medals' colours, puzzle t0 in white
endBlocks: {
        lda #0
        sta t1                  // the puzzle
        sta t2                  // the zone
z:      lda t2
        clc
        adc #10
        tax
        ldy #30
        jsr rowCol
        ldy #0
b:      ldx t1
        lda #C_LAMPO            // the one that plays: a white lamp
        sta (sp),y
        lda #8+1
        cpx t0
        beq c
        lda medal,x
        tax
        lda medalLamp,x
        sta (sp),y
        lda medalLampCol,x
c:      sta (cp),y
        inc t1
        iny
        cpy #6
        bne b
        inc t2
        lda t2
        cmp #NZONES
        bne z
        rts
}

// every eighth at the end: the player's own solutions, 2 bars each, on the zone's chords (an unsolved puzzle rests)
endNote: {
        lda sbar
        jsr endPos
        cpx #NZONES
        bcs out
        stx lvZone              // robotNote: this zone's chords
        sta t1                  // the bar in the zone
        lsr
        sta t0
        jsr times6
        adc t0
        tax                     // the puzzle
        lda medal,x
        beq out
        txa
        jsr melPtr
        lda t1                  // its sound: 8 per bar, 16 in its 2 bars
        and #1
        asl
        asl
        asl
        sta t0
        lda rowN
        lsr
        ora t0
        lsr                     // 2 per byte: carry set for the low 4 bits
        tay
        lda (mel),y
        bcs lo
        lsr
        lsr
        lsr
        lsr
lo:     and #15
        jmp robotNote
out:    rts
}

// the title's scene (rows 20-21): a robot carries crates from the right to the lift on the left, a step on
// every eighth note of the music
titleTick: {
        lda rowN
        cmp tbRow
        beq out
        sta tbRow
        lsr
        bcs out
        lda tbX
        clc
        adc tbDir
        sta tbX
        cmp #TB_R               // at the crate: grab it, the lift is empty again
        bne !+
        lda #1
        sta tbHold
        lda #T_LIFT
        sta tbLift
        lda #$fe
        sta tbDir
        bne d
!:      cmp #TB_L               // at the lift: drop it, a new crate comes in
        bne d
        lda #0
        sta tbHold
        lda #T_CRATEL
        sta tbLift
        lda #2
        sta tbDir
d:      jmp titleDraw
out:    rts
}

titleDraw: {
        lda #ZWALL.get(0)
        sta colr
        lda #T_WALL
        ldx #20
        ldy #TB_L-4
        jsr putTile
        lda #T_WALL
        ldx #20
        ldy #TB_R+4
        jsr putTile
        lda #TB_L
        sta t3
!:      lda #ZFLOOR.get(0)
        sta colr
        lda #T_FLOOR
        ldx t3
        cpx #TB_R+2             // the crate's place: a crate while the robot is empty-handed
        bne f
        ldx tbHold
        bne f
        lda #MC_RED
        sta colr
        lda #T_CRATE
f:      ldx t3
        cpx tbX
        bne p
        ldx tbHold
        lda holdCol,x
        sta colr
        lda #T_ROBOTE
        ldx tbDir
        bpl p
        lda #T_ROBOTW
p:      ldx #20
        ldy t3
        jsr putTile
        lda t3
        clc
        adc #2
        sta t3
        cmp #TB_R+4
        bne !-
        lda tbLift              // the lift, with or without a crate on it
        ldx #MC_LIFT
        cmp #T_LIFT
        beq !+
        ldx #MC_RED
!:      stx colr
        ldx #20
        ldy #TB_L-2
        jmp putTile
}
tbX:    .byte 6
tbDir:  .byte 2
tbHold: .byte 0
tbLift: .byte 0
tbRow:  .byte 0

logoCols:   .byte 8+1, 8+7, 8+7, 8+7, 8+7, 8+7, 8+7, 8+1     // the logo's lit edges (multicolour)
// =====================================================================
//  the status strip in the top border: the registers as lamps, the
//  steps as an energy bar against the par, the medal this run heads for.
//  PAL: 8 sprites above the name (y STATY; irqTop moves them down to the
//  name at line TOPLINE). NTSC has no room above the name: there the
//  strip takes the name's place while the robots run.
// =====================================================================

// the strip's colours, y and pointers (PAL, after the band)
statYC: {
        ldx #7
!:      txa
        asl
        tay
        lda #STATY
        sta $d001,y
        dex
        bpl !-
        lda #0
        sta $d017
        jsr statCols
}
// the sprite pointers: the strip, or nothing
statPtrs: {
        ldx #7
        lda statOn
        beq off
!:      txa
        clc
        adc #SPRSTAT/64
        sta SCREEN+$3f8,x
        dex
        bpl !-
        rts
off:    lda #SPREMPTY/64
!:      sta SCREEN+$3f8,x
        dex
        bpl !-
        rts
}

statCols: {
        ldx #7
!:      lda statCol,x
        sta $d027,x
        dex
        bpl !-
        lda statMed
        sta $d027+6
        rts
}

// PAL, line TOPLINE: the strip is done, the same sprites show the name
irqTop: {
        sta za
        stx zx
        sty zy
        jsr topYC
        jsr topPtrs
        jsr barsOn
        asl $d019
        jsr fxTick
        lda za
        ldx zx
        ldy zy
        rti
}

// =====================================================================
//  the workshop (step 9): the player builds a room, then programs it
// =====================================================================

// F5 on the title: the workshop, with an empty program
wsOpen: {
        jsr clearProg
        lda #4
        sta wsCX
        sta wsCY
}
// building the room (also N or P in its puzzle: the program stays)
wsEdit: {
        lda #WSHOP
        sta mode
        jsr clearScr
        lda #<txtWsKeys
        sta tp
        lda #>txtWsKeys
        sta tp+1
        lda #2
        sta t1
!:      lda #3
        sta colr
        lda #16
        ldx t1
        ldy #24
        jsr printAt
        lda #16
        jsr addTp
        inc t1
        lda t1
        cmp #2+WSKEYS
        bne !-
        lda #<bandWs
        ldx #>bandWs
        jsr setBand
}
// the room again: the record, the screen, the task on top
wsShow: {
        jsr wsUnpack
        lda #NLEVELS            // (setLevel without its puzzle's index)
        sta lvl
        lda #<wsRec
        sta lp
        lda #>wsRec
        sta lp+1
        jsr setLevel.rec
        AddPtr(lp, LV_TASK, tp)
        ldx #40
        jsr centre
        ldx #39
!:      lda cbuf,x
        sta SCREEN,x
        lda #1
        sta $d800,x
        dex
        bpl !-
        lda #0
        sta wsBlink
        jsr drawPipe
        jmp drawRoom
}

// wsGoal ... wsCell into wsRec, a puzzle's record (tools/levels.py: 11 x 10, walls all around)
wsUnpack: {
        lda #11
        sta wsRec
        lda #10
        sta wsRec+1
        lda wsAX
        sta wsRec+2
        lda wsAY
        sta wsRec+3
        lda wsADir
        sta wsRec+4
        lda wsGoal
        sta wsRec+5
        lda #0
        sta wsRec+6             // no par
        sta wsRec+7
        sta wsRec+8
        lda wsBots
        sta wsRec+9
        lda wsBX
        sta wsRec+10
        lda wsBY
        sta wsRec+11
        lda wsBDir
        sta wsRec+12
        lda #NZONES-1           // the last zone's look, music and instructions: all of them
        sta wsRec+13
        ldx wsGoal              // the task
        lda wsTaskLo-1,x
        sta tp
        lda wsTaskHi-1,x
        sta tp+1
        ldy #39
!:      lda (tp),y
        sta wsRec+LV_TASK,y
        dey
        bpl !-
        ldx #11*10-1            // walls everywhere (cells of 11 x 10)
        lda #1
!:      sta wsRec+LV_CELLS,x
        dex
        bpl !-
        ldy #0                  // the inside
        lda #12                 // cell (1, 1)
        sta t0
        lda #8
        sta t1
ly:     ldx t0
        lda #9
        sta t2
lx:     lda wsCell,y
        sta wsRec+LV_CELLS,x
        inx
        iny
        dec t2
        bne lx
        lda t0
        clc
        adc #11
        sta t0
        dec t1
        bne ly
        rts
}

// the keys while building (X = the key, key = with SHIFT)
wsKey: {
        cpx #K_C
        bne !+
        jmp codeOpen
!:      cpx #K_STOP
        bne !+
        lda wsDirty             // the room changed: save it on the way out
        sta saveReq
        jsr saveGame
        jmp showTitle
!:      cpx #K_F1
        bne !+
        jmp wsTest
!:      cpx #K_RIGHT
        bne cdown
        lda key
        bmi left
        lda wsCX
        cmp #8
        bcs out
        inc wsCX
        bne moved
left:   lda wsCX
        beq out
        dec wsCX
        bpl moved
cdown:  cpx #K_DOWN
        bne put
        lda key
        bmi up
        lda wsCY
        cmp #7
        bcs out
        inc wsCY
        bne moved
up:     lda wsCY
        beq out
        dec wsCY
moved:  jmp drawRoom            // the cursor's old cell back to its colours
out:    rts
put:    cpx #26                 // G: the goal (red, blue, every crate)
        bne !+
        ldx wsGoal
        inx
        cpx #4
        bcc g
        ldx #1
g:      stx wsGoal
        jmp changed
!:      lda wsCY                // the cell under the cursor
        asl
        asl
        asl
        clc
        adc wsCY
        adc wsCX
        sta wsI
        jsr wsWho               // A: 1 robot A is here, 2 robot B, 0 none
        sta t3
        cpx #56                 // 1: robot A here, again: it turns
        bne !+
        lda t3
        cmp #2
        beq out
        cmp #1
        bne setA
        lda wsADir
        clc
        adc #1
        and #3
        sta wsADir
        jmp changed
setA:   ldx wsCX
        inx
        stx wsAX
        ldx wsCY
        inx
        stx wsAY
        jmp floor
!:      cpx #59                 // 2: robot B
        bne !+
        lda t3
        cmp #1
        beq out
        cmp #2
        bne setB
        lda wsBDir
        clc
        adc #1
        and #3
        sta wsBDir
        jmp changed
setB:   lda #2
        sta wsBots
        ldx wsCX
        inx
        stx wsBX
        ldx wsCY
        inx
        stx wsBY
        jmp floor
!:      ldy #0                  // what the key puts here: the new cell from the old one
!:      txa
        cmp wsPutKey,y
        beq f
        iny
        cpy #6
        bne !-
        rts
f:      lda t3                  // robot A stays; robot B goes
        cmp #1
        bne !+
        cpy #5                  // (SPACE and DEL on robot A: nothing)
        bcs out2
        jmp out2
!:      cmp #2
        bne !+
        lda #1
        sta wsBots
!:      ldx wsI
        lda wsCell,x
        and wsPutAnd,y
        ora wsPutOr,y
        sta t0
        and #3                  // a crate on a wall: the wall goes
        cmp #1
        bne !+
        lda t0
        cmp #4
        bcc !+
        and #$0c
        sta t0
!:      lda t0
        sta wsCell,x
        jmp changed
floor:  ldx wsI                 // a robot stands on floor
        lda #0
        sta wsCell,x
changed:
        lda #1
        sta wsDirty
        jmp wsShow
out2:   rts
}
// W wall, L lift (a crate stays on it), R red, B blue (the floor or lift stays), SPACE and DEL floor
wsPutKey: .byte 9, 42, 17, 28, 60, K_DEL
wsPutAnd: .byte 0, $0c, $03, $03, 0, 0
wsPutOr:  .byte 1, 2, 4, 8, 0, 0

// A: who stands on cell wsI (1 robot A, 2 robot B, 0 none)
wsWho: {
        lda wsCX
        clc
        adc #1
        cmp wsAX
        bne !+
        lda wsCY
        clc
        adc #1
        cmp wsAY
        bne !+
        lda #1
        rts
!:      lda wsBots
        cmp #2
        bne no
        lda wsCX
        clc
        adc #1
        cmp wsBX
        bne no
        lda wsCY
        clc
        adc #1
        cmp wsBY
        bne no
        lda #2
        rts
no:     lda #0
        rts
}

// every frame while building: the cursor's cell blinks white
wsTick: {
        lda tick
        and #15
        bne out
        lda wsBlink
        eor #1
        sta wsBlink
        bne on
        jmp drawRoom
on:     lda wsCY                // row oy + 2 (cy + 1), column ox + 2 (cx + 1)
        asl
        clc
        adc #2
        adc oy
        tax
        lda wsCX
        asl
        clc
        adc #2
        adc ox
        clc
        adc rowLo,x
        sta cp
        lda rowHi,x
        adc #0
        sta sp+1
        adc #>($d800-SCREEN)
        sta cp+1
        lda cp
        sta sp
        ldx #3
!:      ldy cOff,x
        lda #8+1
        sta (cp),y
        txa
        clc
        adc #C_CURSORT
        sta (sp),y
        dex
        bpl !-
out:    rts
cOff:   .byte 0, 1, 40, 41
}

// F1: test the room - if a crate of the goal's kind is still off a lift
wsTest: {
        ldx #71
!:      lda wsCell,x
        and #3
        cmp #2
        beq next
        lda wsCell,x
        lsr
        lsr
        beq next
        jsr isGoalW
        bcs ok
next:   dex
        bpl !-
        lda #<bandWsNo
        ldx #>bandWsNo
        jmp setBand
ok:     lda wsDirty
        beq !+
        sta saveReq             // saved when leaving the room (N, P, RUN/STOP)
!:      jsr wsShow
        lda #EDIT
        jsr setMode
        jmp drawAll
}
// carry = item A is of wsGoal's kind (X stays)
isGoalW: {
        ldy wsGoal
        cpy #3
        beq yes
        sta tg
        cpy tg
        beq yes
        clc
        rts
yes:    sec
        rts
}

wsCX:   .byte 4
wsCY:   .byte 4
wsI:    .byte 0
wsBlink: .byte 0
wsDirty: .byte 0
wsRec:  .fill LV_NAME, 0
        .text WS_NAME
        .fill 24 - WS_NAME.size(), 32
        .fill WSREC - LV_TASK, 0
.errorif LV_TASK != LV_NAME + 24, "the workshop's record: the name is 24 characters"
wsTaskLo: .byte <wsTask1, <wsTask2, <wsTask3
wsTaskHi: .byte >wsTask1, >wsTask2, >wsTask3

// =====================================================================
//  copper bars in the side borders and the rising lifts (step 8)
// =====================================================================

// the first bar's IRQ (from irqTop on PAL, irqOn on NTSC)
barsOn: {
        lda #0
        sta barK
        lda #<irqBar
        sta $fffe
        lda #>irqBar
        sta $ffff
        lda #BAR0
        sta $d012
        rts
}

// lines 53, 57, ... 245: the border's colour for the next 4 lines. The write lands
// while the beam draws the screen (cycles 16-55), where no border shows: no ragged edge.
irqBar: {
        sta za
        stx zx
        lda barK
        clc
        adc barRoll
        and #15
        ora barBase
        tax
        lda barPal,x
        sta $d020
        ldx barK
nx:     inx
        cpx #NBARS
        beq last
        lda barLine,x
        cmp $d012               // late (the music on NTSC)? skip the lines gone by
        beq nx
        bcc nx
        sta $d012
        stx barK
        asl $d019
        lda za
        ldx zx
        rti
last:   lda #<irqA
        sta $fffe
        lda #>irqA
        sta $ffff
        lda #LINEA
        sta $d012
        asl $d019
        lda za
        ldx zx
        rti
}

// once a frame: the bars roll on with every row of the music, in the zone's colours
// (the title: its own); the lift's arrow rises one frame on every eighth note
fxTick: {
        lda rowN
        cmp fxRow
        beq out
        sta fxRow
        dec barRoll             // the bars move down
        ldx lvZone
        lda mode
        cmp #TITLE
        bne !+
        ldx #NZONES
!:      txa
        asl
        asl
        asl
        asl
        sta barBase
        lda fxRow
        lsr
        and #3
        cmp liftF
        beq out
        sta liftF
        asl                     // A*32: the frame
        asl
        asl
        asl
        asl
        tax
        ldy #0
!:      lda liftFrames,x
        sta FONT + T_LIFT*8,y
        inx
        iny
        cpy #32
        bne !-
out:    rts
}

barK:   .byte 0
barRoll: .byte 0
barBase: .byte 0
fxRow:  .byte $ff
liftF:  .byte 0
barLine: .fill NBARS, BAR0 + i*4
// 16 colours per zone (the bars' period: 64 lines), the title last; built around the zone's wall colour
barPal: .byte 0,0,0,0,0,0,11,12,15,1,15,12,11,0,0,0      // loading bay: grey
        .byte 0,0,0,0,0,0,9,8,10,7,10,8,9,0,0,0           // turning engine: orange
        .byte 0,0,0,0,0,0,6,14,3,1,3,14,6,0,0,0           // sensor hall: light blue
        .byte 0,0,0,0,0,0,11,5,13,1,13,5,11,0,0,0         // counting room: green
        .byte 0,0,0,0,0,0,2,4,10,1,10,4,2,0,0,0           // the heart: purple
        .byte 0,0,0,0,0,0,9,2,8,7,8,2,9,0,0,0             // the control room: red and amber
        .byte 6,14,3,13,7,10,8,2,9,2,8,10,7,13,3,14       // the title: every colour
liftFrames: LiftFrames()

// at the start: an empty strip with the medal's shape
statInit: {
        ldx #0
        txa
!:      sta SPRSTAT,x
        sta SPRSTAT+$100,x
        inx
        bne !-
        ldy #0
        ldx #0
!:      lda medShape,y
        sta SPRSTAT + 6*64 + 6*3 + 1,x
        inx
        inx
        inx
        iny
        cpy #10
        bne !-
}
// a new puzzle: draw everything again
statForce: {
        lda #$ff
        sta lastS+1
        sta lastBots
        rts
}

// every frame: which strip, then what changed
statTick: {
        ldx #0
        lda mode
        cmp #DONE+1
        bcs set                 // the card, the title, the help, the end: none
        ldy ntsc
        beq on
        cmp #EDIT               // NTSC: the name while editing
        beq set
on:     inx
set:    stx statOn
        txa
        bne !+
        rts
!:      jsr statMedal
        jsr statLamps
        jmp statBar
}

// the medal the program heads for: gold, one less above the par of lines, one less above the par of steps
statMedal: {
        ldx #0
        lda mode
        cmp #DONE
        bne live
        lda rstatus
        cmp #SOLVED
        bne col                 // failed: none
live:   jsr totalN
        ldx #3
        cmp parL
        beq !+
        bcc !+
        dex
!:      lda parS
        cmp rsteps
        lda parS+1
        sbc rsteps+1
        bcs col                 // rsteps <= parS
        dex
col:    lda medalCol,x
        sta statMed
        rts
}

// the register of each robot as 8 lamps (bit 7 on the left)
statLamps: {
        lda botA
        cmp lastA
        bne draw
        lda botA+1
        cmp lastA+1
        bne draw
        lda nbots
        cmp lastBots
        bne draw
        rts
draw:   lda botA
        sta lastA
        lda botA+1
        sta lastA+1
        lda nbots
        sta lastBots
        lda #0                  // sprites 0-2, rows 6-15: clear
        ldx #10*3-1
!:      sta SPRSTAT + 6*3,x
        sta SPRSTAT + 64 + 6*3,x
        sta SPRSTAT + 128 + 6*3,x
        dex
        bpl !-
        lda nbots
        cmp #2
        beq two
        ldx #9*3                // one robot: rows 9-12, no letter
        lda botA
        ldy #0
        jmp lampRow
two:    ldx #6*3                // A: rows 6-9, B: rows 12-15
        lda botA
        ldy #1
        jsr lampRow
        ldx #12*3
        lda botA+1
        ldy #2
}
// the lamps of value A from row X/3 (4 rows), letter Y (0 none, 1 A, 2 B) on their left
lampRow: {
        sta t0
        sty t1
        stx t2
        ldy #0
cap:    lda capB,y              // rows 0 and 3: the same, lit or not
        sta SPRSTAT + 64,x
        sta SPRSTAT + 128,x
        sta SPRSTAT + 64 + 9,x
        sta SPRSTAT + 128 + 9,x
        inx
        iny
        cpy #3
        bne cap
        lda t0                  // rows 1 and 2: the high 4 bits in sprite 1
        lsr
        lsr
        lsr
        lsr
        jsr times3
        ldx t2
        lda midTab,y
        sta SPRSTAT + 64 + 3,x
        sta SPRSTAT + 64 + 6,x
        lda midTab+1,y
        sta SPRSTAT + 64 + 4,x
        sta SPRSTAT + 64 + 7,x
        lda midTab+2,y
        sta SPRSTAT + 64 + 5,x
        sta SPRSTAT + 64 + 8,x
        lda t0                  // ... the low 4 in sprite 2
        and #15
        jsr times3
        lda midTab,y
        sta SPRSTAT + 128 + 3,x
        sta SPRSTAT + 128 + 6,x
        lda midTab+1,y
        sta SPRSTAT + 128 + 4,x
        sta SPRSTAT + 128 + 7,x
        lda midTab+2,y
        sta SPRSTAT + 128 + 5,x
        sta SPRSTAT + 128 + 8,x
        lda t1                  // the letter: sprite 0, its last 8 pixels (the only ones on the screen)
        beq out
        asl
        asl
        tay
        lda letters,y
        sta SPRSTAT + 2,x
        lda letters+1,y
        sta SPRSTAT + 5,x
        lda letters+2,y
        sta SPRSTAT + 8,x
        lda letters+3,y
        sta SPRSTAT + 11,x
out:    rts
}

// Y = A * 3 (A < 16)
times3: {
        sta t3
        asl
        adc t3
        tay
        rts
}

// the energy bar: full at the start, empty at the par of steps (72 pixels in sprites 3-5)
statBar: {
        lda rsteps
        cmp lastS
        bne draw
        lda rsteps+1
        cmp lastS+1
        bne draw
        rts
draw:   lda rsteps+1
        sta lastS+1
        lda rsteps
        sta lastS
        lda #0                  // used = rsteps * 72 / parS (rsteps < parS < 910)
        sta t0
        lda rsteps
        cmp parS
        lda rsteps+1
        sbc parS+1
        bcs empty
        lda rsteps
        sta num
        lda rsteps+1
        sta num+1
        ldx #3
!:      asl num
        rol num+1
        dex
        bne !-
        lda num                 // * 8
        sta t1
        lda num+1
        sta t2
        ldx #3
!:      asl num
        rol num+1
        dex
        bne !-
        lda num                 // * 64 + * 8
        clc
        adc t1
        sta num
        lda num+1
        adc t2
        sta num+1
        ldx #0
dv:     lda num
        sec
        sbc parS
        tay
        lda num+1
        sbc parS+1
        bcc dd
        sta num+1
        sty num
        inx
        bne dv
dd:     lda #72
        stx t1
        sec
        sbc t1
        sta t0                  // the pixels left
empty:  lda t0
        lsr
        lsr
        lsr
        sta t1                  // full bytes
        ldx #0
fl:     cpx t1
        bcs pt
        lda #$ff
        sta barB,x
        inx
        bne fl
pt:     cpx #9
        bcs caps
        lda t0
        and #7
        tay
        lda leftMask,y
        sta barB,x
        inx
zr:     cpx #9
        bcs caps
        lda #0
        sta barB,x
        inx
        bne zr
caps:   lda barB                // inside the frame, a pixel from its ends
        and #$3f
        ora #$80
        sta barB
        lda barB+8
        and #$fc
        ora #$01
        sta barB+8
        ldx #8
wr:     ldy barOff,x
        lda barB,x
    .for (var r = 9; r <= 12; r++) {
        sta SPRSTAT + 3*64 + r*3,y
    }
        lda frameB,x
        sta SPRSTAT + 3*64 + 8*3,y
        sta SPRSTAT + 3*64 + 13*3,y
        lda #$ff
        sta SPRSTAT + 3*64 + 7*3,y
        sta SPRSTAT + 3*64 + 14*3,y
        dex
        bpl wr
        rts
}

statOn:     .byte 0
statMed:    .byte 11
lastA:      .byte 0, 0
lastBots:   .byte $ff
lastS:      .word $ffff
barB:       .fill 9, 0
//                 letter lamps lamps bar: red orange green  medal  -
statCol:    .byte 1,     7,    7,        2,  8,     13,    11,    0
barOff:     .fill 9, floor(i/3)*64 + mod(i, 3)
frameB:     .byte $80, 0, 0, 0, 0, 0, 0, 0, $01
leftMask:   .byte $00, $80, $c0, $e0, $f0, $f8, $fc, $fe
// a lamp: 4 pixels in 6, its middle rows lit (XXXX) or not (X..X); bit 7 of the register on the left
midTab:
    .for (var n = 0; n < 16; n++) {
        .var v = 0
        .for (var i = 0; i < 4; i++) {
            .eval v = v * 64 + ([[n >> [3 - i]] & 1] == 1 ? %011110 : %010010)
        }
        .byte [v >> 16] & 255, [v >> 8] & 255, v & 255
    }
capB:       .byte %00110000, %11000011, %00001100
//          the letters A and B: 3 pixels, 4 rows, at the right of the byte
letters:    .byte 0, 0, 0, 0
            .byte %00000100, %00001010, %00001110, %00001010
            .byte %00001100, %00001110, %00001010, %00001110
// the medal on its ribbon: 6 pixels in the middle of sprite 6, rows 6-15
medShape:   .byte %10000100 >> 1 | 0, %01001000 >> 1 | 0
            .byte %00110000 >> 1, %01111000 >> 1, %01111000 >> 1, %01111000 >> 1
            .byte %01111000 >> 1, %01111000 >> 1, %01111000 >> 1, %00110000 >> 1
.errorif * > $d000, "the code runs into the I/O at $d000"
