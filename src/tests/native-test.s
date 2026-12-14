.setcpu "6502"
.include "../include/geos.inc"
.include "../include/device.inc"
.code
.export done, loaded
    lda #10
    ldx #0
    ldy #0
:   dey
    bne :-
    dex
    bne :-
    sec
    sbc #1
    bne :-
    lda #8
    sta unit+1
.ifndef D81
    lda #5
    ldx #<mode
    ldy #>mode
    jsr openStatus
.endif
    lda #$53
    sta uploadPage+1
    lda #<PAYLOAD
    sta uploadEnd+1
    jsr upload
    sta $5200
    bne :+
    jmp done
:
loaded:
    sei
    sta $ff3f
    LoadB SHADOW_MODE, 0      ; standalone overlay, no GEOS resident code
    LoadB curDrive, 8
    LoadB turboFlags, $80
    LoadW r1, 1
    LoadW r4, $5000
    jsr readSector
    stx $5201
    beqx :+
    jmp done
:
    LoadW r1, LAST
    LoadW r4, $5100
    jsr readSector
    stx $5202
    beqx :+
    jmp done
:
    inc $5102
    jsr write
    stx $5203
    beqx :+
    jmp done
:
    jsr verify
    stx $5204
    inc $5102
    jsr verify
    stx $5205
    lda #10
    jsr change
    stx $5206
    LoadB curDrive, 10
    LoadB turboFlags+2, $80
    jsr readSector
    stx $5207
.export exchangeMedia
exchangeMedia:
    ldy #6
:   ldx #0
:   dex
    bne :-
    dec counter
    bne :--
    dey
    bne :--
.ifdef D81
    jsr write                 ; a change must reject writes before a read
    stx $520a
.endif
    LoadW r4, $5300
    jsr readSector
    stx $5209
    jsr leave
    stx $5208
done:
    jmp done
counter: .byte 0
mode: .byte "U0>M1"
readSector: jmp ($900e)
write: jmp ($9010)
verify: jmp ($9012)
change: jmp ($900a)
leave: jmp ($9004)
.include "../boot/upload.s"
.include "../boot/probe.s"
