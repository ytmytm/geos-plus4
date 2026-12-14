; GEOS 1 MHz pair encoding from Drv_SendByte and Drv_RecvByte.
; The drive inputs invert the two IEC lines. Ignore VIA output bits.
; DOUBLE_CLOCK keeps the same IEC sampling intervals at 2 MHz.
upper:
    .byte $00,$80,$20,$a0,$40,$c0,$60,$e0
    .byte $10,$90,$30,$b0,$50,$d0,$70,$f0
nibbles:
    .byte $0f,$07,$0d,$05,$0b,$03,$09,$01
    .byte $0e,$06,$0c,$04,$0a,$02,$08,$00
    .assert >nibbles = >(*-1), lderror, "constant nibble timing"
sendOne:
    jsr sendByte
busy:
    ldx #2
    stx via
    rts
sendByte:
    tax
    lsr
    lsr
    lsr
    lsr
    sta pairHigh
    txa
    and #15
    tax
    lda #4
    sta via
waitTrigger:
    bit via
    beq waitTrigger
    .assert >waitTrigger = >*, lderror, "seven-cycle CLK poll"
    bit via
    nop
    nop
    nop
.ifdef DOUBLE_CLOCK
    jsr delay20
.endif
    stx via
.ifdef DOUBLE_CLOCK
    jsr delay12
.endif
    txa
    asl
    and #15
    sta via
    ldx pairHigh
    lda nibbles,x
.ifdef DOUBLE_CLOCK
    jsr delay12
.else
    nop
.endif
    sta via
    nop
    asl
    and #15
    nop
.ifdef DOUBLE_CLOCK
    jsr delay12
.endif
    sta via
.ifdef DOUBLE_CLOCK
    ; Keep the fourth pair stable until the host has sampled it.
delay20:
    nop
    nop
delay16:
    nop
delay14:
    nop
delay12:
.endif
    rts

Drv_RecvWord:
    ldy #0
    sty dest+1
    lda #>buffer
    sta dest+2
    jsr recv
    lda #<cmd
    sta dest+1
    lda #>cmd
    sta dest+2
    rts
waitClock:
    lda #4
:   bit via
    bne :-
    rts
recv:
    jsr waitClock
    lda #0
    sta via
nextByte:
    lda #4
waitPair:
    bit via
    beq waitPair
    .assert >waitPair = >*, lderror, "seven-cycle CLK poll"
    nop
    nop
    nop
.ifdef DOUBLE_CLOCK
    jsr delay16
.endif
    lda via
    asl
    nop
    nop
    nop
    nop
.ifdef DOUBLE_CLOCK
    jsr delay14
.endif
    ora via
    and #15
    tax
    nop
    nop
    nop
.ifdef DOUBLE_CLOCK
    jsr delay14
.endif
    lda via
    asl
    pha
    lda $70
    pla
.ifdef DOUBLE_CLOCK
    jsr delay16
.endif
    ora via
    and #15
    ora upper,x
    dey
    bne dest
    ldx #2
    stx via
dest:
    sta cmd,y
    cpy #0
    beq done
    jsr waitClock
    jmp nextByte
done:
    rts
