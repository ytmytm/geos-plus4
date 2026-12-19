; Run after the full transfer test, even on failure. Its first page is now
; disposable and doubles as an unbanked transfer buffer for the LOW rows.
.assert start = $0200, lderror, "common buffer"
rowPtr = $e0
labelPtr = $e2
testMode = $e4
column = $e5
flags = $e6
trials = $e7
homeBank = $e8
delayOut = $e9
delayHome = $ea
slow = $eb
screenOn = $ec
border = $ed

.export matrix, nextMode, modes, cellResult, flags, labelPtr
matrix:
    lda $ff19
    sta border
    lda $ff13
    sta slow
    lda $ff06
    sta screenOn
    LoadW rowPtr, display+5*40
    LoadW labelPtr, modes
    ; Write in ascending order so an alias exposes the last marker.
    ldy #0
:   tya
    ora #$78
    tax
    jsr selectSettled
    tya
    ora #$30
    sta $1000
    sta $9100
    iny
    cpy #8
    bne :-
    ldy #0
:   tya
    ora #$78
    tax
    jsr selectSettled
    lda $1000
    sta display+40+32,y
    lda $9100
    sta display+80+32,y
    iny
    cpy #8
    bne :-
    ldx #HANNES_HOME
    jsr selectSettled
    ldx #4
:   lda firstAddr,x
    sta display+40+26,x
    lda secondAddr,x
    sta display+80+26,x
    dex
    bpl :-
nextMode:
    ldy #8
:   lda (labelPtr),y
    sta (rowPtr),y
    dey
    bpl :-
    ldy #9
    lda (labelPtr),y
    sta testMode
    iny
    lda (labelPtr),y
    sta homeBank
    lda testMode
    and #2
    ora slow
    sta $ff13
    lda testMode
    and #$10
    eor #$ff
    and screenOn
    sta $ff06
    lda testMode
    and #4
    beq :+
    lda #>start
    bne setBuffer
:   lda #>buffer
setBuffer:
    sta r4H
    iny
    lda (labelPtr),y
    sta delayOut
    iny
    lda (labelPtr),y
    sta delayHome
    lda testMode
    and #$40
    ora #$3c
    sta selector
    LoadB column, 13
bankLoop:
    ldx #0
pageLoop:
    txa
    pha
    lda pages,x
    sta pageHi
    LoadB flags, 0
    ldy #4
    lda delayOut
    bpl :+
    ldy #1                  ; LONG already takes millions of cycles
:   sty trials
:   jsr measure
    dec trials
    bne :-
cellResult:
    ldx flags
    beq :+
    LoadB border, $42
:   lda symbols,x
    ldy column
    sta (rowPtr),y
    inc column
    pla
    tax
    inx
    cpx #4
    bne pageLoop
    lda column
    clc
    adc #4
    sta column
    inc selector
    lda selector
    and #3
    cmp #3
    bne bankLoop
    clc
    lda rowPtr
    adc #40
    sta rowPtr
    bcc :+
    inc rowPtr+1
:   clc
    lda labelPtr
    adc #13
    sta labelPtr
    bcc :+
    inc labelPtr+1
:   ldy #0
    lda (labelPtr),y
    beq complete
    jmp nextMode
complete:
    lda slow
    sta $ff13
    lda screenOn
    sta $ff06
    lda border
    sta $ff19
    ldx #3
:   lda doneText,x
    sta display+80+16,x
    dex
    bpl :-
.export finished
finished:
    jmp finished

measure:
    ; Verify writes after settling, then seed an independent read pattern.
    lda pageHi
    sta clearPage+2
    sta guard+2
    sta homeFill+2
    sta verify+2
    sta seed+2
    sta bulkWrite+2
    sta bulkRead+2
    ldy #0
    ldx selector
    jsr selectSettled
    lda #$aa
clearPage:
    sta $1000,y
    iny
    bne clearPage
    ldx homeBank
    jsr selectSettled
:   tya
    sta (r4),y
    lda #$a5
homeFill:
    sta $1000,y
    iny
    bne :-
    lda testMode
    and #8
    bne bulk
    ldx #2
    jsr byteLoop
    jmp checkWrite
bulk:
    ldx selector
    jsr selectSettled
:   lda $0200,y
bulkWrite:
    sta $1000,y
    iny
    bne :-
checkWrite:
    ldx homeBank
    jsr selectSettled
:   lda #$a5
guard:
    cmp $1000,y
    beq :+
    lda flags
    ora #1
    sta flags
:   lda #0
    sta (r4),y
    iny
    bne :--
    ldx selector
    jsr selectSettled
