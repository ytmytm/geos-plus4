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
