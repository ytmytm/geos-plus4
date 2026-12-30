; DirectColor takes a VIC-II ink/paper pair and an inclusive rectangle.
; TED stores the two luminances in the opposite order to the hues.
p4Color:
    pha
    txa
    pha
    tya
    pha
    lda r0L
    pha
    lda r0H
    pha
    tsx
    lda $0105,x
    and #15
    tay
    lda $0105,x
    lsr
    lsr
    lsr
    lsr
    tax
    ; Pad Color Pref often requests white icons on light grey.
    ; Lower the ink luminance when both shades map to bright TED colors.
    lda luma,y
    cmp #5
    bcc :+
    lda luma,x
    cmp #5
    bcc :+
    ldx #11
:   lda hues,x
    asl
    asl
    asl
    asl
    ora hues,y
    sta huePair
    lda luma,y
    asl
    asl
    asl
    asl
    ora luma,x
    sta lumPair
    lda r4H
    lsr
    lda r4L
    ror
    lsr
    lsr
    sta colEnd
    lda r3H
    lsr
    lda r3L
    ror
    lsr
    lsr
    sta colStart
    cmp colEnd
    bcc :+
    bne colorDone
:   lda r2H
    lsr
    lsr
    lsr
    sta rowEnd
    lda r2L
    lsr
    lsr
    lsr
    tax
colorRow:
    cpx #25
    bcs colorDone
    cpx rowEnd
    bcc :+
    bne colorDone
:   lda attrLo,x
    sta r0L
    lda attrHi,x
    sta r0H
    ldy colEnd
    cpy #40
    bcs colorDone
    lda lumPair
    jsr paint
    lda r0H
    clc
    adc #4
    sta r0H
    ldy colEnd
    lda huePair
    jsr paint
    inx
    bne colorRow
paint:
    sta (r0),y
    cpy colStart
    beq :+
    dey
    bpl paint
:
    rts
colorDone:
    pla
    sta r0H
    pla
    sta r0L
    pla
    tay
    pla
    tax
    pla
    rts
hues: .byte 0,1,2,3,4,5,6,7,8,9,2,1,1,5,6,1
luma: .byte 0,7,2,6,3,4,2,6,4,2,6,1,5,6,6,6
lumPair: .byte 0
huePair: .byte 0
colStart: .byte 0
colEnd: .byte 0
rowEnd: .byte 0
attrLo:
.repeat 25, row
    .byte <($9800+40*row)
.endrepeat
attrHi:
.repeat 25, row
    .byte >($9800+40*row)
.endrepeat
