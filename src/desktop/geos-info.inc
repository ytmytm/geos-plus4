; VLIR record 4 loads at overlayBase. Both dialogs share the original
; credit strings and a single enhancement credit.
aboutVector = $5b5b
aboutSpace = $6204
desktopInfo = $622c
drawDialog = $2483
kernelTitle = $6259
kernelAuthors = $626c
kernelTeam = $6288
copyright = $62a3
desktopTitle = $62cd
versionTitle = $62e1
versionAuthors = $62fa
conversion = $6316
converter = $6330
oldEnd = $65cf

    .org overlayBase
    .incbin "desktop.cvt", infoOffset, aboutVector-overlayBase
    jmp showAbout
    jmp showDesktopInfo
    .incbin "desktop.cvt", infoOffset+aboutVector+6-overlayBase, aboutSpace-aboutVector-6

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

desktopAbout:
    .byte DEF_DB_POS | 1
    creditLine 50, 12, desktopTitle
    creditLine 24, 22, kernelAuthors
    creditLine 34, 32, versionTitle
    creditLine 24, 42, versionAuthors
    creditLine 36, 54, conversion
    creditLine 62, 64, converter
    creditLine 13, 76, copyright
    creditLine 17, 86, enhanced
    .byte DBSYSOPV, 0
    .res kernelTitle-*, $ea
    .incbin "desktop.cvt", infoOffset+kernelTitle-overlayBase, oldEnd-kernelTitle

; Both descriptors start on the same page. Share the high byte and draw call.
    .assert >about = >desktopAbout, error, "dialog page mismatch"
showDesktopInfo:
    lda #<desktopAbout
    bne drawAbout
showAbout:
    lda #<about
drawAbout:
    ldx #>about
    jmp drawDialog
enhanced:
    .byte "Enhanced in 2026 by Maciej Witkowiak",0
infoEnd:
    .assert infoEnd <= $6600, error, "DeskTop overlay buffer exceeded"
    .reloc
