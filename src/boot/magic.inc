; START is mirrored at $8000 in all populated C1LO banks. The next opcode
; after each latch write therefore has the same address and contents.
magicReg = $fdfe
.export copySystem, stageKernel
.import __START_SIZE__
.assert __START_SIZE__ <= $500, lderror, "Magic Cart prefix exceeds $8500"

; A and X hold the byte and page counts. transfer initializes Y.
.ifdef EMBEDDED
fromBank4:
    ldy #4
    bne bankTransfer
fromBank5:
    ldy #5
    bne bankTransfer
.endif
magicUpload:
    ldy #3
bankTransfer:
    sty magicReg
    jsr transfer
    jmp magicHome

; Preserve the command in A and the GEOS unit in Y. The caller needs
; X=0 for stack restoration and Y for the IEC M-E result.
magicSwitch:
.ifdef EMBEDDED
    cmp #ROM_DESKTOP
    bcc :+
    jmp embeddedDesktop
:
.endif
    cmp #ROM_INPUT+1
    bcc :+
    jmp embeddedInput
:
    ldx #2
    stx magicReg
    jsr switchDriver
magicHome:
    ldx #0
    stx magicReg
    rts
