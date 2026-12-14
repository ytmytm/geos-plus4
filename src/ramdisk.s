; RAM1541. Reuse the Plus/4 directory, BAM and file routines.
.setcpu "6502"
.include "geos.inc"
.include "hannes.inc"
.code
base:
.macro keep first, last
    .assert *-base = first-DISK_BASE, error, "D64 code offset"
    .incbin "build/tcbm2sd.overlay", first-DISK_BASE, last-first
.endmacro
.macro pad target
    .res target-DISK_BASE-(*-base), $ea
.endmacro
    keep DISK_BASE, $9004
    .word leave, leave, success, reject, success
    keep $900e, $9012
    .word verify
    keep $9014, $904d

; The entire loop runs in common RAM. Return home before touching (r4),Y.
; The relative branches remain valid when copied to $0100.
readGate:
    ldx #0
    stx HANNES_REG
    lda $1000,y
    ldx #HANNES_HOME
    stx HANNES_REG
    sta (r4),y
    iny
    bne readGate
    ldx #0
    rts
verifyGate:
    ldx #0
    stx HANNES_REG
    lda $1000,y
    ldx #HANNES_HOME
    stx HANNES_REG
    cmp (r4),y
    bne mismatch
    iny
    bne verifyGate
    ldx #0
    rts
mismatch:
    ldx #WR_VER_ERR
    rts
writeGate:
    lda (r4),y
    ldx #0
    stx HANNES_REG
    sta $1000,y
    ldx #HANNES_HOME
    stx HANNES_REG
    iny
    bne writeGate
    ldx #0
    rts
gateSize = writeGate-verifyGate
saved: .res gateSize
reject:
    ldx #DEV_NOT_FOUND
leave:
    rts
    pad $90d2
success:
    keep $90d2, $923e
verify:
    ldx #verifyGate-readGate
    jmp transfer
    pad $925e
    keep $925e, $926b
    ldx #0
    jmp transfer
    pad $92cb
    keep $92cb, $92d8
    ldx #writeGate-readGate
    jmp transfer
    pad $9331
    keep $9331, $957a

sectors:
    .res 17,21
    .res 7,19
    .res 6,18
    .res 5,17
transfer:
    php
    sei
    cld
    stx operation
    tsx
    cpx #gateSize+4
    bcc bad
    ldy r1L
    beq bad
    cpy #N_TRACKS+1
    bcs bad
    lda r1H
    cmp sectors-1,y
    bcs bad
    ldx #HANNES_FIRST
    ; Accumulate preceding tracks, keeping the offset below 228.
track:
    dey
    beq mapped
    clc
    adc sectors-1,y
    cmp #PAGES_PER_BANK
    bcc track
    sbc #PAGES_PER_BANK
    inx
    bne track
bad:
    ldx #INV_TRACK
    plp
    rts
mapped:
    clc
    adc #$10
    pha
    txa
    pha
    ldx operation
:   lda $0100,y
    sta saved,y
    lda readGate,x
    sta $0100,y
    inx
    iny
    cpy #gateSize
    bne :-
    ldy #0
    lda operation
    cmp #writeGate-readGate
    bne :+
    ldy #2                  ; skip the source load in writeGate
:   pla
    sta $0101,y
    pla
    sta $0107,y
    ldy #0
    jsr $0100
    ldy #gateSize-1
:   lda saved,y
    sta $0100,y
    dey
    bpl :-
    plp
    txa
    rts
operation: .byte 0
    pad $96d2
