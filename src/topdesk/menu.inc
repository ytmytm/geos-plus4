; A menu cannot run an overlay until it closes. Use the overlay window
; for packed rows of bitmap cells. The two submenus share the second area.
Z21B5:
    lda #0
    sta V0422
    beq p4Menu
Z21C6:
    lda #1
p4Menu:
    sta restoring
    ldx #3
:   lda r0,x
    pha
    dex
    bpl :-
    lda #0
    sta r1L
    lda #$70
    ldx V046C
    bmi doneMenu
    bne :+
    lda #$7c
:   sta r1H
    lda r2L
    lsr
    lsr
    lsr
    tax
    lda r2H
    lsr
    lsr
    lsr
    sta lastRow
    lda r4L
    sec
    sbc r3L
    sta lastByte
nextRow:
    lda rowsLo,x
    clc
    adc r3L
    sta r0L
    lda rowsHi,x
    adc r3H
    sta r0H
    ldy lastByte
    lda restoring
    bne restoreRow
:   lda (r0),y
    sta (r1),y
    dey
    cpy #$ff
    bne :-
    beq advance
restoreRow:
:   lda (r1),y
    sta (r0),y
    dey
    cpy #$ff
    bne :-
advance:
    sec
    lda r1L
    adc lastByte
    sta r1L
    bcc :+
    inc r1H
:   inx
    cpx lastRow
    bcc nextRow
    beq nextRow
doneMenu:
    ldx #0
:   pla
    sta r0,x
    inx
    cpx #4
    bne :-
    rts
restoring: .byte 0
lastByte: .byte 0
lastRow: .byte 0
rowsLo:
.repeat 25, row
    .byte <(SCREEN_BASE+320*row)
.endrepeat
rowsHi:
.repeat 25, row
    .byte >(SCREEN_BASE+320*row)
.endrepeat

; The normal GEOS back buffer holds live directory data. Restore a modal
; dialog from the two window models and the panel instead.
p4Dialog:
    jsr DoDlgBox
    ldx #$37
:   lda $02,x
    sta savedZp,x
    dex
    bpl :-
    ldx #15
:   lda a2,x
    pha
    dex
    bpl :-
    ldx #3
:   lda a0,x
    pha
    dex
    bpl :-
    jsr S157E
    jsr Z1514
    jsr S4840
    ldx #0
:   pla
    sta a0,x
    inx
    cpx #4
    bne :-
    ldx #0
:   pla
    sta a2,x
    inx
    cpx #16
    bne :-
    ldx #$37
:   lda savedZp,x
    sta $02,x
    dex
    bpl :-
    rts
savedZp: .res $38
