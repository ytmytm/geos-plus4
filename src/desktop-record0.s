; DeskTop P/4 V2.0, VLIR record 0. See docs/desktop.md for C64 parallels.
; Keep the original CVT metadata, padding and other records verbatim.
.setcpu "6502"
.include "geos.inc"
.include "device.inc"
profiles = BANK_SAVE+1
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
original $237b, $3742
.ifdef SPARSE
    ; A is still on the stack at $3740. Use the actual descriptor Y.
    sec
    sbc #$14
    tay
    lda letterY,y
    sta r1H
    LoadW r11, $0119
    tya
    clc
    adc #'A'
    jsr $c145
    jmp $376c
letterY: .byte $28,$4c,$78
drop:
    bit three
    bpl :+
    jmp swap
:   rts
    .res $376c-$1956-(*-main), $ea
.else
original $3742, $376c
.endif
original $376c, $38be
.ifdef SPARSE
    lda curDrive
    jsr iconIndex
    beq firstName
    cmp #1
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
    jsr iconIndex
    adc #$14
    rts
    jmp iconUnit
    .res 4, $ea
.else
original $4819, $4829
.endif
original $4829, $51a8
.ifdef SPARSE
    jsr prepareView
    nop
original $51ac, $527c
.else
original $51a8, $527c
.endif
.ifdef SPARSE
    jmp driveKey
original $527f, $5374

; Keep both jump targets used by the original C drop and keyboard table.
    lda #8
    .byte $2c
    lda #9
    jmp drop
driveKey:
    lda keyData
    cmp #$c1
    bcc normalKey
    cmp #$c5
    bcs normalKey
    sec
    sbc #$c1-8
    ldx three
    beq choose
    cmp #10
    bcs ignored
swap:
    sta target
    jsr $4086
    lda target
    ldy #11
    jsr move
    bnex ignored
    lda #10
    ldy target
    jsr move
    bnex undoFirst
    lda #11
    ldy #10
    jsr move
    bnex undoSecond
    lda target
    jmp redraw
undoSecond:
    lda target
    ldy #10
    jsr move
    bnex ignored
undoFirst:
    lda #11
    ldy target
    jsr move
    rts
choose:
    tay
    lda _driveType,y
    beq ignored
    tya
    pha
    jsr $4086
    pla
redraw:
    jsr SetDevice
    bnex ignored
    jsr $3b4b
    jmp $51a8
ignored:
    rts
normalKey:
    jmp $527f
prepareView:
    lda #0
    sta three
    lda driveType+3
    bne prepared
    ldx #2
:   lda driveType,x
    beq prepared
    dex
    bpl :-
    stx three
    lda curDrive
    cmp #10
    bne prepared
    lda #8
    jsr SetDevice
prepared:
    ldx #$48
    lda #0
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
    ; Every configured slot has a ROM driver. No disk driver file is needed.
    tya
    eor #1
    tay
    lda _driveType,y
    beq noPartner
    inc NUMDRV
    jmp $5a6f
noPartner:
    jmp $5abc
iconIndex:
    bit three
    bpl pairIndex
    and #3
    clc
    rts
pairIndex:
    and #1
    clc
    rts
target: .byte 0
three: .byte 0
destUnit: .byte 0
portProfile:
    .byte PROFILE_1551_A, PROFILE_1551_B
    .byte PROFILE_SD_A, PROFILE_SD_B
    .res $5a6f-$1956-(*-main), $ea
original $5a6f, $5a92
    lda three
original $5a95, $5abf

; Move a slot to a vacant number. Stop the old overlay before moving its
; turbo flag. Reuse the fourth slot only when D is unconfigured.
move:
    sty destUnit
    jsr SetDevice
    bnex failed
    ldy curDrive
    lda profiles-8,y
    cmp #PROFILE_1541
    bne stop
    lda destUnit
    jsr ChangeDiskDevice
    jmp stopped
stop:
    jsr ExitTurbo
stopped:
    bnex failed
    ldx curDrive
    ldy destUnit
    lda profiles-8,x
    cmp #PROFILE_1551
    beq pin
    cmp #PROFILE_SD
    bne publish
    inx
    inx
pin:
    lda portProfile-8,x
    ldx curDrive
publish:
    sta profiles-8,y
    lda _driveType,x
    sta _driveType,y
    lda _turboFlags,x
    sta _turboFlags,y
    lda driveData,x
    sta driveData,y
    lda #0
    sta driveData,x
    sta profiles-8,x
    sta _driveType,x
    sta _turboFlags,x
    tax
failed:
    rts
    .res $5b24-$1956-(*-main), $ea
.else
original $5a43, $5b24
.endif

.segment "OTHER"
    .incbin "desktop.cvt", $02fa+($5b24-$1956)
