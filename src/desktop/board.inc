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
