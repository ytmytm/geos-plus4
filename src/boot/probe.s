; Run at $0A00 before decompression with the system KERNAL visible. Mirror the
; $EDA9 parallel check before opening channel 15, avoiding IEC fallback.
; X is the physical port offset, Y the matching KERNAL unit.
.export probe
probe:
    sty unit+1
    lda #$55
    sta $fec0,x
    cmp $fec0,x
    bne absent
    ldy #0
    sty rounds
waitReady:
    lda $fec1,x
    and #2
    beq online
    dey
    bne waitReady
    dec rounds
    bne waitReady
    beq absent
rounds: .byte 0
online:
    jsr readStatus             ; A=0, no command on first open
    lda $0800
    cmp #'0'
    bne identify
    cmp $0801
    bne absent
    lda #2                  ; Pi1551 starts with 00. UI would eject Arduino media.
    jsr readStatus
identify:
    lda $0800
    cmp #'7'
    bne absent
    lda $0801
    cmp #'3'
    bne absent
    ldx #dosEnd-dos-1
:   lda $0800,x
    cmp dos,x
    bne trySD
    dex
    bpl :-
    lda #PROFILE_1551
    rts
dos: .byte "73,CBM DOS V2.6 TDISK,00,00",0
dosEnd:
trySD:
    ldx #2
scan:
    ldy #0
:   lda $0800,x
    beq absent
    cmp signature,y
    bne nextByte
    inx
    iny
    cpy #7
    bne :-
    lda #PROFILE_SD
    rts
absent:
    lda #0
    rts
nextByte:
    inx
    bne scan
    rts
signature: .byte "TCBM2SD"
query: .byte "U9"

readStatus:
    ldx #<query
    ldy #>query
openStatus:
    jsr $ffbd
    lda #15
unit:
    ldx #8
    ldy #15
    jsr $ffba
    jsr $ffc0
    bcs invalid
    ldx #15
    jsr $ffc6
    bcs invalid
    ldy #0
read:
    jsr $ffcf
    cmp #13
    beq finish
    sta $0800,y
    iny
    cpy #64
    beq invalid
    jsr $ffb7
    beq read
invalid:
    ldy #0
finish:
    lda #0
    sta $0800,y
    jsr $ffcc
    lda #15
    jmp $ffc3
