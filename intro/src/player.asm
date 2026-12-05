// =====================================================================
//  player.asm - the music player of the Bytewerk intro (data: gen/music.asm)
//
//  Three voices, each with an order list of patterns. A pattern is a byte
//  stream (see tools/music.py): instrument, length, chord, free, glide,
//  note/rest. Per frame and voice:
//    - the gate timer (with a hard restart: AD/SR to 0 before the next note)
//    - the first frame of a drum: its own waveform (a burst of noise)
//    - a glide to the new note in 8 frames
//    - a pitch drop (drums)
//    - a delayed vibrato (a semitone >> n, up and down)
//    - an arpeggio (a chord on one voice, a new note every frame)
//    - a pulse sweep that goes up and down
//  Voice 1 runs through the low pass filter; its cutoff opens on every note
//  and closes again (a pluck).
//  The player counts rows, bars and sections; the intro follows mSect.
//  NTSC: every 6th frame is skipped, so the tempo is the same.
//  hits: bit v is set when voice v starts a note (the intro clears it).
//  sfxNote plays a note on voice 3, sfxRun a sound effect (a table of
//  frames); both while voice 3's pattern is "free".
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
        sta sfxN
        sta sfxOn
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
        ldx #vEnd-vPL-1         // all the voice variables after vPos
        lda #0
!:      sta vPL,x
        dex
        bpl !-
        ldx #2
!:      lda #1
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
!:      lda sfxOn
        beq !+
        jsr sfxTick
!:      ldx #2
vl:     cpx #2                  // voice 3 belongs to a sound effect while it runs
        bne !+
        lda sfxOn
        beq !+
        jsr nextOnly
        jmp nx
!:
    .if (cmdLineVars.containsKey("SOLO3")) {
        cpx #2                  // a test build (:SOLO3=1): only voice 3 plays
        bne nx
    }
        lda sidOff,x
        sta mso
        jsr voice
nx:     dex
        bpl vl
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

// voice 3 during a sound effect: only keep its place in the pattern
nextOnly: {
        dec vCnt,x
        bne !+
        lda #14
        sta mso
        lda #1
        sta mute
        jsr nextEv
        lda #0
        sta mute
!:      rts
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
        ldy vIns,x
        lda insFlags,y
        and #8
        beq !+
        lda #0                  // hard restart: the envelope runs down to 0
        ldy mso
        sta $d405,y
        sta $d406,y
!:      lda vNote,x
        bne !+
        rts
!:      lda vFirst,x            // a drum's second frame: its real waveform
        beq !+
        lda #0
        sta vFirst,x
        lda vWave,x
        ldy mso
        sta $d404,y
!:      lda vGlN,x              // the glide
        beq noGl
        dec vGlN,x
        bne step
        lda vTgL,x
        sta vFreqL,x
        lda vTgH,x
        sta vFreqH,x
        jmp noGl
step:   clc
        lda vFreqL,x
        adc vGlL,x
        sta vFreqL,x
        lda vFreqH,x
        adc vGlH,x
        sta vFreqH,x
noGl:   ldy vIns,x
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
noDrop: lda insVib,y            // vibrato
        beq noVib
        lda vVibT,x
        beq vib
        dec vVibT,x
        jmp noVib
vib:    lda vVibDir,x
        bne down
        clc
        lda vFreqL,x
        adc vVibL,x
        sta vFreqL,x
        lda vFreqH,x
        adc vVibH,x
        sta vFreqH,x
        jmp vcnt
down:   sec
        lda vFreqL,x
        sbc vVibL,x
        sta vFreqL,x
        lda vFreqH,x
        sbc vVibH,x
        sta vFreqH,x
vcnt:   dec vVibC,x
        bne noVib
        lda insVibS,y
        sta vVibC,x
        lda vVibDir,x
        eor #1
        sta vVibDir,x
noVib:  lda insFlags,y
        and #1
        beq plain
        lda vChord,x            // arpeggio: note + the chord's 3 steps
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
        beq done
        lda vPwDir,x            // the pulse sweep, up and down
        bne pdn
        clc
        lda vPwL,x
        adc insPwS,y
        sta vPwL,x
        lda vPwH,x
        adc #0
        sta vPwH,x
        cmp #$0e
        bcc wr
        lda #1
        sta vPwDir,x
        bne wr
pdn:    sec
        lda vPwL,x
        sbc insPwS,y
        sta vPwL,x
        lda vPwH,x
        sbc #0
        sta vPwH,x
        cmp #$02
        bcs wr
        lda #0
        sta vPwDir,x
wr:     ldy mso
        lda vPwH,x
        sta $d403,y
        lda vPwL,x
        sta $d402,y
done:   rts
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
!:      cmp #$99
        bne !+
        lda #1
        sta vGlide,x
        bne rd
!:      cmp #$98
        bne !+
        lda #1
        sta vFree,x
        bne rd
!:      cmp #$90
        bcc !+
        and #$07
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
        ldy mute                // voice 3 during a sound effect: silent
        bne quiet
        tay
        beq rest
        jmp noteOn
rest:   lda vFree,x             // free: the intro's own note goes on
        bne quiet
        sta vNote,x
        sta vGateT,x
        lda vWave,x
        and #$fe
        ldy mso
        sta $d404,y
quiet:  rts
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
        sta vGlide,x
        rts
}

