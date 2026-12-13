; DeskTop P/4 experiment. Call after selecting the incoming device.
; A/B are logical positions. Entries are device identities, zero means absent.
; Return the incoming identity in A with carry clear, or carry set if unavailable.
.setcpu "6502"
.code
rotateA:
    ldx #0
    .byte $2c           ; BIT abs skips the LDX at the second entry
rotateB:
    ldx #1
    ldy icons,x         ; outgoing device
    beq unavailable
    lda icons+2         ; incoming device
    beq unavailable
    sta icons,x
    lda icons+3
    beq three
    sta icons+2
    sty icons+3
    bne done            ; hidden device was nonzero
three:
    sty icons+2
done:
    lda icons,x
    clc
    rts
unavailable:
    sec
    rts

.segment "MAP"
icons: .byte 1, 2, 3, 4  ; initialize from configuration, zero for absent
