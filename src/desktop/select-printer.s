; SELECT PRINTER from disk 3A. Reuse its empty name table for the
; cache loader. The accessory already reserves $5C00 through $7F40.
.setcpu "6502"
.include "../include/geos.inc"
.include "../include/device.inc"
.org $5c00
names = $6043
resume = $5d05
.macro originalUntil limit
    .incbin "select-printer.bin", *-$5c00, limit-*
.endmacro
originalUntil $5c0f
    .byte >names           ; FindFTypes
originalUntil $5c3a
    .byte >names           ; empty list
originalUntil $5cd8
    .byte >names           ; selected row
originalUntil $5ce5
    ldx #r4
    jsr GetPtrCurDkNm
    ldy #0
:   lda (r4),y
    beq terminate
    cmp #$a0
    beq terminate
    sta PrntDiskName,y
    iny
    cpy #16
    bne :-
terminate:
    lda #0
    sta PrntDiskName,y
    jsr cachePrinter
    .res resume-*, $ea
originalUntil $5e43
.include "cache-printer.inc"
originalUntil $5f1b
.repeat 12,i
    .word names+17*i
    originalUntil $5f1b+5*(i+1)
.endrepeat
originalUntil $5ff7
