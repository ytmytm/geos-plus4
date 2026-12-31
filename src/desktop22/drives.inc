; ROM drivers replace the two RAM driver slots. Keep the DeskTop view
; separate from physical IEC addresses and fixed TCBM ports.
.export p4Embedded, volumeName
p4Embedded: .byte 0
target: .byte 0
rotateView: .byte 0

volumeName:
    lda curType
    and #ST_DTYPES
    cmp #Drv1581
    ldx #>curDirHead
    lda #$90
    bcc :+
    lda #4
:   rts

prepareView:
    lda #0
    sta rotateView
    ldx #2
:   lda driveType,x
    beq @done
    dex
    bpl :-
    stx rotateView
    lda curDrive
    cmp #10
    bcc @done
    lda #8
    jmp SetDevice
@done:
    rts

iconIndex:
    bit rotateView
    bmi :+
    and #1
    rts
:   and #3
    rts

keybSwapDrvAC:
    lda #8
    .byte $2c
keybSwapDrvBC:
    lda #9
    bit rotateView
    bmi swap
    rts
driveKey:
    sec
    sbc #$c1-8
    bit rotateView
    bpl choose
    cmp #10
    bcs ignored
swap:
    sta target
    jsr unselectIcons
    lda target
    ldy #16
    jsr Board::move
    cpx #0
    bne ignored
    lda #10
    ldy target
    jsr Board::move
    cpx #0
    bne undoFirst
    lda driveType+3
    beq finishC
    lda #11
    ldy #10
    jsr Board::move
    cpx #0
    bne undoSecond
    lda #11
    bne finishMove
finishC:
    lda #10
finishMove:
    tay
    jsr Board::move
    cpx #0
    bne undoLast
    lda target
    jmp redraw
undoLast:
    lda driveType+3
    beq undoSecond
    lda #10
    ldy #11
    jsr Board::move
    cpx #0
    bne ignored
undoSecond:
    lda target
    ldy #10
    jsr Board::move
    cpx #0
    bne ignored
undoFirst:
    lda target
    tay
    jmp Board::move
choose:
    tay
    lda driveType-8,y
    beq ignored
    tya
    pha
    jsr unselectIcons
    pla
redraw:
    jsr SetDevice
    cpx #0
    bne ignored
    jmp MainInit
ignored:
    rts

; The boot disk can be on the other pair, including the hidden D slot.
; On failure restore the unit for the original insert-disk prompt.
otherPair:
    lda curDrive
    pha
    eor #2
    and #$fe
    sta target
@try:
    ldy target
    lda driveType-8,y
    beq @next
    tya
    jsr SetDevice
    txa
    bne @next
    jsr r10_classDTop
    lda #SYSTEM
    sta r7L
    jsr findUserFile
    txa
    bne @next
    lda buf_TempName
    beq @next
    pla
    ldx #0
    sec
    rts
@next:
    inc target
    lda target
    lsr
    bcs @try
    pla
    jsr SetDevice
    jsr r10_classDTop
    clc
    rts
