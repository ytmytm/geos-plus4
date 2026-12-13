; DeskTop P/4 V2.0, VLIR record 0. See docs/desktop.md for C64 parallels.
; Keep the original CVT metadata, padding and other records verbatim.
.setcpu "6502"
.segment "CVT"
    .incbin "desktop.cvt", 0, $02fa

.code
main:
.macro original first, limit
    .assert *-main = first-$1956, error, "DeskTop record offset changed"
    .incbin "desktop.cvt", $02fa+first-$1956, limit-first
.endmacro

selectDrive = $1af1
header = $8200
bam2 = $8900
bam3 = $9c80             ; conflicts with TED color memory on Plus/4
driveType = $848e
curDrive = $8489
driveData = $88bf       ; indexed by device number
stashRAM = $c2c8
changeDevice = $c2bc

original $1956, $1e05
clearMaps:
    ldy #$dd
    lda #0
:   sta header,y
    iny
    bne :-
    ldy $0520
    cpy #2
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
:   lda header,y
    sta $8a80,y
    lda bam2,y
    sta $7e00,y
    iny
    bne :-
    ldy $70
    lda driveType-8,y
    and #$0f
    cmp #3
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
    sta header,y
    lda $7e00,y
    sta bam2,y
    iny
    bne :-
    ldy $70
    lda driveType-8,y
    and #$0f
    cmp #3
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
; A/B share the first two descriptors with an isolated C/D boot.
; Keep the original three name buffers and share their common suffix.
    lda curDrive
    cmp #8
    beq firstName
    cmp #9
    beq secondName
    lda #$36
    bne storeName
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
original $4829, $5374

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
    pla
    sta $16
    jsr selectDrive
    lda driveType+3
    bne done
    lda #11
    jsr moveDrive
    lda #10
    jsr selectDrive
    lda $16
    jsr moveDrive
    lda #11
    jsr selectDrive
    lda #10
    jsr moveDrive
    lda $16
    jsr selectDrive
    jsr $3b4b
    jmp $51a8
done:
    rts

moveDrive:
    pha
    tay
    lda slotLow-8,y
    sta $04
    lda slotHigh-8,y
    sta $05
    lda #$90
    sta $03
    lda #0
    sta $02
    lda #$0d
    sta $07
    lda #$80
    sta $06
    lda #0
    sta $08
    jsr stashRAM
    pla
    sta $02
    lda curDrive
    pha
    tay
    lda driveData,y
    pha
    lda driveType-8,y
    pha
    bpl physical
    lda $02
    jsr selectDrive
    clv
    bvc moved
physical:
    lda $02
    jsr changeDevice
moved:
    ldy curDrive
    pla
    sta driveType-8,y
    pla
    sta driveData,y
    pla
    tay
    lda #0
    sta driveData,y
    sta driveType-8,y
    rts
slotLow:  .byte $00,$80,$00,$80
slotHigh: .byte $83,$90,$9e,$ab
original $5417, $5b24

.segment "OTHER"
    .incbin "desktop.cvt", $02fa+($5b24-$1956)
