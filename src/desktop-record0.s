; DeskTop P/4 V2.0, VLIR record 0. See docs/desktop.md for C64 parallels.
; Keep the original CVT metadata, padding and other records verbatim.
.setcpu "6502"
.include "geos.inc"
.segment "CVT"
    .incbin "desktop.cvt", 0, $02fa

.code
main:
.macro original first, limit
    .assert *-main = first-$1956, error, "DeskTop record offset changed"
    .incbin "desktop.cvt", $02fa+first-$1956, limit-first
.endmacro

selectDrive = $1af1
bam2 = $8900
bam3 = $9c80             ; conflicts with TED color memory on Plus/4
driveData = $88bf       ; indexed by device number

original $1956, $1e05
clearMaps:
    ldy #$dd
    lda #0
:   sta curDirHead,y
    iny
    bne :-
    ldy $0520
    cpy #DRV_1571
    bcc cleared
    bne twoMaps
    ldy #0
:   sta bam2,y
    iny
    bne :-
    beq cleared
twoMaps:
    ldy #$10
:   sta bam2,y
    sta bam3,y
    iny
    bne :-
cleared:
original $1e2d, $22f3

saveMaps:
    ldy #0
:   lda curDirHead,y
    sta $8a80,y
    lda bam2,y
    sta $7e00,y
    iny
    bne :-
    ldy $70
    lda _driveType,y
    and #$0f
    cmp #DRV_1581
    bne saved
    tya
    jsr selectDrive
    ldy #0
:   lda bam3,y
    sta $7f00,y
    iny
    bne :-
saved:
original $231e, $2350

restoreMaps:
    jsr $232c
    ldy #0
:   lda $8a80,y
    sta curDirHead,y
    lda $7e00,y
    sta bam2,y
    iny
    bne :-
    ldy $70
    lda _driveType,y
    and #$0f
    cmp #DRV_1581
    bne restored
    ldy #0
:   lda $7f00,y
    sta bam3,y
    iny
    bne :-
restored:
    rts
original $237b, $38be
.ifdef SPARSE
; Index the two visible name buffers by the same parity as the icons.
    lda curDrive
    and #1
    bne secondName
firstName:
    lda #$12
    bne storeName
secondName:
    lda #$24
storeName:
    sta $00,x
    lda #2
    sta $01,x
    rts
iconUnit:
    eor curDrive
    and #1
    eor curDrive
    rts
    .res $38e4-$1956-(*-main), $ea
.else
original $38be, $38e4
.endif
original $38e4, $4819
.ifdef SPARSE
    lda curDrive
    and #1
    clc
    adc #$14
    rts
    jmp iconUnit
    .res 4, $ea
.else
original $4819, $4829
.endif
original $4829, $527c
.ifdef SPARSE
    jmp driveKey
original $527f, $5374

; Preserve the two original dispatch addresses, including the drop path.
    lda #8
    .byte $2c
    lda #9
    jmp choose
driveKey:
    lda keyData
    cmp #$c1
    bcc normalKey
    cmp #$c5
    bcs normalKey
    sec
    sbc #$c1-8
choose:
    tay
    lda _driveType,y
    beq ignored
    tya
    pha
    jsr $4086               ; close the current view before changing pairs
    pla
    jsr SetDevice
    bnex ignored
    jsr $3b4b
    jmp $51a8               ; redraw through the original initialization path
ignored:
    rts
normalKey:
    jmp $527f
model:
    lda _driveType,y
    and #$0f
    rts
    .res $5417-$1956-(*-main), $ea
.else
original $527c, $5374

; Original physical renumbering via #11. Replace before enabling mixed drives.
swapA:
    lda #8
    .byte $2c            ; BIT abs consumes the LDA immediate at swapB
swapB:
    lda #9
    ldx driveType+2
    beq done
    bit $88c4
    bvc done
    pha
    jsr $4086
    PopB r10L
    jsr selectDrive
    lda driveType+3
    bne done
    lda #11
    jsr moveDrive
    lda #10
    jsr selectDrive
    lda r10L
    jsr moveDrive
    lda #11
    jsr selectDrive
    lda #10
    jsr moveDrive
    lda r10L
    jsr selectDrive
    jsr $3b4b
    jmp $51a8
done:
    rts

moveDrive:
    pha
    tay
    lda slotLow-8,y
    sta r1L
    lda slotHigh-8,y
    sta r1H
    LoadW r0, DISK_BASE
    LoadW r2, DISK_DRV_LGH
    LoadB r3L, 0
    jsr StashRAM         ; Plus/4 $C2C8 jumps to LDX #0 / RTS at $C25C
    PopB r0L
    PushB curDrive
    tay
    lda driveData,y
    pha
    lda _driveType,y
    pha
    bpl physical
    lda r0L
    jsr selectDrive
    clv
    bvc moved
physical:
    lda r0L
    jsr ChangeDiskDevice
moved:
    ldy curDrive
    pla
    sta _driveType,y
    pla
    sta driveData,y
    pla
    tay
    lda #0
    sta driveData,y
    sta _driveType,y
    rts
slotLow:  .byte $00,$80,$00,$80
slotHigh: .byte $83,$90,$9e,$ab
.endif
original $5417, $5a43
.ifdef SPARSE
    ; Compare models in both directions. $81 must not trigger the original
    ; disk driver load when returning to DeskTop on the RAM disk.
    jsr model
    sta r5L
    tya
    eor #1
    tay
    jsr model
    .res 2,$ea
.else
original $5a43, $5a51
.endif
original $5a51, $5b24

.segment "OTHER"
    .incbin "desktop.cvt", $02fa+($5b24-$1956)
