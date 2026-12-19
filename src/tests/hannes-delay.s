; Standalone destructive test. Run after a cold reset, never inside GEOS.
; The BASIC line loads at $1001. Everything below $1000 stays in home RAM.
.setcpu "6502"
.include "../hannes/hannes.inc"
.import __TEST_LOAD__
.segment "SITES"
sites:
screen = $0c00
counter = $fa
waitCount = $fb
errors = $fc
repeats = $fd
dest = $fe

.code
    .word $1001
    .word endline,10
    .byte $9e,"4109",0
endline: .word 0
    .assert * = $100d, lderror, "SYS entry"
    sei
    cld
    ldx #0
:   .repeat 4, i
        lda __TEST_LOAD__+i*256,x
        sta start+i*256,x
        lda #$20
        sta screen+i*256,x
        lda #$71
        sta $0800+i*256,x
    .endrepeat
    inx
    bne :-
    jmp start

.segment "TEST"
start:
    lda #HANNES_HOME
    sta HANNES_REG
    sta $ff3f
    lda #0
    sta counter
    sta $ff15
    sta $ff19
    jsr settle
    ldx #0
:   lda text,x
    sta screen,x
    inx
    cpx #textEnd-text
    bne :-
    lda #<(screen+4*40)
    sta dest
    lda #>(screen+4*40)
    sta dest+1
    jsr table
    ; Repeat at the lower edge of the GEOS window.
    ldx #sitesEnd-sites-1
:   ldy sites,x
    lda #$10
    sta access,y
    dex
    bpl :-
    ldx #lowerEnd-lower-1
:   lda lower,x
    sta screen+13*40,x
    dex
    bpl :-
    lda #<(screen+14*40)
    sta dest
    lda #>(screen+14*40)
    sta dest+1
    jsr table
    lda #$ff
    sta HANNES_REG
    sta $ff3e
    ldx #0
:   lda done,x
    sta screen+24*40,x
    inx
    cpx #doneEnd-done
    bne :-
.export finished
finished:
    jmp finished

; All ordinary accesses use a long settling time. Only the three explicitly
; timed sites vary. DEC on a zero byte takes 256 iterations, as in siz's test.
settle:
:   dec counter
    bne :-
    rts
nextRow:
    clc
    lda dest
    adc #40
    sta dest
    bcc :+
    inc dest+1
:   rts

table:
    ldy #0
:   lda caption,y
    sta (dest),y
    iny
    cpy #captionEnd-caption
    bne :-
    jsr nextRow
    jsr seed
    ldx #$38
:   stx HANNES_REG
    jsr settle
    jsr readMarker
    cmp #'0'
    bcc invalid
    cmp #'8'
    bcc valid
invalid:
    lda #'?'
valid:
    jsr put
    inx
    cpx #$40
    bne :-
    jsr nextRow
    lda #0
    sta row
newDelay:
    ldx row
    lda counts,x
    sta waitCount
    txa
    asl
    asl
    tax
    ldy #0
:   lda labels,x
    sta (dest),y
    inx
    iny
    cpy #4
    bne :-
    jsr seed
    ldx #$38
test:
    stx HANNES_REG
    jsr settleLong
    jsr readMarker
    cmp markers-$38,x
    beq present
    lda #'-'
    bne result
present:
    lda #0
    sta errors
    lda #8
    sta repeats
again:
    lda #$ff
    sta HANNES_REG
    jsr settle
    ldy #0
    lda row
    bne delayed
    jsr immediate
    jmp checked
delayed:
    jsr timed
checked:
    dec repeats
    bne again
    ldy errors
    lda symbols,y
result:
    jsr put
    inx
    cpx #$40
    bne test
    jsr nextRow
    inc row
    lda row
    cmp #countsEnd-counts
    bne newDelay
    rts

put:
    pha
    txa
    and #7
    asl
    asl
    clc
    adc #7
    tay
    pla
    sta (dest),y
    rts

.macro delay enabled
    .if enabled
        .local spin
spin:   dec counter
        bne spin
    .endif
.endmacro

; Keep the indexed access immediately after STX, just like ram-gates.inc.
.macro exercise enabled
    .local rd, wr, home, check, restore
    .local okRead, okWrite, okHome
    lda waitCount
    sta counter
    stx HANNES_REG
    delay enabled
rd: lda $9100,y
    cmp markers-$38,x
    beq okRead
    lda errors
    ora #1
    sta errors
okRead:
    jsr settleLong
    lda waitCount
    sta counter
    lda #$ff
    sta HANNES_REG
    delay enabled
home:
    lda $9100,y
    cmp #'7'
    beq okHome
    lda errors
    ora #4
    sta errors
okHome:
    jsr settleLong
    lda waitCount
    sta counter
    lda #$aa
    stx HANNES_REG
    delay enabled
wr: sta $9100,y
    jsr settleLong
check:
    lda $9100,y
    cmp #$aa
    beq okWrite
    lda errors
    ora #2
    sta errors
okWrite:
    lda markers-$38,x
restore:
    sta $9100,y
    lda #$ff
    sta HANNES_REG
    jsr settleLong
    lda #'7'
    jsr writeMarker
    rts
    .pushseg
    .segment "SITES"
    .byte rd+2-access,wr+2-access,check+2-access,restore+2-access,home+2-access
    .popseg
.endmacro

settleLong:
    lda #0
    sta counter
    jmp settle
access:
immediate:
    exercise 0
timed:
    exercise 1
seed:
    ldx #$38
:   stx HANNES_REG
    jsr settleLong
    lda markers-$38,x
    jsr writeMarker
    inx
    cpx #$40
    bne :-
    rts
writeMarker:
    sta $9100
    rts
readMarker:
    lda $9100
    rts
.segment "SITES"
    .byte writeMarker+2-access,readMarker+2-access
sitesEnd:
.segment "TEST"
row: .byte 0
counts: .byte 0,1,4,16,64,0
countsEnd:
labels: .byte "   0","   7","  31"," 127"," 511","2047"
markers: .byte "01234567"
.repeat 26, i
    .charmap $41+i,1+i
.endrepeat
symbols: .byte ".RW3H567"
caption: .byte "WAIT   38  39  3A  3B  3C  3D  3E  3F"
captionEnd:
text: .byte "6502PLUS4  HANNES  /  WAIT IN CPU CYCLES"
    .byte ". OK   R READ   W WRITE   H HOME"
    .res 80-(*-text),32
    .byte "3 RW   5 RH   6 WH   7 RWH"
    .res 120-(*-text),32
    .byte "$9100  RAM1541 BAM"
textEnd:
lower: .byte "$1000  WINDOW START"
lowerEnd:
done: .byte "DONE - RESET"
doneEnd:
