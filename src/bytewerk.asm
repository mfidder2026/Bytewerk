// =====================================================================
//  BYTEWERK - step 0: the border test
//
//  All four borders open:
//  - top and bottom: at line 249 the screen goes to 24 rows, so the
//    bottom border is never switched on (it would be at line 251 with 25
//    rows, at 247 with 24); after the LED band it goes back to 25 rows
//  - a strip of 8 sprites in the top border (the title)
//  - the LED band in the bottom border: 8 x- and y-expanded sprites edge
//    to edge, with the side borders open on every line of the band
//
//  The side borders: in 38 columns the right border starts at x = $14f,
//  in 40 columns at $158. A switch to 38 columns between the two (cycle
//  56 on PAL) and back later in the line keeps the border off. In the band
//  the sprite DMA stops the CPU at the end of every line (it reads the 8
//  sprites); the CPU goes on at the same cycle every line, so one loop
//  with a fixed number of cycles hits cycle 56 every time:
//      dec $d016 (writes at cycles 55 and 56; the next read waits for the
//      DMA) / sta $d021 / inc $d016 / ... / dec $d016
//  Only the entry needs a stable start: a double raster IRQ (jitter 0-1
//  cycle) and a delay. The delays are command line values, so that
//  tools/tune.py can find them for PAL and NTSC.
// =====================================================================

.encoding "screencode_upper"

// the delays (tools/tune.py): D before the first line, P in the line loop
.var DPAL  = cmdLineVars.containsKey("DPAL")  ? cmdLineVars.get("DPAL").asNumber()  : 88
.var PPAL  = cmdLineVars.containsKey("PPAL")  ? cmdLineVars.get("PPAL").asNumber()  : 19
.var DNTSC = cmdLineVars.containsKey("DNTSC") ? cmdLineVars.get("DNTSC").asNumber() : 89
.var PNTSC = cmdLineVars.containsKey("PNTSC") ? cmdLineVars.get("PNTSC").asNumber() : 20
.var SPRX  = cmdLineVars.containsKey("SPRX")  ? cmdLineVars.get("SPRX").asNumber()  : 0

.const LINEA = 249              // 24 rows here (lines 248-250)
.const LINEB = 252              // the double IRQ: 252, then 253
.const BANDY = 255              // the LED band's sprites (y-expanded: 42 lines)
.const BANDN = 42               // lines in the loop: 254-295 (PAL)
.const BANDNT = 24              // NTSC: 254-262 and 0-14 (lines 25 and up are the top of the screen)
.const TOPY  = 34               // the title strip in the top border (letters: lines 40-47)
.const BANDROW = 1              // the band's letters: sprite rows 1-8 (lines 257-272, NTSC too)

.const SPRMSB = [SPRX + 6*48 > 255 ? $40 : 0] | [SPRX + 7*48 > 255 ? $80 : 0]
.const SPRBAND = $2000          // 8 sprites, pointers $80-$87
.const SPRTOP  = $2200          // 8 sprites, pointers $88-$8f
.const FONT    = $3000          // the upper case set from the character ROM
.const SCREEN  = $0400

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

BasicUpstart2(start)

*=$0810 "Code"
start:  sei
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #$33                // the character ROM at $d000
        sta $01
        ldx #0
!:      lda $d000,x
        sta FONT,x
        lda $d100,x
        sta FONT+$100,x
        lda $d200,x
        sta FONT+$200,x
        lda $d300,x
        sta FONT+$300,x
        inx
        bne !-
        lda #$35                // KERNAL and BASIC off, I/O on
        sta $01
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        jsr ntscCheck

        lda #0
        sta $3fff               // the open border shows this byte: nothing
        sta $d020
        sta $d021
        sta frame
        sta tick
        sta bitsLeft
        sta msgI
        lda #2                  // red border: where it is still closed
        sta $d020
        lda #$1b
        sta $d011
        lda #$c8                // 40 columns, no x scroll
        sta $d016
        lda #$14                // screen $0400, characters $1000 (ROM)
        sta $d018
        jsr screenInit

        // sprites: clear, then the title
        ldx #0
        txa
!:      sta SPRBAND,x
        sta SPRBAND+$100,x
        sta SPRTOP,x
        sta SPRTOP+$100,x
        inx
        bne !-
        lda #<topText
        sta tp
        lda #>topText
        sta tp+1
        lda #<SPRTOP
        sta bp
        lda #>SPRTOP
        sta bp+1
        jsr render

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
        jsr topSprites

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
        bne main
        ldx #BANDN-1            // rotate the colours of the band
        lda bandCol+BANDN-1
        pha
!:      lda bandCol-1,x
        sta bandCol,x
        dex
        bne !-
        pla
        sta bandCol
        jmp main

nmi:    rti

