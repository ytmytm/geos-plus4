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
    jmp waitFirst
    .incbin BASE_IMAGE, 2+$280, $57a-$280

waitFirst:
    jsr $90a1               ; GetTCBMPortOffs, A=0, X=$30 or $00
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
    lda #$ff
    sta $fec3,x             ; restore port A output, data latch already zero
    lda #$40
    sta $fec2,x
    ldx #NO_SYNC
    rts
received:
    lda #0
    jmp $9280               ; TAY and original byte loop
rounds: .byte 0

.segment "GEOSKERNALLO"
    .incbin BASE_IMAGE, 2+$6d2
