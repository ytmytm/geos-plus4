; Save the possible resident driver before restoring the joystick and tail.
; The loader validates it after OpenDisk with system ROM hidden.
.segment "RESUME"
.export resume, unpackKernel, reuseKernel
resume:
    sei
    cld
    sta $ff3f
    ; Save a candidate before restoring the built-in joystick. Only a
    ; matching preference, device ID and JMP table allow reuse.
    ldx #0
:   lda inputBase,x
    sta $1800,x
    lda inputBase+inputLength-256,x
    sta $1800+inputLength-256,x
    inx
    bne :-
:   lda pointerImage,x
    sta $fb40,x
    lda pointerImage+$c0,x
    sta $fc00,x
    inx
    bne :-

    ; Restore observed self-modifying operands, device state and the two
    ; desk accessory patches. Any other difference must pass the full check.
    ldx #0
:   lda fixes,x
    beq verify
    sta $03
    lda fixes+1,x
    sta $02
    ldy fixes+2,x
    inx
    inx
    inx
patch:
    lda fixes,x
    sta ($02),y
    inx
    dey
    bpl patch
    bmi :-
verify:
    LoadW $02, $bf40
    ldx #$3c
    ldy #0
    sty $04
    sty $05
    sty $06
    clc
loop:
    lda $04
    adc ($02),y
    sta $04
    adc $05
    sta $05
    adc $06
    sta $06
    iny
    bne loop
    inc $03
    dex
    bne loop
    ldx #2
:   lda $04,x
    cmp checksum,x
    bne unpackKernel
    dex
    bpl :-
reuseKernel:
    sta $ff3e
    jmp bridge
unpackKernel:
    sta $ff3e
    ldx selectBank+1
    sta $fdd0,x
    jsr stageKernel
    sta $fdd0
    jmp $2001
checksum: .incbin "resident.sum"
pointerImage: .incbin "high.prg", 2+$3c00
.macro fix addr, count
    .byte >addr, <addr, count-1
    .repeat count,i
        .incbin "high.prg", 2+addr-$bf40+count-1-i, 1
    .endrepeat
.endmacro
fixes:
    fix (GetFile+1),2
    fix PRINTER_BANK,1
    fix $c3cf,2
    fix $cc8d,3
    fix $cd5b,3
    fix $cedb,6
    fix $cf5e,1
    fix $d5b5,1
    fix $d5ce,1
    fix $d5f9,31
    fix $d650,34
    fix $fac1,1
    fix $faf0,2
    .byte 0
.assert *-fixes <= 256, error, "repair index overflow"
