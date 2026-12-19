; Destructive cold-start bank test. No calls to BASIC or KERNAL after SYS.
.setcpu "6502"
.include "../hannes/hannes.inc"
.import __TEST_LOAD__
.export finished, windowEnd, repetitions
screen = $0c00
line = $e0
base = $e2
direction = $e3
index = $e4
key = $e5
page = $e6
group = $e7
sample = $e8
tries = $e9
left = $ea
right = $eb
addr = $ec
raw = $ee
phase = $ef
expected = $f0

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
    row "HACK37   6502PLUS4       RUNNING"
    row "FULL   RANGE       UP        DOWN"
    row "78-7F  1000-FCFF"
    row "NO 7B  1000-FCFF"
    row "70-77  1000-FCFF"
    row "F8-FF  4000-FCFF"
    row "DIGIT = SOURCE BANK   ? = BAD DATA"
    row "PAIR  ADDR   UP   DOWN   FIRST BAD HEX"
    row "7B/7F 1000"
    row "7B/7F 9100"
    row "7B/FF 9100"
    row "73/77 9100"
    row "FB/FF 9100"
    row "7B/7F 1000 S"
    row "7B/7F 9100 S"
    row "7B/7F 1000 Q"
    row "7B/7F 9100 Q"
    row "S SINGLE CLOCK   Q NO ADDED WAIT"
    row "UP/DOWN    FULL SIGNATURES"
    row "512K       01234567  01234567"
    row "HACK37     01274567  01234563"
    row "256K       45674567  01230123"
    row "PAIR 37/37 SEPARATE   77/33 SHARED"
    row "BAD DATA    BANK ADDR EXPECT READ"
    row ""
    .res 24,32

.segment "TEST"
start:
    lda #$ff
    sta HANNES_REG
    sta $ff3f
    lda #0
    sta $ff15
    sta $ff19
    sta group
    lda #<(screen+80)
    sta line
    lda #>(screen+80)
    sta line+1
nextGroup:
    ldx group
    lda bases,x
    sta base
    lda #0
    sta direction
sweep:
    lda #0
    sta phase
scan:
    lda #0
    sta index
nextBank:
    lda index
    eor direction
    tax
    cpx #3
    bne useBank
    lda group
    cmp #1
    bne useBank
    lda #'-'
    jmp report
useBank:
    txa
    ora base
    sta HANNES_REG
    jsr settle
    lda #$10
    bit base
    bpl :+
    lda #$40
:   sta page
    lda phase
    bne readBank
    jsr signature
    sta key
writePage:
    lda page
    sta store+2
    ldy #0
    lda key
store:
    sta $1000,y
    iny
    beq wrotePage
    tya
    eor page
    eor key
    jmp store
wrotePage:
    inc page
    lda page
    cmp windowEnd
    bne writePage
    jmp advance

; Infer the last writer from byte zero, then require its entire pattern.
readBank:
    lda page
    sta first+2
first:
    lda $1000
    sta raw
    ldx #7
:   jsr signature
    cmp raw
    beq identified
    dex
    bpl :-
    ldy #0
    jmp bad
identified:
    sta key
readPage:
    lda page
    sta fetch+2
    ldy #0
    lda key
compare:
    sta expected
fetch:
    lda $1000,y
    cmp expected
    bne mismatch
    iny
    beq readDone
    tya
    eor page
    eor key
    jmp compare
readDone:
    inc page
    lda page
    cmp windowEnd
    bne readPage
    txa
    ora #$30
    bne report
mismatch:
    sta raw                 ; keep the failing sample even on an unstable bus
bad:
    lda screen+24*40+12
    cmp #32
    bne invalid
    lda line
    pha
    lda line+1
    pha
    lda #<(screen+24*40)
    sta line
    lda #>(screen+24*40)
    sta line+1
    sty sample
    lda index
    eor direction
    tax
    ora base
    ldy #12
    jsr hex
    ldy #17
    lda page
    jsr hex
    lda sample
    jsr hex
    ldy #22
    jsr signature
    ldx sample
    beq :+
    eor page
    eor sample
