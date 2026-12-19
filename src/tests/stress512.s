; Cold-start destructive test. Keep all code and the display below $1000.
.setcpu "6502"
.include "../include/geos.inc"
.include "../hannes/hannes.inc"
.import __TEST_LOAD__
.export finished
screen = $0c00
buffer = $f400
line = $e0
base = $e2
home = $e3
bank = $e4
page = $e5
trial = $e6
mask = $e7
phase = $e8
want = $e9
got = $ea
pos = $eb

.code
    .word $1001
    .word endline,10
    .byte $9e,"4109",0
endline: .word 0
    sei
    cld
    ldx #$ff
    txs
    inx
:   .repeat 6, i
        lda __TEST_LOAD__+i*256,x
        sta start+i*256,x
        .if i < 4
            lda template+i*256,x
            sta screen+i*256,x
            lda #$71
            sta $0800+i*256,x
        .endif
    .endrepeat
    inx
    bne :-
    jmp start

.repeat 26, i
    .charmap $41+i,1+i
.endrepeat
.macro row text
    .local begin
begin:
    .byte text
    .res 40-(*-begin),32
.endmacro
template:
    row "6502PLUS4  STRESS512       RUNNING"
    row "RAM1571 + CACHE   1596 PAGES PER ROUND"
    row "RANGE   XOR   BANKS     FIRST ERROR"
    row "              0123456   BNADDR E EX RD"
    row "70-77   00"
    row "78-7F   00"
    row "30-37   00"
    row "78-7F   FF"
    row "70-77   FF"
    row "30-37   FF"
    row ""
    row ". PASS   H HOME CHANGED   D BAD DATA"
    row "W WRITING   R READING"
    row "BANK 7 IS HOME.  BANKS 0-5 HOLD 1366"
    row "DISK PAGES AND 2 CACHE PAGES. BANK 6"
    row "HOLDS THE REMAINING 228 CACHE PAGES."
    row ""
    row "HOME VS FF AT 9100  (73 = SAME HOME)"
    row "77/FF     7F/FF     37/FF"
    row ""
    row ""
    row "WAIT FOR DONE. POWER OFF AFTER TEST."
    .res 1024-22*40,32

.segment "TEST"
start:
    lda #$ff
    sta $ff3f
    lda #0
    sta $ff15
    sta $ff19
    sta mask
    sta trial
    LoadW line, screen+160
round:
    ldx trial
    lda bases,x
    sta base
    ora #7
    sta home
    sta HANNES_REG
    ; A late or mirrored write can clobber the same address at home.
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
    LoadW r4, buffer
    LoadB phase, writeGate-readGate
copyGate:
    ldx #0
    ldy phase
:   lda readGate,y
    sta $0100,x
    iny
    inx
    cpx #gateSize
    bne :-
    ; Patch the immediate selector in the actual GEOS page mover.
    ldx #0
    lda phase
    beq :+
    ldx #2
:   lda home
    sta $0109,x
    lda base
    sta bank
nextBank:
    sec
    lda bank
    sbc base
    adc #13
    sta pos
    tay
    lda phase
    beq :+
    lda #23                 ; W
    bne show
:   lda #18                 ; R
show:
    sta (line),y
    LoadB page, $10
nextPage:
    lda phase
    beq read
    ldy #0
:   jsr expected
    sta buffer,y
    iny
    bne :-
    lda bank
    sta $0103
    lda page
    sta $0109
    jsr $0100
    jmp advance
read:
    lda bank
    sta $0101
    lda page
    sta $0107
    sta guardRead+2
    ldy #0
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
    inc page
    lda page
    cmp #$f4
    bne nextPage
    ldy pos
    lda #'.'
    sta (line),y
    jmp advanceBank
homeError:
    sta want
    lda page
    sta actual+2
actual:
    lda $1000,y
    ldx #8
    bne failed
dataError:
    sta want
    lda buffer,y
    ldx #4
failed:
    sta got
    tya
    pha
    ldy pos
    txa
    sta (line),y
    ldy #31
    lda (line),y
    cmp #32
    bne discard
    txa
    sta (line),y
    ldy #24
    lda bank
    jsr hex
    lda page
    jsr hex
    pla
    jsr hex
    ldy #33
    lda want
    jsr hex
    iny
    lda got
    jsr hex
    jmp advanceBank
discard:
    pla
advanceBank:
    inc bank
    lda bank
    cmp home
    beq :+
    jmp nextBank
:   lda phase
    beq nextRound
    LoadB phase, 0
    jmp copyGate
nextRound:
    clc
    lda line
    adc #40
    sta line
    bcc :+
    inc line+1
:   inc trial
    lda trial
    cmp #3
    bne :+
    LoadB mask, $ff
:   lda trial
    cmp #6
    beq pairs
    jmp round

; Compare the selected home against the reset mapping in both write orders.
pairs:
    ldx #0
    ldy #0
:   lda bases,x
    ora #7
    sta HANNES_REG
    lda #'3'
    sta $9100
    lda #$ff
    sta HANNES_REG
    lda #'7'
    sta $9100
    lda bases,x
    ora #7
    sta HANNES_REG
    lda $9100
    sta screen+19*40,y
    lda #'3'
    sta $9100
    lda #$ff
    sta HANNES_REG
    lda $9100
    sta screen+19*40+1,y
    tya
    clc
    adc #10
    tay
    inx
    cpx #3
    bne :-
    ldx #6
:   lda done,x
    sta screen+27,x
    dex
    bpl :-
finished:
    jmp finished

expected:
    tya
    lsr
    tya
    bcs :+
    eor page
    jmp invert
:   eor bank
invert:
    eor mask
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
    sbc #9
    bcs :++
:   adc #48
:   sta (line),y
    iny
    rts
.include "../hannes/ram-gates.inc"
.segment "SITES"
bases: .byte $70,$78,$30,$78,$70,$30
done: .byte "DONE   "
