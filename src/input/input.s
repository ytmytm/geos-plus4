; GEOS Plus/4 input ABI. SID cartridge at $FD40 with joystick at $FD80.
; Relative and absolute axes follow the GEOS 1351 and KoalaPad drivers
; disassembled by Maciej Witkowiak and Michael Steil.
.include "../include/geos.inc"
.include "layout.inc"
.segment "INPUT"
    jmp init
    jmp slow
    jmp sample
    .assert * = inputId, lderror, "input device ID"
mode: .byte DEVICE
lastX: .byte 0
lastY: .byte 0
dx: .byte 0
dy: .byte 0
    .assert * = limits, lderror, "PC calibration address"
    .byte 122,122,134,134
divisors: .byte 16,16,16,16
    .res 2,0
    .assert * = inputCode, lderror, "input code offset"
init:
    LoadW mouseXPos, 8
    LoadB mouseYPos, 8
    LoadB mouseData, $80
    LoadB inputData, $ff
.if DEVICE = serialMode
    jmp serialInit
.elseif DEVICE = 4
    ; Native NST counters work in the default analog Amiga mode.
    MoveB $fd82, lastX
    MoveB $fd83, lastY
.else
    MoveB Pointer::potX, lastX
    MoveB Pointer::potY, lastY
.endif
slow:
    rts
sample:
.if DEVICE = serialMode
    jmp serialSample
.else
.if DEVICE = 4
    lda $fd81
.else
    lda Pointer::buttons
.if DEVICE = 1
    ; Before capture YAPE can assert all five lines, including both
    ; opposing directions. A 1351 cannot produce that button state.
    and #$1f
    bne :+
    lda #$10
:
.endif
.endif
.if DEVICE = 2 .or DEVICE = 3
    and #4
    asl
    asl
.else
    and #$10
.endif
    asl
    asl
.endif
button:
    asl
    cmp mouseData
    beq axes
    sta mouseData
    smbf MOUSE_BIT, pressFlag
axes:
.if DEVICE = 4
    lda $fd82
    tax
    sec
    sbc lastX
    stx lastX
    sta dx
    lda $fd83
    tax
    sec
    sbc lastY
    stx lastY
    eor #$ff
    clc
    adc #1
    sta dy
.elseif DEVICE = 1
relative:
    ldx #1
:   lda Pointer::potX,x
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
.elseif DEVICE = 3
    jmp analog
.elseif DEVICE = 2
    jmp tablet
.endif
.if DEVICE <> 2
move:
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

.else
; Map the reference active area to 320 by 200. Ignore pen lift.
tablet:
    bit mouseOn
    bpl lifted
    lda Pointer::potY
    sec
    sbc #50
    bcc lifted
    cmp #200
    bcs lifted
    tay
    lda Pointer::potX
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

.endif
.if DEVICE = 3
; For each axis subtract its own idle boundary and round the speed up.
; On a PC stick higher Y means down. GEOS relative Y is positive up.
analog:
    ldx #1
axis:
    lda Pointer::potX,x
    cmp limits,x
    bcc lower
    sbc limits+2,x
    bcc neutral
    beq neutral
    inx
    inx
    bne scale
lower:
    eor #$ff
    sec
    adc limits,x
scale:
    ldy #0
:   iny
    sec
    sbc divisors,x
    bcc velocity
    beq velocity
    cpy #8
    bne :-
velocity:
    txa
    cmp #2
    bcc negative
    dex
    dex
    tya
    bne store
negative:
    tya
    eor #$ff
    clc
    adc #1
    bne store
neutral:
    lda #0
store:
    sta dx,x
    dex
    bpl axis
    lda #0
    sec
    sbc dy
    sta dy
    jmp move
.elseif DEVICE = serialMode
    .include "serial.inc"
.endif
