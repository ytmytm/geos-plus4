; GEOS 3.53 boot test with one C0/C1/C2 image in VICE.
.setcpu "6502"
.import __BRIDGE_LOAD__, __BRIDGE_SIZE__

.segment "START"
    jmp install
    jmp start
    .byte 9, "CBM"

; Phoenix sets $FB. Use the same SYS locations as Parobek.
install:
    lda $fb
    and #3
    tax
    dex
    stx $76                 ; KEY index (0=F1, 1=F2, 2=F3)
    ldy sysOffset,x
    ldx #0
:   lda stub,x
    sta $05f5,y
    iny
    inx
    cpx #stubEnd-stub
    bne :-
    lda $fb
    sta $05f5-stubEnd+stub+2,y

    ldx $76
    ldy keyOffset,x
    ldx #0
:   lda keys,y
    sta $0340,x
    iny
    inx
    cpx #8
    bne :-
    stx $05f2               ; text length
    lda #$40
    sta $22
    lda #$03
    sta $23
    lda #$07                 ; keep IRQs masked during the ROM scan
    sta $05f4
    lda #$49
    sta $05f0
    lda #$ff
    sta $05f1
    lda $fb
    ldx #0
    jsr $fcfa               ; BASIC KEY via $FF49, return to Phoenix
    sei
    rts

sysOffset: .byte 0,1578-1525,1546-1525
keyOffset: .byte 0,8,16
keys: .byte "SYS1525",13,"SYS1578",13,"SYS1546",13
stub:
    sei
    ldx #0                  ; patch the selector in RAM
    sta $fdd0,x
    stx $fb
    jmp $8003
stubEnd:

start:
    cld
    ldx #<__BRIDGE_SIZE__
:   lda __BRIDGE_LOAD__-1,x
    sta bridge-1,x
    dex
    bne :-
    lda $fb
    sta selectBank+1
    jsr copySystem
    jmp mount

; Copy whole pages and the remaining bytes from ROM to RAM underneath it.
.macro copy source, dest, length
    lda #<source
    sta $02
    lda #>source
    sta $03
    lda #<dest
    sta $04
    lda #>dest
    sta $05
    ldx #>length
    lda #<length
    jsr transfer
.endmacro

transfer:
    sta $06
    ldy #0
:   lda ($02),y
    sta ($04),y
    iny
    bne :-
    inc $03
    inc $05
    dex
    bne :-
    ldy $06
    beq done
:   dey
    lda ($02),y
    sta ($04),y
    tya
    bne :-
done:
    rts

copySystem:
    copy system, $1001, (systemEnd-system)
    rts
copyDriver:
    copy tcbm, $9000, $6d2
    rts

.segment "BRIDGE"
; Exomizer returns to $0700. Copy the overlay after decompression
; because the SFX also overwrites gaps between segments.
bridge:
    sei
selectBank:
    ldx #0
    sta $fdd0,x
    jsr copyDriver
    sta $fdd0
    lda #8
    sta $ae
    jmp $0900
mount:
    lda #0
    sta $fdd0
    sta $fb
    ; TCBM2SD #8 test profile. The card starts in the root directory after reset.
    lda #endName-name
    ldx #<name
    ldy #>name
    jsr $ffbd
    lda #15
    ldx #8
    ldy #15
    jsr $ffba
    jsr $ffc0
    lda #15
    jsr $ffc3
    jmp $100d               ; SYS4109 from the SFX header
name: .byte "CD:GEOS.D64"
endName:
.assert __BRIDGE_SIZE__ < 256, lderror, "bridge size"

.segment "SYSTEM"
system: .incbin "build/system.prg", 2
systemEnd:
.assert systemEnd-system < $7000, error, "SFX poza dolnym RAM"

.segment "DRIVERS"
tcbm:   .incbin "build/tcbm2sd.overlay"
real:   .incbin "build/1551.overlay"
tdisk:  .incbin "build/tdisk-0400.bin"
.assert real-tcbm = $6d2 .and tdisk-real = $6d2 .and *-tdisk = 500, error, "driver size"
; Port budgets. Replace the padding with each module's code.
.segment "IEC1541"
    .res $d80, $ff
.segment "IEC1571"
    .res $d80, $ff
.segment "IEC1581"
    .res $d80, $ff
.segment "RAMDISK"
    .res $700, $ff
.segment "HANNES"
    .res $200, $ff
.segment "SHADOW"
    .res $400, $ff
.segment "PAD"
    .byte $ff
