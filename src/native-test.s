.setcpu "6502"
.include "geos.inc"
.include "device.inc"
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
    beq done
loaded:
    sei
    sta $ff3f
    LoadB curDrive, 8
    LoadB turboFlags, $80
    LoadW r1, 1
    LoadW r4, $5000
    jsr readSector
    stx $5201
    bnex done
    LoadW r1, LAST
    LoadW r4, $5100
    jsr readSector
    stx $5202
    bnex done
    inc $5102
    jsr write
    stx $5203
    bnex done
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
    jsr leave
    stx $5208
done:
    jmp done
mode: .byte "U0>M1"
readSector: jmp ($900e)
write: jmp ($9010)
verify: jmp ($9012)
change: jmp ($900a)
leave: jmp ($9004)
.include "upload.s"
.include "probe.s"
