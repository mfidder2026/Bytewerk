// =====================================================================
//  player.asm - the music player of the Bytewerk intro (data: gen/music.asm)
//
//  Three voices, each with an order list of patterns. A pattern is a byte
//  stream (see tools/music.py): instrument, length, chord, free, note/rest.
//  Per frame and voice: the gate timer, a pitch drop (drums), an arpeggio
//  (chords on one voice), a pulse sweep. Voice 1 runs through the low pass
//  filter; its cutoff opens on every note and closes again (a pluck).
//  The player counts rows, bars and sections; the intro follows mSect.
//  NTSC: every 6th frame is skipped, so the tempo is the same.
//  hits: bit v is set when voice v starts a note (the intro clears it).
//  sfxNote plays a note on voice 3 while its pattern is "free".
// =====================================================================

// zero page (see intro.asm): mpp (2), mop (2), mfl (2), mfh (2), mso, mi, mv, mt

// A = the section to start with
mInit: {
        sta mSect
        tax
        lda secOrd0,x
        sta vPos+0
        lda secOrd1,x
        sta vPos+1
        lda secOrd2,x
        sta vPos+2
        lda #0
        sta sbar
        sta rowN
        sta hits
        ldx #$18
!:      sta $d400,x
        dex
        bpl !-
        lda #ROWF
        sta rowF
        lda #5
        sta ntSkip
        lda #$71                // resonance 7, voice 1 through the filter
        sta $d417
        lda #$1f                // low pass, volume 15
        sta $d418
        lda #$20
        sta fcut
        lda ntsc                // the frequency table
        bne nt
        lda #<freqLoP
        ldx #>freqLoP
        ldy #<freqHiP
        sty mfh
        ldy #>freqHiP
        jmp tab
nt:     lda #<freqLoN
        ldx #>freqLoN
        ldy #<freqHiN
        sty mfh
        ldy #>freqHiN
tab:    sta mfl
        stx mfl+1
        sty mfh+1
        ldx #2
!:      lda #0
        sta vFree,x
        sta vChord,x
        sta vGateT,x
        sta vNote,x
        sta vIns,x
        lda #1
        sta vCnt,x
        lda #16*ROWF
        sta vLenF,x
        jsr loadPat
        lda mpp
        sta vPL,x
        lda mpp+1
        sta vPH,x
        dex
        bpl !-
        rts
}

// one frame
mTick: {
        lda ntsc
        beq go
        dec ntSkip
        bpl go
        lda #5
        sta ntSkip
        rts
go:     lda sfxN
        beq !+
        jsr sfxPlay
!:      ldx #2
!:      lda sidOff,x
        sta mso
        jsr voice
        dex
        bpl !-
        lda fcut                // the filter closes
        cmp #$1c
        bcc !+
        sbc #2
        sta fcut
!:      sta $d416
        dec rowF                // rows, bars, sections
        bne done
        lda #ROWF
        sta rowF
        inc rowN
        lda rowN
        cmp #16
        bne done
        lda #0
        sta rowN
        inc sbar
        ldy mSect
        lda sbar
        cmp secBars,y
        bne done
        lda #0
        sta sbar
        cpy #NSECT-1            // the last section loops
        beq done
        inc mSect
done:   rts
}

// voice X (mso = its SID offset)
voice: {
        dec vCnt,x
        bne fx
        jmp nextEv
fx:     lda vGateT,x
        beq !+
        dec vGateT,x
        bne !+
        lda vWave,x             // gate off: the release
        and #$fe
        ldy mso
        sta $d404,y
!:      lda vNote,x
        bne !+
        rts
!:      ldy vIns,x
        lda insDrop,y           // pitch drop
        beq noDrop
        sta mt
        lda vFreqH,x
        sec
        sbc mt
        bcc low
        bne !+
low:    lda #1
!:      sta vFreqH,x
noDrop: lda insFlags,y
        and #1
        beq plain
        lda vChord,x            // arpeggio: note + 0 / 3 or 4 / 7
        beq plain
        sta mt
        asl
        adc mt                  // chord * 3
        adc vArp,x
        tay
        lda vNote,x
        clc
        adc arpTab,y
        tay
        lda (mfl),y
        sta mt
        lda (mfh),y
        ldy mso
        sta $d401,y
        lda mt
        sta $d400,y
        ldy vArp,x
        iny
        cpy #3
        bne !+
        ldy #0
!:      tya
        sta vArp,x
        jmp pulse
plain:  ldy mso
        lda vFreqL,x
        sta $d400,y
        lda vFreqH,x
        sta $d401,y
pulse:  ldy vIns,x
        lda insFlags,y
        and #2
        beq !+
        lda vPwL,x              // pulse sweep
        clc
        adc #$18
        sta vPwL,x
        lda vPwH,x
        adc #0
        and #$0f
        sta vPwH,x
        ldy mso
        sta $d403,y
        lda vPwL,x
        sta $d402,y
!:      rts
}

