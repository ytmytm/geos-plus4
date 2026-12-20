; VLIR record 4 loads at overlayBase. Preserve the separate DeskTop-Info
; dialog and its shared credit strings at their original addresses.
aboutVector = $5b5b
aboutSpace = $6204
desktopInfo = $622c
drawDialog = $2483
kernelTitle = $6259
kernelAuthors = $626c
kernelTeam = $6288
copyright = $62a3
conversion = $6316
converter = $6330
oldEnd = $65cf

    .org overlayBase
    .incbin "desktop.cvt", infoOffset, aboutVector-overlayBase
    jmp showAbout
    .incbin "desktop.cvt", infoOffset+aboutVector+3-overlayBase, aboutSpace-aboutVector-3

.macro creditLine column, baseline, text
    .byte DBTXTSTR, column, baseline
    .word text
.endmacro

about:
    .byte DEF_DB_POS | 1
    creditLine 58, 16, kernelTitle
    creditLine 28, 27, kernelAuthors
    creditLine 30, 37, kernelTeam
    creditLine 36, 51, conversion
    creditLine 62, 61, converter
    creditLine 13, 75, copyright
    creditLine 17, 86, enhanced
    .byte DBSYSOPV, 0
    .res desktopInfo-*, $ea
    .incbin "desktop.cvt", infoOffset+desktopInfo-overlayBase, oldEnd-desktopInfo

; Move the seven-byte entry into the last sector to make room for DBTXTSTR.
showAbout:
    ldx #>about
    lda #<about
    jmp drawDialog
enhanced:
    .byte "Enhanced in 2026 by Maciej Witkowiak",0
infoEnd:
    .assert infoEnd <= $6600, error, "DeskTop overlay buffer exceeded"
    .reloc
