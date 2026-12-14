; IEC and TDISK return their boot-time bank in the low nibble. The server requests
; invalidation after M-E, a write or a sensor transition.
.scope Cache
control = HANNES_FIRST+2
bridge = $0110
.segment "SHADOW"
dispatch:
    ; The selector operand in the temporary trampoline is dead after JSR.
    sta $0101
    ldx #0
:   lda bridge,x
    pha
    lda template,x
    sta bridge,x
    inx
    cpx #size
    bne :-
    lda $0101
    jsr bridge
    ldx #size
:   pla
    dex
    sta bridge,x
    bne :-
    rts
template:
    ldx #control
    stx HANNES_REG
    sta $ff3f
    jsr route
    ldx #HANNES_HOME
    stx HANNES_REG
    sta $ff3e
    rts
move:
    ldy #0
loop:
    ldx #HANNES_HOME
    stx HANNES_REG
    lda (r4),y
bank:
    ldx #0
    stx HANNES_REG
access:
    sta $1000,y
    ldx #HANNES_HOME
    stx HANNES_REG
    sta (r4),y
    iny
    bne loop
    ldx #control
    stx HANNES_REG
    rts
size = *-template
movePage = bridge+move-template
dataBank = bridge+bank-template+1
operation = bridge+access-template
dataPage = operation+2

.segment "CACHECODE"
; Executes in expansion RAM, retaining all GEOS zero-page registers.
; Each selected bank has the same code at $F400. Switch in place.
; A fill immediately follows the last miss with interrupts masked.
last = $fb00
route:
    cmp #SHADOW_FILL
    beq reuse
    sta last
reuse:
    ldx last
    pha
    txa
    and #$0f
    cmp #$0f
    bne :+
    pla
    ldy #0
    rts
:   ora #$70
    sta HANNES_REG
    sta lruBank+1
    pla
    and #$f0
lookup:
    cmp #SHADOW_FILL
    beq fill
    cmp #SHADOW_RESET
    bne search
    ldx #0
:   lda #0
    sta valid,x
    sta valid+144,x
    txa
    sta recent,x
    inx
    bne :-
search:
    cpy #15
    bne :+
    jmp direct
:
    ldx #0
:   ldy recent,x
    lda tracks,y
    cmp r1L
    bne next
    lda sectors,y
    cmp r1H
    beq promote
next:
    inx
    cpx #224
    bne :-
miss:
    ldy #0
    rts
fill:
    cpy #15
    beq directFill
    ldx #223
    ldy recent,x
    lda r1L
    sta tracks,y
    lda r1H
    sta sectors,y
    lda #$99                ; STA abs,Y
    bne select
promote:
    lda #$b9                ; LDA abs,Y
select:
    sta operation
    cpx #0
    beq top
:   lda recent-1,x
    sta recent,x
    dex
    bne :-
top:
    sty recent
lruBank:
    lda #HANNES_FIRST+1
    sta dataBank
    tya
    clc
    adc #$10
transfer:
    sta dataPage
    jsr movePage
    ldy #1
    lda operation
    cmp #$b9
    beq :+
    dey
:   rts

directFill:
    ldy bitIndex
getValid:
    lda valid,y
    ora bitMask
writeValid:
    sta valid,y
    lda #$99
    bne directCopy
direct:
    ; Five bitmap bytes per track, 224 data pages per bank.
    lda r1L
    sec
    sbc #1
    sta low
    ldx #0
    stx high
    asl
    asl
    rol high
    clc
    adc low
    bcc :+
    inc high
:
    sta low
    lda r1H
    and #7
    tax
    lda masks,x
    sta bitMask
    lda r1H
    lsr
    lsr
    lsr
    clc
    adc low
    bcc :+
    inc high
:   ldy high
    sta bitIndex
    tya
    ora #>valid
    sta readValid+2
    sta writeValid+2
    sta getValid+2
    ldy bitIndex
readValid:
    lda valid,y
    and bitMask
    beq missDirect
    lda #$b9
directCopy:
    sta operation
    ; Divide (track-1)*40 + sector by 224 through repeated addition.
    ldx #$70
    lda r1H
    ldy r1L
:   dey
    beq mapped
    clc
    adc #40
    bcs wrap
    cmp #224
    bcc :-
wrap:
    inx
    clc
    adc #32
    jmp :-
mapped:
    stx dataBank
    clc
    adc #$10
    jmp transfer
missDirect:
    ldy #0
    rts
masks: .byte 1,2,4,8,16,32,64,128
bitIndex: .byte 0
bitMask: .byte 0
low: .byte 0
high: .byte 0
tracks = $f800
sectors = $f900
recent = $fa00
valid = $f800
    .export movePage, dataPage, dataBank, operation
.endscope
