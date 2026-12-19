; Run below $1000 with system ROM selected, before the SFX uses high RAM.
; Test all candidate banks together. A mirrored byte must fail even when its
; original value happens to be one of the markers.
.include "hannes.inc"
.export detectHannes, hannesBanks
hannesBanks: .byte 0
detectHannes:
    php
    sei
    lda #0
    sta hannesBanks
    LoadB HANNES_REG, HANNES_HOME
    lda HANNES_REG
    cmp #HANNES_HOME
    bne unavailable
    sta $ff3f
    ; Check every selector first, then fall back to the original subset.
    ldy #15
    jsr verifyPool
    lda hannesBanks
    bne restore
    ldy #7
    jsr verifyPool
    lda hannesBanks
    bne restore
    ldy #3
    jsr verifyPool
restore:
    lda #HANNES_HOME
    sta HANNES_REG
    sta $ff3e
unavailable:
    plp
    rts
verifyPool:
    sty hannesBanks
    iny
    sty count+1
    sty restoreCount+1
    dey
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
restoreCount:
    cpy #4
    bne :-
    rts
bank:
    tya
    eor #HANNES_FIRST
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
count:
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
