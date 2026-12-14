; Microsoft 7N1 packets. The ACIA delivers bytes faster than the TED IRQ.
; Keep all changing state outside the code fingerprint.
phase = inputState+4
sumX = phase+1
sumY = phase+2
lmb = phase+3
header = phase+4
lowX = phase+5
lowY = phase+6
serialInit:
    php
    sei
    lda #0
    sta $fd01
    sta phase
    sta sumX
    sta sumY
    lda #$80
    sta lmb
    lda #$38
    sta $fd03
    LoadW IRQ_VECTOR, irq
    lda #1
    sta $fd02
    plp
    rts
irq:
    pha
    cld
    lda $fd01
    bpl chain
    pha
    and #8
    beq empty
    pla
    and #7
    bne bad
    lda $fd00
    and #$7f
    cmp #$40
    bcs sync
    bit phase
    bmi finish
    lsr phase
    bcc done
    sta lowX
    lda #$80
    sta phase
    bne done
sync:
    sta header
    ; Button state is complete even if the ACIA loses an axis byte.
    and #$20
    eor #$20
    asl
    asl
    sta lmb
    lda #1
    sta phase
    bne done
empty:
    pla
    jmp done
bad:
    lda $fd00
    jmp reset
finish:
    sta lowY
    lda header
    asl
    asl
    asl
    asl
    and #$c0
    ora lowY
    sta lowY
    lda sumY
    sec
    sbc lowY
    sta sumY
    lda header
    ror
    ror
    ror
    and #$c0
    ora lowX
    clc
    adc sumX
    sta sumX
reset:
    lda #0
    sta phase
done:
    pla
    rti
chain:
    pla
    jmp $f7e2
serialSample:
    lda sumX
    sta dx
    lda sumY
    sta dy
    lda #0
    sta sumX
    sta sumY
    lda lmb
    lsr
    jmp button
