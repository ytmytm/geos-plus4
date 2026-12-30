; The five extra input drivers fit next to the drive uploads on both sizes.
; Copy to the loader's staging area before enabling the new IRQ handler.
.segment "UPLOAD"
inputs:
    .incbin "build/input/1.bin"
    .incbin "build/input/2.bin"
    .incbin "build/input/3.bin", 0, limits-inputBase
    ; A steady center at 128 plus the calibrator's two-count idle margin.
    ; Travel to 0 and 255 gives floor(126/8) and floor(125/8).
    .byte 126,126,130,130,15,15,15,15
    .incbin "build/input/3.bin", limits-inputBase+8
    .incbin "build/input/4.bin"
    .incbin "build/input/5.bin"
    .assert *-inputs = (keyboardMode-1)*inputLength, error, "input table size"

.segment "SHADOW"
embeddedInput:
    sec
    sbc #ROM_INPUT+1
    asl
    tax
    lda inputTable,x
    sta $02
    lda inputTable+1,x
    sta $03
    LoadW $04, Loader::buffer
    ldx #>inputLength
    lda #<inputLength
    jmp magicUpload
inputTable:
    .repeat keyboardMode-1, i
        .word inputs+i*inputLength
    .endrepeat

.ifdef EMBEDDED
.ifdef TOPDESK
embeddedDesktop:
    copy deskHeader, fileHeader, 256, fromBank4
    copy topCode, $3400, topSize, fromBank4
    ldx #0
    rts
.segment "DESK0"
deskHeader:
    .byte 0,$ff
    .incbin "build/desktop-sparse.cvt", 254,254
topCode:
    .incbin "build/topdesk.bin"
topSize = *-topCode
.else
; Commands $50..$55 select a DeskTop VLIR record. Preserve the GEOS
; registers borrowed by transfer, including when called inside DeskTop.
.include "../desktop/desktop-layout.inc"
embeddedDesktop:
    tay
    ldx #4
:   lda $02,x
    pha
    dex
    bpl :-
    tya
    sec
    sbc #ROM_DESKTOP
    bne overlayRecord
    copy firstPart, recordStart, firstSize, fromBank4
    copy deskHeader, fileHeader, 256, fromBank5
    copy lastPart, (recordStart+firstSize), lastSize, fromBank5
    jmp restoreRegs
overlayRecord:
    asl
    asl
    tax
    lda overlayTable-4,x
    sta $02
    lda overlayTable-3,x
    sta $03
    LoadW $04, overlayBase
    lda overlayTable-1,x
    ldy overlayTable-2,x
    tax
    tya
    jsr fromBank5
restoreRegs:
    ldx #0
:   pla
    sta $02,x
    inx
    cpx #5
    bne :-
    ldx #0
    rts

overlayTable:
    .repeat 5,i
        .word .ident(.sprintf("record%d",i+1))
        .word .ident(.sprintf("size%d",i+1))
    .endrepeat

.segment "DESK0"
firstSize = $3b00
firstPart: .incbin "build/embedded/record0", 0, firstSize

.segment "DESK1"
lastPart: .incbin "build/embedded/record0", firstSize
lastSize = *-lastPart
    .assert firstSize+lastSize = recordEnd-recordStart, error, "DeskTop base size"
deskHeader:
    .byte 0,$ff
    .incbin "build/embedded/desktop.cvt", 254,254
.repeat 5,i
    .ident(.sprintf("record%d",i+1)):
    .incbin .sprintf("build/embedded/record%d",i+1)
    .ident(.sprintf("size%d",i+1)) = *-.ident(.sprintf("record%d",i+1))
.endrepeat
.endif
.endif
