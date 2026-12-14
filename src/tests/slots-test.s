; Replace DeskTop after its first trip through MainLoop.
.setcpu "6502"
.include "../include/geos.inc"
.code
    sei
next:
    ldx index
    lda units,x
    beq done
    jsr SetDevice
    bnex failed
    jsr OpenDisk
    bnex failed
    LoadW r1, $0001
    LoadW r4, $5000
    jsr ReadBlock
    bnex failed
    ldx index
    lda $5002
    sta $5100,x
    inc index
    bne next
failed:
    stx $5110
.export done
done:
    jmp done
index: .byte 0
units: .byte 8,9,10,11,9,8,11,10,0
