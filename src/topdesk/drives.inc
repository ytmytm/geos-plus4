; The Plus/4 kernel already classified the physical drives at boot.
; Use the original DTopDesk bitmap and patch tables for each unit.
    ldx #8
@loop:
    stx r10L
    lda driveType-8,x
    sta RealDrvType-8,x
    beq @empty
    bmi @ram
    cmp #3
    lda #OFF_CBM41
    bcc @paint
    lda #OFF_CBM81
    bne @paint
@ram:
    lda #OFF_RAM
    bne @paint
@empty:
    lda #OFF_UNKNOWN
@paint:
    jsr z7170
    ldx r10L
    inx
    cpx #12
    bne @loop
    lda #MENU_ICONS+4
    sta DI3616
    rts