// the next event of voice X
nextEv: {
        lda vPL,x
        sta mpp
        lda vPH,x
        sta mpp+1
        ldy #0
rd:     lda (mpp),y
        iny
        cmp #$ff
        bne !+
        jsr nextPat
        ldy #0
        beq rd
!:      cmp #$93
        bne !+
        lda #1
        sta vFree,x
        bne rd
!:      cmp #$90
        bcc !+
        and #$0f
        sta vChord,x
        jmp rd
!:      cmp #$80
        bcc !+
        and #$0f
        sta vIns,x
        jmp rd
!:      cmp #$60
        bcc ev
        sbc #$5f                // rows * ROWF frames
        sta mt
        asl
        adc mt
        asl
        sta vLenF,x
        jmp rd
ev:     pha                     // a note or a rest: keep the position
        tya
        clc
        adc mpp
        sta vPL,x
        lda mpp+1
        adc #0
        sta vPH,x
        lda vLenF,x
        sta vCnt,x
        pla
        beq rest
        jmp noteOn
rest:   lda vFree,x             // free: the intro's own note goes on
        bne !+
        sta vNote,x
        sta vGateT,x
        lda vWave,x
        and #$fe
        ldy mso
        sta $d404,y
!:      rts
}

// the next pattern of voice X: mpp
nextPat: {
        inc vPos,x
}
loadPat: {
        lda ordL,x
        sta mop
        lda ordH,x
        sta mop+1
again:  ldy vPos,x
        lda (mop),y
        cmp #$fe
        bne !+
        iny
        lda (mop),y
        sta vPos,x
        jmp again
!:      tay
        lda patLo,y
        sta mpp
        lda patHi,y
        sta mpp+1
        lda #0
        sta vFree,x
        sta vChord,x
        rts
}

// a note: A = note, X = voice, mso = its SID offset, vIns = the instrument
noteOn: {
        sta vNote,x
        tay
        lda (mfl),y
        sta vFreqL,x
        lda (mfh),y
        sta vFreqH,x
        lda #0
        sta vArp,x
        stx mv
        ldy vIns,x
        sty mi
        lda insPWLo,y
        sta vPwL,x
        lda insPWHi,y
        sta vPwH,x
        lda insWave,y
        sta vWave,x
        lda vLenF,x             // the gate goes off insGate frames before the end
        sec
        sbc insGate,y
        beq !+
        bcs !++
!:      lda #1
!:      sta vGateT,x
        cpx #0                  // voice 1: open the filter
        bne !+
        lda insFlags,y
        and #4
        beq lowF
        lda #$68
        bne setF
lowF:   lda #$34
setF:   sta fcut
!:      ldx mi
        ldy mso
        lda insWave,x
        and #$fe
        sta $d404,y
        lda insAD,x
        sta $d405,y
        lda insSR,x
        sta $d406,y
        ldx mv
        lda vPwL,x
        sta $d402,y
        lda vPwH,x
        sta $d403,y
        lda vFreqL,x
        sta $d400,y
        lda vFreqH,x
        sta $d401,y
        lda vWave,x
        sta $d404,y
        lda bit3,x
        ora hits
        sta hits
        rts
}

// the intro plays a note on voice 3: A = note, Y = instrument, X = gate frames.
// Only a request: the player plays it at its next frame (in the IRQ).
sfxNote: {
        sty sfxI
        stx sfxG
        sta sfxN
        rts
}
sfxPlay: {
        ldx #2
        lda sfxI
        sta vIns+2
        lda #14
        sta mso
        lda sfxN
        jsr noteOn
        lda sfxG
        sta vGateT+2
        lda #0
        sta sfxN
        rts
}

sidOff: .byte 0, 7, 14
bit3:   .byte 1, 2, 4
arpTab: .byte 0, 0, 0,  0, 3, 7,  0, 4, 7
ordL:   .byte <order0, <order1, <order2
ordH:   .byte >order0, >order1, >order2

// the voices
vPos:   .fill 3, 0
vPL:    .fill 3, 0
vPH:    .fill 3, 0
vCnt:   .fill 3, 0
vLenF:  .fill 3, 0
vIns:   .fill 3, 0
vNote:  .fill 3, 0
vChord: .fill 3, 0
vArp:   .fill 3, 0
vFree:  .fill 3, 0
vGateT: .fill 3, 0
vWave:  .fill 3, 0
vFreqL: .fill 3, 0
vFreqH: .fill 3, 0
vPwL:   .fill 3, 0
vPwH:   .fill 3, 0
fcut:   .byte 0
rowF:   .byte 0
rowN:   .byte 0
sbar:   .byte 0
mSect:  .byte 0
ntSkip: .byte 0
sfxN:   .byte 0
sfxI:   .byte 0
sfxG:   .byte 0
