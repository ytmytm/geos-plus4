.scope Board
.include "../include/geos.inc"
.include "../include/device.inc"
.include "../input/layout.inc"
profiles = BANK_SAVE+1
driveData = CACHE_OWNER
destUnit: .byte 0
portProfile:
    .byte PROFILE_1551_A, PROFILE_1551_B
    .byte PROFILE_SD_A, PROFILE_SD_B
.include "../desktop/exchange.inc"
.include "../desktop/move.inc"
.include "../desktop/cache-printer.inc"

; Keep the outgoing driver and IRQ active until the replacement is complete.
stage = $7d00
install:
    MoveW r15, r6
    jsr FindFile
    bnex failedInput
    stx r9L
    LoadB r9H, >dirEntryBuf
    jsr GetFHdrInfo
    bnex failedInput
    lda r7H
    cmp #>inputBase
    bne incompatible
    lda r7L
    cmp #<inputBase
    bne incompatible
    LoadW r7, stage
    LoadW r2, joystickLength
    jsr ReadFile
    bnex failedInput
    lda r2H
    bne incompatible
    lda r2L
    beq activate
    cmp #joystickLength-inputLength
    bne incompatible
activate:
    php
    sei
    stx $fd02
    LoadW IRQ_VECTOR, $f7e2
:   lda stage,x
    sta inputBase,x
    lda stage+joystickLength-256,x
    sta inputBase+joystickLength-256,x
    inx
    bne :-
    jsr inputBase
    plp
    ldx #0
failedInput:
    rts
incompatible:
    ldx #INCOMPATIBLE
    rts
.endscope

; Use the same physical move, TPI pinning, and cache ownership as DeskTop.
z7561:
    lda V3A1A
    sta v6F2E
    ldy V3A1B
    sty v6F2F
    cpy V3A1A
    beq rejected
    ; DeskTop always parks A or B first. TopDesk can start the exchange
    ; on either side, so pin the other operand to its TPI as well.
    ldx Board::profiles-8,y
    cpx #Board::PROFILE_1551
    beq pinTarget
    cpx #Board::PROFILE_SD
    bne parked
    iny
    iny
pinTarget:
    ldx Board::portProfile-8,y
    ldy V3A1B
    txa
    sta Board::profiles-8,y
    lda V3A1A
parked:
    ldy #16
    jsr Board::move
    cpx #0
    bne rejected
    lda v6F2F
    ldy v6F2E
    jsr Board::move
    cpx #0
    bne undoFirst
    lda v6F2F
    tay
    jsr Board::move
    cpx #0
    bne undoSecond
    clc
    rts
undoSecond:
    lda v6F2E
    ldy v6F2F
    jsr Board::move
    cpx #0
    bne rejected
undoFirst:
    lda v6F2E
    tay
    jsr Board::move
rejected:
    sec
    rts
