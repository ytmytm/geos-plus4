; Run from the temporary menu. Commit only a complete calibration to
; the bridge so cancelling another attempt preserves the pending values.
.export calPrompt, calSample, calAccepted, calibration
calLine = screen+40*19
calHelp = screen+40*21
calibrate:
    ldx #39
:   lda sampleLine,x
    sta calLine,x
    lda instructions,x
    sta calHelp,x
    dex
    bpl :-
    lda #$71                ; replace the RETURN highlight with POT values
    sta colors+40*21+15     ; CONFIRM overlaps the cancelled countdown
    ldx #5
:   sta colors+40*19+13,x
    dex
    bpl :-
    lda #valueColor
    ldx #2
:   sta colors+40*19+18,x
    sta colors+40*19+29,x
    dex
    bpl :-
    lda #keyColor
    ldx #4
:   sta colors+40*21+3,x
    sta colors+40*21+23,x
    dex
    bpl :-
    ldx #0
    jsr askSample
    bcc :+
    jmp finishCalibration
:
    ldx #1
:   lda #255
    sta measured,x
    lda #0
    sta measured+2,x
    dex
    bpl :-
    ; Include the displayed center pair and 255 more SID conversions.
    ldy #0
sampleIdle:
    ldx #1
:   lda readings,x
    cmp measured,x
    bcs :+
    sta measured,x
:   cmp measured+2,x
    bcc :+
    sta measured+2,x
:   dex
    bpl :---
    dey
    beq idleDone
    ldx #0
:   dex
    bne :-
    jsr readPots
    jmp sampleIdle
idleDone:
    ldx #1
:   lda measured,x
    sec
    sbc #2
    bcc invalidStick
    sta measured,x
    lda measured+2,x
    adc #1                  ; carry set, two counts of margin
    bcs invalidStick
    sta measured+2,x
    dex
    bpl :-
    ldx #0
direction:
    stx directionIndex
    inx
    jsr askSample
    bcs finishCalibration
    ldy directionIndex
    ldx axisOrder,y
    txa
    and #1
    tay
    lda readings,y
    cpx #2
    bcs higher
    eor #$ff
    sec
    adc measured,x
    bcc invalidStick
    bcs span
higher:
    sbc measured,x
    bcc invalidStick
span:
    cmp #8
    bcc invalidStick
    lsr
    lsr
    lsr
    sta measured+4,x
    ldx directionIndex
    inx
    cpx #4
    bne direction
    ldx #7
:   lda measured,x
    sta calibration,x
    dex
    bpl :-
    LoadB saveCalibration, 1
    bne finishCalibration
invalidStick:
    ldx #5
    jsr askSample
finishCalibration:
    jsr waitRelease
    ldx #39
    lda #$20
:   sta calLine,x
    sta calHelp,x
    dex
    bpl :-
    jmp show                 ; only Return in setup starts GEOS

directionIndex: .byte 0
axisOrder: .byte 0,2,1,3    ; file order is left, up, right, down
readings: .res 2
measured: .res 8

askSample:
    lda offsets,x
    tax
    ldy #0
:   lda messages,x
    sta calLine+2,y
    inx
    iny
    cpy #10
    bne :-
    ; Require both buttons released before arming each new prompt.
    ldy #8
calPrompt:
    jsr readPots
    lda #$7f
    jsr contacts
    and #$10
    beq escape
calSample:
    lda Pointer::buttons
    and #$0c                ; PC adapter FIRE 1/2 on LEFT/RIGHT, active low
    cmp #$0c
    beq releasedFire
    cpy #0
    beq calAccepted
    ldy #8
    bne calPrompt
releasedFire:
    cpy #0
    beq calPrompt
    dey
    jmp calPrompt
calAccepted:
    clc
    rts
escape:
    sec
    rts

; Use the same pair for the decimal display and the accepted sample.
readPots:
    MoveB Pointer::potX, readings
    MoveB Pointer::potY, readings+1
    ldx #0
    lda readings
    jsr decimalPot
    ldx #11
    lda readings+1
decimalPot:
    ; Keep intermediate digits off the live TED screen. Preserve Y
    ; (release debounce or idle sample counter) across both divisions.
    sty $06
    .macro digit divisor, column
        ldy #'0'
:       cmp #divisor
        bcc :+
        sbc #divisor
        iny
        bne :-
:       pha
        tya
        sta calLine+column,x
        pla
    .endmacro
    digit 100, 18
    digit 10, 19
    ora #'0'
    sta calLine+20,x
    ldy $06
    rts
.repeat 26,i
    .charmap $41+i,1+i
.endrepeat
offsets: .byte 0,10,20,30,40,50
messages:
    .byte "CENTER    ","MAX LEFT  ","MAX RIGHT ","MAX UP    ","MAX DOWN  ","BAD RANGE "
sampleLine:
    .byte "             POTX 000   POTY 000        "
instructions:
    .byte "   FIRE  CONFIRM       SPACE  CANCEL    "
.assert *-messages = 6*10+80, error, "calibration rows"
.repeat 26,i
    .charmap $41+i,$41+i
.endrepeat
