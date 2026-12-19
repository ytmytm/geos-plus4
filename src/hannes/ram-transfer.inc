transfer:
    php
    sei
    cld
    stx operation
    tsx
    cpx #gateSize+4
    bcc bad
    ldy r1L
    beq bad
.ifdef NATIVE_RAM
    ldx BANK_SAVE+5
    cpx #PROFILE_RAM81
    bne sidePair
    cpy #81
    bcs bad
    lda r1H
    cmp #40
    bcs bad
    ldx #$30
flatTrack:
    dey
    beq mapped
    clc
    adc #40
    bcs wrapped
    cmp #PAGES_PER_BANK
    bcc flatTrack
wrapped:
    ; With carry set SBC wraps correctly on both $E4 and $100.
    sbc #PAGES_PER_BANK
    inx
    bne flatTrack
sidePair:
    cpy #71
.else
    cpy #N_TRACKS+1
.endif
    bcs bad
    lda r1H
    cmp sectors-1,y
    bcs bad
.ifdef NATIVE_RAM
.ifdef HANNES_70
    ldx #HANNES_512_BASE
.else
    ; RAM1571 starts at $38 on Hannes512 and $30 on 1 MiB.
    pha
    lda BOOT_PREFS+6
    and #8
    eor #$38
    tax
    pla
.endif
.else
    ldx #ramFirst
.endif
    ; Accumulate preceding tracks, keeping the offset below 228.
track:
    dey
    beq mapped
    clc
    adc sectors-1,y
    cmp #PAGES_PER_BANK
    bcc track
    sbc #PAGES_PER_BANK
    inx
    bne track
bad:
    ldx #INV_TRACK
    plp
    rts
mapped:
    clc
    adc #$10
    pha
    txa
    pha
    ldx operation
:   lda $0100,y
    sta saved,y
    lda readGate,x
    sta $0100,y
    inx
    iny
    cpy #gateSize
    bne :-
    ldy #0
    lda operation
    cmp #writeGate-readGate
    bne :+
    ldy #2                  ; skip the source load in writeGate
:   pla
    sta $0101,y
    pla
    sta $0107,y
    ldy #0
    jsr $0100
    ldy #gateSize-1
:   lda saved,y
    sta $0100,y
    dey
    bpl :-
    plp
    txa
    rts
operation: .byte 0
