; The private VICE peer forwards $4B01/$4B02 at $52FE to the AVR keys.
.setcpu "6502"
.include "../include/geos.inc"
.include "../include/device.inc"
.code
    sei
    jsr sample
    sta $5300
    LoadW $52fe, $4b01
    jsr reopen
    sta $5301
    LoadW $52fe, $4b02
    jsr reopen
    sta $5302
    ; Rewrite a neighboring sector with its original bytes. T1 S0 must
    ; survive, while T1 S1 must require exactly one physical refill.
    jsr neighbor
    jsr WriteBlock
    bnex failed
    jsr sample
    MoveB SHADOW_HIT, $5303
    jsr neighbor
    MoveB SHADOW_HIT, $5304
    jsr neighbor
    MoveB SHADOW_HIT, $5305
    rts
neighbor:
    LoadW r1, $0101
    LoadW r4, $5500
    jsr ReadBlock
    bnex failed
    rts
reopen:
    jsr OpenDisk
    bnex failed
sample:
    LoadW r1, 1
    LoadW r4, $5400
    jsr ReadBlock
    bnex failed
    lda $5402
    rts
failed:
    jmp failed
