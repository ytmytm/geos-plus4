; Disposable startup code. The joystick remains live until a complete,
; matching input file has been read from the selected GEOS drive.
.segment "INPUTLOAD"
.export limits
.scope Loader
.export loadInput, readInput, installInput, inputReady
buffer = $1800
loadInput:
    .assert * = $0e00, lderror, "boot input hook"
    ldy inputChoice
    beq finished
    ldx #0
next:
    dey
    beq selected
    inx
    inx
:   lda names,x
    inx
    cmp #0
    bne :-
    beq next
selected:
    stx row
    lda rememberedInput
    cmp inputChoice
    bne readInput
    jsr validate
    beq installInput
readInput:
    lda row
    clc
    adc #<(names+2)
    sta r6L
    lda #>(names+2)
    adc #0
    sta r6H
    jsr FindFile
    bnex failed
    lda dirEntryBuf+OFF_GFILE_TYPE
    cmp #INPUT_DEVICE
    bne failed
    LoadW r9, dirEntryBuf
    jsr GetFHdrInfo
    bnex failed
    ldx #6
:   lda fileHeader+O_GHCMDR_TYPE,x
    cmp expected,x
    bne failed
    dex
    bpl :-
    LoadW r2, inputLength
    LoadW r7, buffer
    jsr ReadFile
    bnex failed
    lda r2L
    ora r2H
    bne failed
    jsr validate
    beq installInput
failed:
    LoadB inputChoice, 0
finished:
    rts
installInput:
    php
    sei
    ldx #0
:   lda buffer,x
    sta inputBase,x
    lda buffer+inputLength-256,x
    sta inputBase+inputLength-256,x
    inx
    bne :-
    lda inputChoice
    cmp #3
    bne init
    lda saveCalibration
    ora haveCalibration
    beq init
    ldx #7
:   lda calibration,x
    sta limits,x
    dex
    bpl :-
init:
    jsr inputBase
    plp
inputReady:
    rts

; Two running sums over vectors, device ID and immutable code.
validate:
    lda #0
    sta r0L
    sta r0H
    ldx #0
firstPage:
    lda buffer,x
    jsr accumulate
    inx
    cpx #inputState-inputBase
    bne :+
    ldx #inputCode-inputBase
:   cpx #0
    bne firstPage
:   lda buffer+256,x
    jsr accumulate
    inx
    cpx #<inputLength
    bne :-
    ldx row
    lda r0L
    cmp names,x
    bne :+
    lda r0H
    cmp names+1,x
:   rts
accumulate:
    clc
    adc r0L
    sta r0L
    clc
    adc r0H
    sta r0H
    rts
expected:
    .byte $80 | USR, INPUT_DEVICE, 0
    .word inputBase, inputBase+inputLength
row: .byte 0
names:
    .include "../../build/input/names.inc"
.endscope
