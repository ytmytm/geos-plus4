; Exercise the real stack bridge and all 3200 D81 addresses without
; requiring 3200 physical sector transfers. Discard DeskTop after boot.
.setcpu "6502"
.include "../include/geos.inc"
.include "../include/device.inc"
.code
.export done
    sei
    LoadW r4, $5000
    LoadW r1, 1
    lda #SHADOW_RESET
    jsr SHADOW_CALL
    lda #0
    sta $5200
pass:
    LoadW r1, 1
block:
    lda #SHADOW_LOOKUP
    jsr SHADOW_CALL
    cmp $5200
    bne done
    cmp #1
    beq verify
    ldy #0
:   tya
    eor r1L
    sta $5000,y
    iny
    bne :-
    lda r1H
    sta $5000
    lda #SHADOW_FILL
    jsr SHADOW_CALL
    jmp advance
verify:
    lda $5000
    cmp r1H
    bne done
    ldy #1
:   tya
    eor r1L
    cmp $5000,y
    bne done
    iny
    bne :-
advance:
    inc r1H
    lda r1H
    cmp #40
    bne block
    LoadB r1H, 0
    inc r1L
    lda r1L
    cmp #81
    bne block
    inc $5200
    lda $5200
    cmp #2
    bne pass
done:
    jmp done