// a note: A = note, X = voice, mso = its SID offset, vIns = the instrument
noteOn: {
        sta vNote,x
        stx mv
        ldy vIns,x
        sty mi
        lda vLenF,x             // the gate goes off insGate frames before the end
        sec
        sbc insGate,y
        beq !+
        bcs !++
!:      lda #1
!:      sta vGateT,x
        lda #0
        sta vArp,x
        lda vGlide,x
        beq new
        lda #0                  // a glide: no new attack, 8 frames to the note
        sta vGlide,x
        ldy vNote,x
        lda (mfl),y
        sta vTgL,x
        lda (mfh),y
        sta vTgH,x
        sec
        lda vTgL,x
        sbc vFreqL,x
        sta mt
        lda vTgH,x
        sbc vFreqH,x
        ldy #3                  // / 8, with the sign
!:      cmp #$80
        ror
        ror mt
        dey
        bne !-
        sta vGlH,x
        lda mt
        sta vGlL,x
        lda #8
        sta vGlN,x
        ldy mso                 // the gate on again (legato)
        lda vWave,x
        sta $d404,y
        jsr vibSet
        jmp hit
new:    sta vGlN,x
        ldy vNote,x
        lda (mfl),y
        sta vFreqL,x
        lda (mfh),y
        sta vFreqH,x
        ldy mi
        lda insPWLo,y
        sta vPwL,x
        lda insPWHi,y
        sta vPwH,x
        lda #0
        sta vPwDir,x
        lda insWave,y
        sta vWave,x
        jsr vibSet
        ldy mi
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
        lda insW1,x             // a drum: the first frame has its own waveform
        sta mt
        ldx mv
        lda vPwL,x
        sta $d402,y
        lda vPwH,x
        sta $d403,y
        lda mt
        beq plainOn
        lda #1
        sta vFirst,x
        lda #0
        sta $d400,y
        ldx mi
        lda insF1,x
        sta $d401,y
        lda mt
        ora #1
        sta $d404,y
        ldx mv
        jmp hit
plainOn:
        sta vFirst,x
        lda vFreqL,x
        sta $d400,y
        lda vFreqH,x
        sta $d401,y
        lda vWave,x
        sta $d404,y
hit:    ldx mv
        lda bit3,x
        ora hits
        sta hits
        rts
}

// the vibrato of the new note of voice X: delay, half a swing, depth = a semitone >> insVib
vibSet: {
        ldy vIns,x
        lda insVib,y
        beq done
        sta vsh
        lda insVibD,y
        sta vVibT,x
        lda insVibS,y
        lsr
        bne !+
        lda #1
!:      sta vVibC,x
        lda #0
        sta vVibDir,x
        ldy vNote,x
        iny
        lda (mfl),y
        sta mt
        lda (mfh),y
        sta vtmp
        dey
        sec
        lda mt
        sbc (mfl),y
        sta mt
        lda vtmp
        sbc (mfh),y
        ldy vsh
!:      lsr
        ror mt
        dey
        bne !-
        sta vVibH,x
        lda mt
        sta vVibL,x
done:   rts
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
        lda #0
        sta sfxOn
        ldx #2
        lda sfxI
        sta vIns+2
        lda #14
        sta mso
        lda #0
        sta vGlide+2
        lda sfxN
        jsr noteOn
        lda sfxG
        sta vGateT+2
        lda #0
        sta sfxN
        rts
}

// a sound effect on voice 3: A = its number (SFX_...). Starts at the player's next frame.
sfxRun: {
        tax
        lda #0
        sta sfxOn
        lda sfxLo,x
        sta sfxP
        lda sfxHi,x
        sta sfxP+1
        lda #2                  // 2: the envelope first
        sta sfxOn
        rts
}
sfxTick: {
        lda sfxP
        sta mpp
        lda sfxP+1
        sta mpp+1
        ldy #0
        lda sfxOn
        cmp #2
        bne fr
        lda #0                  // the start: AD, SR
        sta $d412
        lda (mpp),y
        sta $d413
        iny
        lda (mpp),y
        sta $d414
        iny
        lda #1
        sta sfxOn
fr:     lda (mpp),y             // one frame: the control register, the frequency
        beq end
        sta sfxC
        iny
        lda #0
        sta $d40e
        lda (mpp),y
        sta $d40f
        lda #$00
        sta $d410
        lda #$08
        sta $d411
        lda sfxC
        sta $d412
        iny
        tya
        clc
        adc mpp
        sta sfxP
        lda mpp+1
        adc #0
        sta sfxP+1
        rts
end:    lda sfxC
        and #$fe
        sta $d412
        lda #0
        sta sfxOn
        sta vNote+2
        sta vGateT+2
        rts
}

sidOff: .byte 0, 7, 14
bit3:   .byte 1, 2, 4
ordL:   .byte <order0, <order1, <order2
ordH:   .byte >order0, >order1, >order2

// the voices (3 bytes each; mInit clears everything from vPL on)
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
vPwDir: .fill 3, 0
vFirst: .fill 3, 0
vGlide: .fill 3, 0
vGlN:   .fill 3, 0
vGlL:   .fill 3, 0
vGlH:   .fill 3, 0
vTgL:   .fill 3, 0
vTgH:   .fill 3, 0
vVibT:  .fill 3, 0
vVibC:  .fill 3, 0
vVibDir: .fill 3, 0
vVibL:  .fill 3, 0
vVibH:  .fill 3, 0
vEnd:
fcut:   .byte 0
rowF:   .byte 0
rowN:   .byte 0
sbar:   .byte 0
mSect:  .byte 0
ntSkip: .byte 0
sfxN:   .byte 0
sfxI:   .byte 0
sfxG:   .byte 0
sfxOn:  .byte 0
sfxP:   .word 0
sfxC:   .byte 0
mute:   .byte 0
vsh:    .byte 0
vtmp:   .byte 0
