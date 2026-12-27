; Clearing RAM under ROM also erases
; CALL_SERVICE, so finish the transition to BASIC from common RAM.
clearKernel:
    ldx #$c0
    ldy #0
    sty r0L
    sty $ff06
    tya
@page:
    stx r0H
:   sta (r0),y
    iny
    bne :-
    inx
    cpx #$fd
    bcc @page
    ldx #resetEnd-resetCode-1
:   lda resetCode,x
    sta APP_RAM,x
    dex
    bpl :-
    jmp APP_RAM
resetCode:
.ifdef MAGIC
    sty magicReg
.endif
    sta $fdd0
    sta $ff3f
    jmp $fff6
resetEnd:

; A = FETCH_PRINTER or STORE_PRINTER, Y = encoded expansion bank.
; Each transfer covers the file header and exactly $0640 bytes at PRINTBASE.
printerTransfer:
    pha
    ldx #$10
    ; Bit 7 is a software flag. RAM disk banks have no LRU here.
    tya
    bpl :+
    ldx #$f4
:   stx r5H
    and #$7f
    sta r1L
    ldx #printerEnd-printerGate-1
:   lda $011d,x
    pha
    lda printerGate,x
    sta $011d,x
    dex
    bpl :-
    tsx
    lda $0101+printerEnd-printerGate,x
    cmp #STORE_PRINTER
    bne :+
    ; IRQs stay masked until the new selection is ready.
    LoadW GetFile+1, PRINTER_GET_FILE
    MoveB r1L, r1H
    LoadB r1L, HANNES_HOME
    LoadB readPtr, r4
    LoadB writePtr, r5
    bne readyPrinter
:   LoadB r1H, HANNES_HOME
readyPrinter:
    ldy #0
    sty r4L
    sty r5L
    sty r2L
    LoadB r4H, >fileHeader
    jsr $011d
    LoadB r4H, >PRINTBASE
:   jsr $011d
    inc r4H
    lda r4H
    cmp #$7f
    bne :-
    LoadB r2L, $40
    jsr $011d
    ldx #0
:   pla
    sta $011d,x
    inx
    cpx #printerEnd-printerGate
    bne :-
    pla
    ldx #0
    rts
printerGate:
    .org $011d
    sta $ff3f
printerLoop:
    ldx r1L
    stx HANNES_REG
readPtr = *+1
    lda (r5),y
    ldx r1H
    stx HANNES_REG
writePtr = *+1
    sta (r4),y
    iny
    cpy r2L
    bne printerLoop
    ldx #HANNES_HOME
    stx HANNES_REG
    sta $ff3e
    inc r5H
    rts
    .reloc
printerEnd:
