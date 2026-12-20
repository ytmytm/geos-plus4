; Shared ROM and disk keyboard pointer. GEOS samples the matrix at $F859 before
; calling the input vector. Keep pointer chords out of its debounce rows.
.export keyboardImage, keyboardEnd
keyboardImage:
    .org ::inputBase
    jmp keyInit
    jmp slow
    jmp keySample
    .byte keyboardMode
ticks: .byte 0
readRow = $f8ad
previous = $87eb
keyInit:
    LoadW mouseXPos, 8
    LoadB mouseYPos, 8
    LoadB mouseData, $80
    LoadB inputData, $ff
slow:
    LoadB ticks, 0
    rts
released:
    jsr slow
    lda #$80
fire:
    cmp mouseData
    beq doneKey
    sta mouseData
    smbf MOUSE_BIT, pressFlag
doneKey:
    rts
keySample:
    lda #$7f
    jsr readRow
    tax
    and #4                  ; CTRL
    bne released
    txa
    and #$10                ; Space
    asl
    asl
    asl
    jsr fire
    lda #$ff
    sta previous+5
    sta previous+6
    sta previous+7
    bit mouseOn
    bpl slow
    lda #$bf
    jsr readRow
    and #9
    sta r0L
    lda #$df
    jsr readRow
    and #9
    sta r0H
    and r0L
    cmp #9
    beq slow
    ldx #1
    lda ticks
    cmp #12
    bcs fast
    inc ticks
    bcc step
fast:
    ldx #4
step:
    lda r0L
    cmp #8                  ; left
    bne right
    lda mouseXPos
    ora mouseXPos+1
    beq vertical
    DecW mouseXPos
    jmp vertical
right:
    cmp #1
    bne vertical
    lda mouseXPos+1
    beq advance
    lda mouseXPos
    cmp #63
    bcs vertical
advance:
    IncW mouseXPos
vertical:
    lda r0H
    cmp #1                  ; up
    bne down
    lda mouseYPos
    beq nextStep
    dec mouseYPos
    jmp nextStep
down:
    cmp #8
    bne nextStep
    lda mouseYPos
    cmp #199
    bcs nextStep
    inc mouseYPos
nextStep:
    dex
    bne step
    rts
    .reloc
keyboardEnd:
    .assert keyboardEnd-keyboardImage <= 255, error, "keyboard copy counter"
installKeyboard:
    php
    sei
    ldx #0
:   lda keyboardImage,x
    sta inputBase,x
    inx
    cpx #keyboardEnd-keyboardImage
    bne :-
    jmp init