// ---------------------------------------------------------------------
// line 249: 24 rows (the bottom border stays open), the band's sprites
irqA: {
        sta za
        stx zx
        sty zy
        lda #$13                // 24 rows, screen on, y scroll 3
        sta $d011
        // unrolled: irqB1 must be set before line 252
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

// line 252: the first half of the double IRQ. The next one comes while
// the CPU runs NOPs: 0 or 1 cycle late.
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
        jmp *                   // (never: the IRQ comes in the NOPs)
}

.align $100
// line 253, 0-1 cycle after its start: the LED band, lines 254-295
irqB2: {
        txs                     // forget irqB1's interrupted NOPs
        lda ntsc
        bne nt
        Band(DPAL, PPAL, BANDN)
        jmp done
nt:     Band(DNTSC, PNTSC, BANDNT)
done:   lda #0
        sta $d021
        lda #$1b                // 25 rows again
        sta $d011
        jsr topSprites
        lda #<irqA
        sta $fffe
        lda #>irqA
        sta $ffff
        lda #LINEA
        sta $d012
        inc frame
        asl $d019
        lda za
        ldx zx
        ldy zy
        rti
}
.errorif floor(irqB2/256) != floor(*/256), "irqB2 must stay in one page (branch timing)"

// a delay of D cycles, then N lines with the side borders open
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

// the title strip in the top border
topSprites: {
        ldx #7
!:      txa
        asl
        tay
        lda #TOPY
        sta $d001,y
        lda topSprCol,x
        sta $d027,x
        txa
        clc
        adc #SPRTOP/64
        sta SCREEN+$3f8,x
        dex
        bpl !-
        lda #0
        sta $d017
        rts
}

// ---------------------------------------------------------------------
// the LED band: one bit (2 pixels) to the left per frame
scroll: {
        lda bitsLeft
        bne go
        ldy msgI                // the next character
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
!:      lda $d011               // wait for a line below 256 ...
        bmi !-
!:      lda $d011               // ... then for line 256
        bpl !-
!:      lda $d012               // count on while bit 8 stays set
        cmp #$08
        bcs pal
        lda $d011
        bmi !-
        lda #1
        sta ntsc
pal:    rts
}

screenInit: {
        ldx #0
!:      lda #$20
        sta SCREEN,x
        sta SCREEN+$100,x
        sta SCREEN+$200,x
        sta SCREEN+$2e8,x
        lda #14
        sta $d800,x
        sta $d900,x
        sta $da00,x
        sta $dae8,x
        inx
        bne !-
        ldx #39
!:      lda info0,x
        sta SCREEN+2*40,x
        lda info1,x
        sta SCREEN+6*40,x
        lda info2,x
        sta SCREEN+8*40,x
        lda info3,x
        sta SCREEN+10*40,x
        lda info4,x
        sta SCREEN+11*40,x
        lda #1
        sta $d800+2*40,x
        dex
        bpl !-
        ldy #0                  // PAL or NTSC
        lda ntsc
        beq !+
        ldy #4
!:      ldx #0
!:      lda sysName,y
        sta SCREEN+22*40+18,x
        iny
        inx
        cpx #4
        bne !-
        rts
}

// ---------------------------------------------------------------------
sprXL:  .fill 8, <(SPRX + i*48)
chOffL: .fill 24, <(floor(i/3)*64 + mod(i, 3) + 6*3)
chOffH: .fill 24, >(floor(i/3)*64 + mod(i, 3) + 6*3)
r3:     .fill 8, i*3
topSprCol:  .byte 1, 15, 12, 11, 11, 12, 15, 1

topText:
        .text "    B Y T E W E R K     "
message:
        .text "BYTEWERK  -  ALL FOUR BORDERS OPEN  -  STEP 0: THE BORDER TEST  -  "
        .text "THIS BAND RUNS FROM EDGE TO EDGE, IN THE BOTTOM BORDER  -  "
        .byte 0

info0:  .text "    BYTEWERK  -  STEP 0: BORDER TEST    "
info1:  .text " TOP BORDER: THE TITLE, 8 SPRITES       "
info2:  .text " BOTTOM BORDER: THE LED BAND            "
info3:  .text " SIDE BORDERS OPEN IN THE BAND: THE     "
info4:  .text " SPRITE DMA KEEPS EVERY LINE IN STEP    "
sysName: .text "PAL NTSC"

.align $100
bandCol:
        .byte 6, 6, 14, 14, 3, 3, 1, 1, 3, 3, 14, 14, 6, 6, 11, 11
        .byte 4, 4, 10, 10, 7, 7, 1, 1, 7, 7, 10, 10, 4, 4, 11, 11
        .byte 9, 9, 8, 8, 7, 7, 8, 8, 9, 9
.errorif * - bandCol != BANDN, "bandCol: one colour per line"