:   tya
verify:
    cmp $1000,y
    beq :+
    lda flags
    ora #2
    sta flags
:   tya
    eor #$ff                ; independent pattern for the read test
seed:
    sta $1000,y
    iny
    bne :--
    lda testMode
    and #8
    bne bulkRead
    ldx homeBank
    jsr selectSettled
    ldx #0
    jsr byteLoop
    jmp checkRead
bulkRead:
    lda $1000,y
    sta $0200,y
    iny
    bne bulkRead
checkRead:
    ldx homeBank
    jsr selectSettled
:   tya
    eor #$ff
    cmp (r4),y
    beq :+
    lda flags
    ora #4
    sta flags
:   iny
    bne :--
    rts

; Reassemble the two gate loops at $0100 with optional waits after STX.
; X = 2 for write, 0 for read. Both have an 18-byte loop before LDX/RTS.
byteLoop:
    lda selector
    sta readGate+1
    sta writeGate+3
    lda pageHi
    sta readGate+7
    sta writeGate+9
    lda homeBank
    sta readGate+9
    sta writeGate+11
    txa
    clc
    adc #5
    sta afterSelect+1
    adc #8
    sta afterHome+1
    ldy #0
    cpx #0
    beq :+
    ldy #writeGate-readGate
:   sty source+1
    ldx #0
    ldy #0
copyLoop:
    tya
    clc
source:
    adc #0
    sty index+1
    tay
    lda readGate,y
    sta $0100,x
    inx
index:
    ldy #0
    iny
afterSelect:
    cpy #5
    bne :+
    lda delayOut
    jsr appendWait
:
afterHome:
    cpy #13
    bne :+
    lda delayHome
    jsr appendWait
:   cpy #17
    bne copyLoop
    txa
    eor #$ff
    sta $0100,x
    lda #$60
    sta $0101,x
    ldy #0
    jmp $0100
appendWait:
    cmp #0
    beq skip
    cmp #5
    bcs longWait
:   pha
    lda #$ea
    sta $0100,x
    inx
    pla
    sec
    sbc #1
    bne :-
skip:
    rts
longWait:
    sta ticks+1
    lda #$20
    sta $0100,x
    lda #<wait
    sta $0101,x
    lda #>wait
    sta $0102,x
    inx
    inx
    inx
    rts
selectSettled:
    stx HANNES_REG
    ldx #0
    beq spin
wait:
ticks:
    ldx #0
spin:
    dex
    bne spin
    rts

pages: .byte $10,$40,$91,$f3
.segment "SITES"
.repeat 26, i
    .charmap $41+i,1+i
.endrepeat
symbols: .byte ".HW3R567"
doneText: .byte "DONE"
firstAddr: .byte "1000:"
secondAddr: .byte "9100:"
.segment "CODE"
heading:
    .byte "BANK         XC      XD      XE"
    .res 40-(*-heading),32
    .byte "HOME MODE    149F    149F    149F"
    .res 80-(*-heading),32
legend:
    .byte "1=1000 4=4000 9=9100 F=F300"
    .res 40-(*-legend),32
    .byte ". OK   H HOME 1   W WRITE 2   R READ 4"
    .res 80-(*-legend),32
.segment "SITES"
modes:
    ; Nine screen codes, options, home selector, outbound and return waits.
    ; $40 selects $7C..$7E. Bits 1..4 request slow clock, common buffer,
    ; page transfer and screen blanking. Waits 1..4 count NOPs.
    .byte "FF 3C-3E ",$00,$ff,0,0
    .byte "3F 3C-3E ",$00,$3f,0,0
    .byte "7F 3C-3E ",$00,$7f,0,0
    .byte "FF 7C-7E ",$40,$ff,0,0
    .byte "3F 7C-7E ",$40,$3f,0,0
    .byte "7F 7C-7E ",$40,$7f,0,0
    .byte "7F SLOW  ",$42,$7f,0,0
    .byte "7F LOW   ",$44,$7f,0,0
    .byte "7F BLANK ",$50,$7f,0,0
    .byte "7F +2    ",$40,$7f,1,1
    .byte "7F +8    ",$40,$7f,4,4
    .byte "7F OUT   ",$40,$7f,24,0
    .byte "7F HOME  ",$40,$7f,0,24
    .byte "7F WAIT  ",$40,$7f,24,24
    .byte "7F LONG  ",$40,$7f,255,255
    .byte "7F PAGE  ",$4c,$7f,0,0
    .byte "7F 3PAGE ",$0c,$7f,0,0
    .byte "FF 7PAGE ",$4c,$ff,0,0
    .byte 0
