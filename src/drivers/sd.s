; Install a bounded first-ACK wait in the otherwise unchanged U0 overlay.
.setcpu "6502"
.include "../include/geos.inc"
.ifdef PORT9
.define BASE_IMAGE "build/tcbm2sd-9.bin"
.else
.define BASE_IMAGE "build/tcbm2sd.bin"
.endif
.segment "LOADADDR"
    .word DISK_BASE
.code
    .incbin BASE_IMAGE, 2, $27d
    jmp firstRead
    .incbin BASE_IMAGE, 2+$280, $2e2-$280
    lda #$40
    ldy #0
    jmp firstWrite
    .incbin BASE_IMAGE, 2+$2e9, $57a-$2e9

; An empty browser accepts the command bytes but never starts the data phase.
; Carry selects where to resume after ACK. The poll leaves carry intact.
firstWrite:
    .incbin BASE_IMAGE, 2+$2e4, 3  ; original STA port C, DAV high
    jsr $90a1
    lda (r4),y
    sta $fec0,x
    lda #0
    sec
    bcs lowerDAV
firstRead:
    clc
    jsr $90a1               ; GetTCBMPortOffs, A=0, X=$30 or $00
lowerDAV:
    sta $fec2,x             ; DAV low
    tay
    sty rounds
poll:
    lda $fec2,x
    bpl received
    dey
    bne poll
    dec rounds
    bne poll
    lda #0
    sta $fec0,x             ; discard the unacknowledged first byte
    lda #$ff
    sta $fec3,x
    lda #$40
    sta $fec2,x
    ldx #NO_SYNC
    rts
received:
    bcc readReady
    ldy #1
    jmp $92f9               ; check STATUS after byte zero
readReady:
    lda #0
    jmp $9280               ; TAY and original byte loop
rounds: .byte 0

.segment "GEOSKERNALLO"
    .incbin BASE_IMAGE, 2+$6d2
