; The private VICE peer forwards $4B01/$4B02 at $52FE to the AVR keys.
.setcpu "6502"
.include "../include/geos.inc"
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
