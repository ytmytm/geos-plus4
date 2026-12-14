; Run from the temporary keyboard menu. Keep the eight measured bytes
; below the SFX workspace until the GEOS boot volume is open.
.export calKey, calPrompt, calSample, calConfirm, calibration
calibrate:
    ldx #0
    jsr askSample
    bcc :+
    jmp cancel
:
    ldx #1
:   lda #255
    sta calibration,x
    lda #0
    sta calibration+2,x
    dex
    bpl :-
    ldy #0
sampleIdle:
    ldx #1
:   lda Pointer::potX,x
    cmp calibration,x
    bcs :+
    sta calibration,x
:   cmp calibration+2,x
    bcc :+
    sta calibration+2,x
:   dex
    bpl :---
    ; Wait longer than one SID conversion.
    ldx #0
:   dex
    bne :-
    dey
    bne sampleIdle
    ldx #1
:   lda calibration,x
    sec
    sbc #2
    bcc invalidStick
    sta calibration,x
    lda calibration+2,x
    adc #1                  ; carry set, two counts of margin
    bcs invalidStick
    sta calibration+2,x
    dex
    bpl :-
    ldx #0
direction:
    stx directionIndex
    inx
    jsr askSample
    bcs cancel
    ldx directionIndex
    txa
    and #1
    tay
calSample:
    lda Pointer::potX,y
    cpx #2
    bcs higher
    eor #$ff
    sec
    adc calibration,x
    bcc invalidStick
    bcs span
higher:
    sbc calibration,x
    bcc invalidStick
span:
    cmp #8
    bcc invalidStick
    ; One speed step per eighth of this direction's measured travel.
    lsr
    lsr
    lsr
    sta calibration+4,x
    inx
    cpx #4
    bne direction
    ldx #5
calConfirm:
    jsr askSample
    bcs cancel
    LoadB saveCalibration, 1
    rts
invalidStick:
    ldx #6
    jsr askSample
cancel:
    ldx #31
    lda #$20
:   sta screen+40*20,x
    dex
    bpl :-
    LoadB inputChoice, 3
    jmp show
directionIndex: .byte 0

askSample:
    lda #$fe
    jsr contacts
    and #2
    beq askSample
    lda offsets,x
    tax
    ldy #0
:   lda messages,x
    sta screen+40*20,y
    inx
    iny
    cpy #32
    bne :-
calPrompt:
    lda #$7f
    jsr contacts
    and #$10
    beq escape
    lda #$fe
    jsr contacts
    and #2
calKey:
    bne calPrompt
    clc
    rts
escape:
    sec
    rts
offsets:
    .repeat 7,i
        .byte i*32
    .endrepeat
.repeat 26,i
    .charmap $41+i,1+i
.endrepeat
messages:
    .byte " CENTER STICK   RETURN TO SAMPLE"
    .byte " HOLD LEFT      RETURN OR SPACE "
    .byte " HOLD UP        RETURN OR SPACE "
    .byte " HOLD RIGHT     RETURN OR SPACE "
    .byte " HOLD DOWN      RETURN OR SPACE "
    .byte " RETURN TO SAVE ON BOOT DISK    "
    .byte " INVALID RANGE  RETURN TO MENU  "
.assert *-messages = 7*32, error, "calibration rows"
.repeat 26,i
    .charmap $41+i,$41+i
.endrepeat
