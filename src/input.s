; GEOS Plus/4 input ABI. SID cartridge at $FD40 with joystick at $FD80.
; Relative and absolute axes follow the GEOS 1351 and KoalaPad drivers
; disassembled by Maciej Witkowiak and Michael Steil.
.segment "INPUT"
.scope Pointer
potX = $fd59
potY = $fd5a
buttons = $fd80
    jmp init
    jmp slow
    jmp sample
mode: .byte 0
lastX: .byte 0
lastY: .byte 0
dx: .byte 0
dy: .byte 0
init:
    LoadW mouseXPos, 8
    LoadB mouseYPos, 8
    LoadB mouseData, $80
    LoadB inputData, $ff
    MoveB potX, lastX
    MoveB potY, lastY
slow:
    rts
sample:
    lda buttons
    ldx mode
    cpx #2
    beq padButton
    and #$10
    asl
    asl
    bpl button
padButton:
    and #4
    asl
    asl
    asl
    asl
button:
    asl
    cmp mouseData
    beq axes
    sta mouseData
    smbf MOUSE_BIT, pressFlag
axes:
    lda mode
    cmp #2
    beq tablet
    ldx #1
:   lda potX,x
    and #$7e
    tay
    sec
    sbc lastX,x
    pha
    tya
    sta lastX,x
    pla
    and #$7e
    ; Sign-extend a seven-bit difference and discard the low noise bit.
    cmp #$40
    bcc positive
    ora #$80
positive:
    ror
    sta dx,x
    dex
    bpl :-
    bit mouseOn
    bpl slow
    lda #0
    bit dx
    bpl :+
    lda #$ff
:   tax
    clc
    lda dx
    adc mouseXPos
    sta mouseXPos
    txa
    adc mouseXPos+1
    bmi left
    beq saveHigh
    cmp #2
    bcs right
    ldx mouseXPos
    cpx #64
    bcc saveHigh
right:
    LoadB mouseXPos, 63
    lda #1
    bne saveHigh
left:
    lda #0
    sta mouseXPos
saveHigh:
    sta mouseXPos+1
    lda mouseYPos
    sec
    sbc dy
    bit dy
    bmi downward
    bcs saveY
    lda #0
    beq saveY
downward:
    bcs bottom
    cmp #200
    bcc saveY
bottom:
    lda #199
saveY:
    sta mouseYPos
    rts

; Map the reference active area to 320 by 200. Ignore pen lift.
tablet:
    bit mouseOn
    bpl lifted
    lda potY
    sec
    sbc #50
    bcc lifted
    cmp #200
    bcs lifted
    tay
    lda potX
    sec
    sbc #45
    bcc lifted
    cmp #182
    bcs lifted
    ; x = 2*x - floor(x/4)
    sta dx
    lsr
    lsr
    sta dy
    lda dx
    asl
    rol dx                  ; bit zero holds the high bit of 2*x
    sec
    sbc dy
    sta mouseXPos
    lda dx
    and #1
    sbc #0
    sta mouseXPos+1
    tya
    eor #$ff
    clc
    adc #200
    sta mouseYPos
lifted:
    rts
.endscope
