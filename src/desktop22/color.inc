; Translate the VIC foreground/background pair once per rectangle.
; Convert the card coordinates back to inclusive pixel coordinates.
.scope TED
.include "../topdesk/color.inc"
.endscope
cardUsrColRec:
    lda #0
    sta r3H
    sta r4H
    ldx #3
:   asl r2L
    asl r2H
    asl r3L
    rol r3H
    asl r4L
    rol r4H
    dex
    bne :-
    lda r6L
    jmp TED::p4Color
