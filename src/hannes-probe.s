; Run below $1000 with system ROM selected, before the SFX uses high RAM.
; Test all four banks together. A mirrored byte must fail even when its
; original value happens to be one of the markers.
.include "hannes.inc"
.export detectHannes, hannesBanks
hannesBanks: .byte 0
detectHannes:
    php
    sei
    lda #0
    sta hannesBanks
    lda HANNES_REG
    cmp #HANNES_HOME
    bne unavailable
    sta $ff3f
    ldy #3
:   jsr bank
    lda $1000
    pha
    lda $4000
    pha
    lda $f3ff
    pha
    lda $fbff
    pha
    dey
    bpl :-
    lda #3
    sta hannesBanks
    ldx #$55
    jsr testBanks
    ldx #$aa
    jsr testBanks
    ldy #0
:   jsr bank
    pla
    sta $fbff
    pla
    sta $f3ff
    pla
    sta $4000
    pla
    sta $1000
    iny
    cpy #4
    bne :-
    lda #HANNES_HOME
    sta HANNES_REG
    sta $ff3e
unavailable:
    plp
    rts
bank:
    tya
    ora #HANNES_FIRST
    sta HANNES_REG
    rts
testBanks:
    stx mask+1
    ldy #0
:   jsr marker
    sta $1000
    sta $4000
    sta $f3ff
    sta $fbff
    iny
    cpy #4
    bne :-
    dey
:   jsr marker
    cmp $1000
    bne alias
    cmp $4000
    bne alias
    cmp $f3ff
    bne alias
    cmp $fbff
    bne alias
    dey
    bpl :-
    rts
alias:
    lda #0
    sta hannesBanks
    rts
marker:
    jsr bank
mask:
    eor #0
    rts
