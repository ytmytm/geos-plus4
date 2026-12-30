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
    bpl :+
    jmp doneMenu
:   cpx #0
    bne :+
    lda #$7b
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
    jsr copyRow
    lda r3L
    lsr
    lsr
    lsr
    clc
    adc attrLo,x
    sta r0L
    lda attrHi,x
    adc #0
    sta r0H
    jsr copyAttr
    clc
    lda r0H
    adc #4
    sta r0H
    jsr copyAttr
    inx
    cpx lastRow
    bcc nextRow
    beq nextRow
    bne doneMenu
copyAttr:
    lda lastByte
    lsr
    lsr
    lsr
    tay
copyRow:
    sty span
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
    adc span
    sta r1L
    bcc :+
    inc r1H
:   rts
span: .byte 0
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
    ; Match the kernel's default dialog and inline coordinate formats.
    ldx #5
    ldy #0
    lda (r0),y
    bpl customBox
:   lda $d401,x
    sta r2,x
    dex
    bpl :-
    bmi paintBox
customBox:
    ldy #6
:   lda (r0),y
    sta r2-1,y
    dey
    bne :-
paintBox:
    lda COL043C
    jsr S1561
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
