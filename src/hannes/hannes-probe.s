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
    sta $06                 ; transfer scratch, 256 DEC iterations
    sta $ff3f
.ifdef HANNES_70
    ldy #7
    jsr verifyPool
.elseif .defined(HANNES_DIAGNOSTIC) .or .defined(HANNES_P6)
    ldy #3                  ; avoid the 3/7 alias on 6502plus4
    jsr verifyPool
.else
    ldy #15
retryPool:
    jsr verifyPool
    lda hannesBanks
    bne restore
    ; Restoration leaves Y equal to the candidate size.
    tya
    lsr
    tay
    dey
    cpy #3
    bcs retryPool
.endif
restore:
.ifdef HANNES_70
    lda #HANNES_RESET       ; $77 may be distinct if bit 3 is decoded
.else
    lda #HANNES_HOME
.endif
    sta HANNES_REG
    sta $ff3e
    plp
    rts
verifyPool:
    sty hannesBanks
    iny
    sty restoreCount+1
    dey
    ldx #$55
:   jsr bank
    lda $1000
    pha
    lda $4000
    pha
    lda $9100
    pha
    lda $f3ff
    pha
    lda $fbff
    pha
    dey
    bpl :-
    jsr testBanks
    lda hannesBanks
    beq restorePool
    ldx #$aa
    jsr testBanks
restorePool:
    ldx #0
    ldy #0
:   jsr bank
    pla
    sta $fbff
    pla
    sta $f3ff
    pla
    sta $9100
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
    eor #(HANNES_FIRST+3)   ; descending Y selects banks in ascending order
    sta HANNES_REG
    ; Match the standalone probe on save, the first pass and restore.
    ; The complementary pass also requires fast switching.
    cpx #$aa
    beq :+
waitBank:
    dec $06
    bne waitBank
:   rts
testBanks:
    stx mask+1
    ldy hannesBanks
:   jsr marker
    sta $1000
    sta $4000
    sta $9100
    sta $f3ff
    sta $fbff
    dey
    bpl :-
    iny
:   jsr marker
    cmp $1000
    bne alias
    cmp $4000
    bne alias
    cmp $9100
    bne alias
    cmp $f3ff
    bne alias
    cmp $fbff
    bne alias
    iny
    cpy restoreCount+1
    bne :-
.ifdef HANNES_70
    ; Check the home marker through the reset mapping in both passes.
    ; $FF fixes the bottom 16 KiB, so use an address above the cutoff.
    ldx #HANNES_RESET
    stx HANNES_REG
    lda mask+1
    eor #HANNES_HOME
    cmp $9100
    bne alias
.endif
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
