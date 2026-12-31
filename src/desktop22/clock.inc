; Use the GEOS software clock, keeping the US 12-hour editor and dates.
readHour:
    lda hour
    ldx #'A'
    cmp #12
    bcc :+
    sbc #12
    ldx #'P'
:   cmp #0
    bne :+
    lda #12
:   rts
procRoutClock:
    bit flagUpdClock
    bmi @exit
    jsr readHour
    pha
    txa
    ldx #6
    jsr writeClockData
    pla
    jsr convDez2ASCII
    pha
    txa
    ldx #0
    jsr writeClockData
    inx
    pla
    jsr writeClockData
    lda minutes
    jsr convDez2ASCII
    pha
    txa
    ldx #3
    jsr writeClockData
    inx
    pla
    jsr writeClockData
    lda hour
    ora minutes
    beq updDateTime
@exit:
    rts
