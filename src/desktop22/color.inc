; Like the Plus/4 DeskTop at $268A, use r6L for hues and r6H for
; luminance. Menu coordinates have already been divided by eight.
cardUsrColRec:
    lda $ff15
    sta r6H
paintCards:
    lda r2L
    sta r5L
    lda #0
    sta r5H
    jsr mult_r5_40
    clc
    lda r5L
    adc r3L
    sta r5L
    lda r5H
    adc #>COLOR_MATRIX
    sta r5H
    sec
    lda r4L
    sbc r3L
    sta r4L
@row:
    ldy r4L
:   jsr paintCell
    dey
    bpl :-
    lda r2L
    cmp r2H
    bcs @done
    inc r2L
    clc
    lda r5L
    adc #40
    sta r5L
    bcc @row
    inc r5H
    bne @row
@done:
    rts

; Both planes have the same cell index, $400 bytes apart.
paintCell:
    lda r6L
    jsr @write
    lda r6H
@write:
    sta (r5L),y
    lda r5H
    eor #4
    sta r5H
    rts

; The Plus/4 dialog extends two cards farther left than on the C64.
; Keep both attributes outside the two corners of its shadow.
dialogColors:
    lda $9e86
    pha
    lda $9a86
    pha
    lda $9cc0
    pha
    lda $98c0
    pha
    lda #6
    sta r3L
    lda #32
    sta r4L
    lda #4
    sta r2L
    lda #16
    sta r2H
    lda screencolors
    sta r6L
    jsr cardUsrColRec
    pla
    sta $98c0
    pla
    sta $9cc0
    pla
    sta $9a86
    pla
    sta $9e86
    rts
