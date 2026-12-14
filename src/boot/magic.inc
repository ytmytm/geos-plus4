; START is mirrored at $8000 in all four C1LO banks. The next opcode
; after each latch write therefore has the same address and contents.
magicReg = $fdfe
.export copySystem, stageKernel
.import __START_SIZE__
.assert __START_SIZE__ <= $500, lderror, "Magic Cart prefix exceeds $8500"

; A and X hold the byte and page counts. transfer initializes Y.
magicUpload:
    ldy #3
    sty magicReg
    jsr transfer
    jmp magicHome

; Preserve the command in A and the GEOS unit in Y. The caller needs
; X=0 for stack restoration and Y for the IEC M-E result.
magicSwitch:
    ldx #2
    stx magicReg
    jsr switchDriver
magicHome:
    ldx #0
    stx magicReg
    rts
