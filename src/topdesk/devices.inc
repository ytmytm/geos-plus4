.include "../desktop/board.inc"

; Use the same physical move, TPI pinning, and cache ownership as DeskTop.
z7561:
    lda V3A1A
    sta v6F2E
    ldy V3A1B
    sty v6F2F
    cpy V3A1A
    beq rejected
    ; DeskTop always parks A or B first. TopDesk can start the exchange
    ; on either side, so pin the other operand to its TPI as well.
    ldx Board::profiles-8,y
    cpx #Board::PROFILE_1551
    beq pinTarget
    cpx #Board::PROFILE_SD
    bne parked
    iny
    iny
pinTarget:
    ldx Board::portProfile-8,y
    ldy V3A1B
    txa
    sta Board::profiles-8,y
    lda V3A1A
parked:
    ldy #16
    jsr Board::move
    cpx #0
    bne rejected
    lda v6F2F
    ldy v6F2E
    jsr Board::move
    cpx #0
    bne undoFirst
    lda v6F2F
    tay
    jsr Board::move
    cpx #0
    bne undoSecond
    clc
    rts
undoSecond:
    lda v6F2E
    ldy v6F2F
    jsr Board::move
    cpx #0
    bne rejected
undoFirst:
    lda v6F2E
    tay
    jsr Board::move
rejected:
    sec
    rts
