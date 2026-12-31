; ROM_DESKTOP loads record zero. Commands +1..+12 load one overlay.
.include "../../build/vlir/magic.inc"
embeddedDesktop:
    tay
    ldx #4
:   lda $02,x
    pha
    dex
    bpl :-
    tya
    sec
    sbc #ROM_DESKTOP
    bne overlayRecord
    copy $8500, residentStart, $3b00, fromBank4
    copy $8500, (residentStart+$3b00), lastSize, fromBank5
    copy deskHeader, fileHeader, 256, fromBank5
    lda #$80
    sta embeddedFlag
    jmp restoreRegs
overlayRecord:
    ; Seven bytes per entry, indexed from record one.
    sec
    sbc #1
    sta $02
    asl
    asl
    asl
    sec
    sbc $02
    tax
    ldy #0
:   lda overlayTable,x
    sta $02,y
    inx
    iny
    cpy #4
    bne :-
    ldy overlayTable+2,x
    lda overlayTable,x
    pha
    lda overlayTable+1,x
    tax
    pla
    jsr bankTransfer
restoreRegs:
    ldx #0
:   pla
    sta $02,x
    inx
    cpx #5
    bne :-
    ldx #0
    rts
