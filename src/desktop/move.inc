; First park the outgoing IEC unit at #16. Each following exchange
; carries the parked identity forward until the last move unsets bit 4.
move:
    sty destUnit
    jsr SetDevice
    bnex failed
    ldy curDrive
    lda profiles-8,y
    cmp #PROFILE_1571
    bcs :+
    cmp #PROFILE_1541
    bne stop
:   lda destUnit
    jsr ChangeDiskDevice
    jmp stopped
stop:
    jsr ExitTurbo
stopped:
    bnex failed
    ldx curDrive
    ldy destUnit
    cpy #16
    beq :+
    jmp exchange
:
    lda profiles-8,x
    cmp #PROFILE_1551
    beq pin
    cmp #PROFILE_SD
    bne success
    inx
    inx
pin:
    lda portProfile-8,x
    ldx curDrive
    sta profiles-8,x
success:
    ldx #0
failed:
    rts
