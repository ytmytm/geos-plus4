; Shared IEC two-wire handshake from the Plus/4 GEOS 1541 server.
turnaround:
    ldx #64
:   dex
    bne :-
    rts

; One wire per bit value, acknowledge on the opposite wire. The VIA
; inverts the inputs. No fixed sampling interval across TED DMA.
sendByte:
    sta $73
    ldx #8
nextBit:
    lsr $73
    bcc zero
    lda #2
    sta via
    lda #4
:   bit via
    beq :-
    bne release
zero:
    lda #8
    sta via
    lda #1
:   bit via
    beq :-
release:
    lda #0
    sta via
:   lda via
    and #5
    bne :-
    dex
    bne nextBit
    rts

recvByte:
    ldx #8
nextInput:
    lda via
    and #5
    beq nextInput
    lsr
    ror $73
    cmp #2
    bcs ackZero
    lda #8
    sta via
    lda #1
:   bit via
    bne :-
    beq received
ackZero:
    lda #2
    sta via
    lda #4
:   bit via
    bne :-
received:
    lda #0
    sta via
    dex
    bne nextInput
    lda $73
    rts

Drv_RecvWord:
    ldy #0
:   jsr recvByte
    sta buffer,y
    iny
    bne :-
    rts