:   jsr hex
    ldy #29
    lda raw
    jsr hex
    pla
    sta line+1
    pla
    sta line
invalid:
    lda #'?'
report:
    pha
    lda index
    eor direction
    clc
    adc #19
    ldx direction
    beq :+
    adc #10
:   tay
    pla
    sta (line),y
advance:
    inc index
    lda index
    cmp #8
    beq :+
    jmp nextBank
:   inc phase
    lda phase
    cmp #2
    beq :+
    jmp scan
:   lda direction
    bne groupDone
    lda #7
    sta direction
    jmp sweep
groupDone:
    jsr nextLine
    inc group
    lda group
    cmp #4
    beq :+
    jmp nextGroup
:   jsr nextLine
    jsr nextLine
    lda $ff13
    pha
    lda #0
    sta group

; Store ASCII '3' and '7' in both orders. Always read left then right.
pair:
    ldx group
    lda bankA,x
    sta left
    lda bankB,x
    sta right
    lda addresses,x
    sta addr+1
    lda #0
    sta addr
    cpx #5
    bne :+
    lda $ff13
    ora #2
    sta $ff13
:   cpx #7
    bne :+
    pla
    pha
    sta $ff13
    lda #$60                ; RTS immediately after STX
    sta pause
:   lda #0
    sta direction
order:
repetitions:
    lda #32
    sta tries
repeatPair:
    lda direction
    bne reverse
    jsr writeA
    jsr writeB
    jmp samplePair
reverse:
    jsr writeB
    jsr writeA
samplePair:
    ldx left
    jsr select
    ldy #0
    lda (addr),y
    ldy direction
    jsr record
    ldx right
    jsr select
    ldy #0
    lda (addr),y
    ldy direction
    iny
    jsr record
    dec tries
    bne repeatPair
    lda direction
    bne pairDone
    lda #5
    sta direction
    bne order
pairDone:
    jsr nextLine
    inc group
    lda group
    cmp #9
    bne pair
    pla
    sta $ff13
    lda #$ff
    sta HANNES_REG
    jsr settle
    sta $ff3e
    ldx #6
:   lda done,x
    sta screen+25,x
    dex
    bpl :-
finished:
    jmp finished

writeA:
    ldx left
    jsr select
    lda #'3'
    bne write
writeB:
    ldx right
    jsr select
    lda #'7'
write:
    ldy #0
    sta (addr),y
    rts
select:
    stx HANNES_REG
pause:
    nop
settle:
    ldy #0
:   dey
    bne :-
    rts
record:
    sta raw
    tya
    clc
    adc #13
    tay
    lda raw
    cmp #'3'
    beq valid
    cmp #'7'
    bne unstable
valid:
    lda (line),y
    cmp #32
    beq save
    cmp raw
    beq return
unstable:
    lda #'?'
    sta (line),y
    ldy #25
    lda (line),y
    cmp #32
    bne return
    lda raw
    jmp hex
save:
    lda raw
    sta (line),y
return:
    rts

signature:
    lda direction
    beq :+
    lda tags,x
    eor #$ff
    rts
:   lda tags,x
    rts
nextLine:
    clc
    lda line
    adc #40
    sta line
    bcc :+
    inc line+1
:   rts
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

.segment "SITES"
windowEnd: .byte $fd
bases: .byte $78,$78,$70,$f8
tags: .byte $12,$24,$48,$81,$1e,$2d,$4b,$87
bankA: .byte $7b,$7b,$7b,$73,$fb,$7b,$7b,$7b,$7b
bankB: .byte $7f,$7f,$ff,$77,$ff,$7f,$7f,$7f,$7f
addresses: .byte $10,$91,$91,$91,$91,$10,$91,$10,$91
done: .byte "DONE   "
