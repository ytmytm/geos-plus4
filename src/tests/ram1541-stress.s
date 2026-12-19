; Destructive cold-start test. Keep code, stack and display below $1000.
.setcpu "6502"
.include "../include/geos.inc"
.include "../hannes/hannes.inc"
.import __TEST_LOAD__
display = $0c00
buffer = $f400
selector = $f8
pageHi = $f9
pattern = $fa
offset = $fb

.code
    .word $1001
    .word endline,10
    .byte $9e,"4109",0
endline: .word 0
    .assert * = $100d, lderror, "SYS entry"
    sei
    cld
    ldx #$ff
    txs
    inx
:   .repeat 6, i
        lda __TEST_LOAD__+i*256,x
        sta start+i*256,x
        .if i < 4
            lda #$20
            sta display+i*256,x
            lda #$71
            sta $0800+i*256,x
        .endif
    .endrepeat
    inx
    bne :-
    ldx #79
:   lda heading,x
    sta display+3*40,x
    lda legend,x
    sta display+23*40,x
    dex
    bpl :-
    jmp start

.segment "TEST"
start:
    LoadB HANNES_REG, HANNES_HOME
    sta $ff3f
    LoadW r4, buffer
    ldx #titleEnd-caption-1
:   lda caption,x
    sta display,x
    dex
    bpl :-
    ldx #captionEnd-titleEnd-1
:   lda titleEnd,x
    sta display+80,x
    dex
    bpl :-
    LoadB pattern, 0
    sta $ff15              ; white text needs a dark background in BASIC
    sta $ff19
pass:
    ; A write through a late latch may corrupt the same address at home.
    LoadB guardStore+2, $10
    ldy #0
    lda #$a5
guardStore:
    sta $1000,y
    iny
    bne guardStore
    inc guardStore+2
    ldx guardStore+2
    cpx #>buffer
    bne guardStore

    LoadB offset, writeGate-readGate
phase:
    ldx #0
    ldy offset
:   lda readGate,y
    sta $0100,x
    iny
    inx
    cpx #gateSize
    bne :-
    LoadB selector, HANNES_FIRST
nextBank:
    LoadB pageHi, $10
nextPage:
    lda selector
    ldx #40
    jsr hex
    lda pageHi
    jsr hex
    lda offset
    beq read
    ldy #0
:   jsr expected
    sta buffer,y
    iny
    bne :-
    lda selector
    sta $0103
    lda pageHi
    sta $0109
    jsr $0100
    jmp advance
read:
    lda selector
    sta $0101
    lda pageHi
    sta $0107
    sta guardRead+2
    ldy #0
:   sta buffer,y
    iny
    bne :-
    jsr $0100
    ldy #0
check:
    lda #$a5
guardRead:
    cmp $1000,y
    bne homeError
    jsr expected
    cmp buffer,y
    bne dataError
    iny
    bne check
advance:
    inc pageHi
    lda pageHi
    cmp #$f3
    bcc nextPage
    ldx selector
    cpx #HANNES_FIRST+2     ; 228 + 228 + 227 pages
    beq phaseDone
    cmp #$f4
    bcc nextPage
    inc selector
    jmp nextBank
phaseDone:
    lda offset
    beq passDone
    LoadB offset, 0
    jmp phase
passDone:
    inc display+80
    lda pattern
    bne success
    LoadB pattern, $ff
    jmp pass
homeError:
    ldx #8                  ; H
    pha
    lda guardRead+2
    sta actual+2
    pla
    jmp failed
dataError:
    ldx #4                  ; D
failed:
    stx display+48
    pha
    ldx #44
    tya
    jsr hex
    ldx #50
    pla
    jsr hex
    inx
actual:
    lda buffer,y
    jsr hex
    LoadB $ff19, $42
    jmp matrix
success:
    LoadB $ff19, $45
    LoadB display+48, 15
    LoadB display+49, 11
    jmp matrix

; Adjacent bytes encode different parts of the address.
expected:
    tya
    lsr
    tya
    bcs :+
    eor pageHi
    jmp invert
:   eor selector
invert:
    eor pattern
    rts
hex:
    pha
    lsr
    lsr
    lsr
    lsr
    jsr digit
    pla
    and #15
digit:
    cmp #10
    bcc :+
    sbc #9                  ; screen code A..F
    bcs storeDigit
:   adc #48
storeDigit:
    sta display,x
    inx
    rts
.include "../hannes/ram-gates.inc"

    .include "ram1541-matrix.inc"
.segment "SITES"
caption:
    .byte "BNADDR  E EX RD   7C-7E/7F   BANKS 78-7F"
titleEnd:
    .byte "0 OF 2 PASSES"
captionEnd:
