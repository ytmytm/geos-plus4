; The Plus/4 dialog dispatcher has no DRIVE command. Register icons in
; the same table as OK and Cancel. Both callers use the standard box.
.export p4Drives
p4Drives:
    ldx #0
nextUnit:
    lda driveType,x
    beq skipUnit
    txa
    pha
    asl
    clc
    adc #13
    sta r3L
    lda #104
    sta r2L
    lda iconLo,x
    sta r5L
    lda iconHi,x
    sta r5H
    jsr $f29e
    pla
    tax
skipUnit:
    inx
    cpx #4
    bne nextUnit
    rts
iconLo: .lobytes buttonA,buttonB,buttonC,buttonD
iconHi: .hibytes buttonA,buttonB,buttonC,buttonD

.macro driveButton unit, top, upper, middle, lower, bottom
    .local bitmap, click
    .word bitmap
    .byte 0,0,2,16
    .word click
click:
    lda #$88+unit
    jmp $f19d
bitmap:
    .byte $a0,$ff,$ff,$80,$01,$80,$01,$80,$01
    .dbyt top,upper,upper,middle,lower,lower,bottom
    .byte $80,$01,$80,$01,$80,$01,$80,$01,$ff,$ff
.endmacro
buttonA: driveButton 0,$83c1,$8421,$87e1,$8421,$8421
buttonB: driveButton 1,$87c1,$8421,$87c1,$8421,$87c1
buttonC: driveButton 2,$83e1,$8401,$8401,$8401,$83e1
buttonD: driveButton 3,$87c1,$8421,$8421,$8421,$87c1
