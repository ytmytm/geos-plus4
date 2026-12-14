; BASIC POKE 1536,82 before the GEOS function key requests a fresh RAM1541.
; Do not consume a bank until we have both a verified pool and a slot.
RAM_REQUEST = $0600
RAM_BAM = $1000 + (17*21-PAGES_PER_BANK)*256
.export initRAM
; Return a GEOS unit number in X or zero when no RAM disk fits.
ramSlot:
    lda hannesBanks
    cmp #3
    bcc noRAM
    lda bootUnit+1
    eor #1
    tax
    cpx #8
    beq scanRAM
    lda profiles-8,x
    beq foundSlot
scanRAM:
    ldx #9
:   lda profiles-8,x
    beq foundSlot
    inx
    cpx #12
    bne :-
noRAM:
    ldx #0
foundSlot:
    rts
initRAM:
    lda RAM_REQUEST
    cmp #'R'
    bne noRAM
    lda #0
    sta RAM_REQUEST
    jsr ramSlot
    cpx #0
    beq noRAM
allocate:
    lda #PROFILE_RAM
    sta profiles-8,x
    php
    sei
    sta $ff3f
    lda #HANNES_FIRST+1
    sta HANNES_REG
    ldx #0
    lda #0
:   sta RAM_BAM,x
    sta RAM_BAM+$100,x
    sta RAM_BAM+$200,x
    inx
    bne :-
    lda #$ff
    sta RAM_BAM+$101
    sta RAM_BAM+$201
    ldx #$90
    ldy #3
trackMap:
    txa
    cmp zoneStart,y
    bne :+
    dey
:   lda freeCount,y
    sta RAM_BAM-4,x
    lda #$ff
    sta RAM_BAM-3,x
    sta RAM_BAM-2,x
    lda highBits,y
    sta RAM_BAM-1,x
    dex
    dex
    dex
    dex
    cpx #4
    bne trackMap
    lda #DIR_TRACK
    sta RAM_BAM
    lda #1
    sta RAM_BAM+1
    lda #'A'
    sta RAM_BAM+2
    ; Track 18 holds the BAM, directory and GEOS border block.
    lda #16
    sta RAM_BAM+4*DIR_TRACK
    lda #$f8
    sta RAM_BAM+4*DIR_TRACK+1
    ldx #headerEnd-ramHeader-1
:   lda ramHeader,x
    sta RAM_BAM+$90,x
    dex
    bpl :-
    lda #HANNES_HOME
    sta HANNES_REG
    sta $ff3e
    plp
    ldx #1
    rts
zoneStart: .byte 0,18*4,25*4,31*4
freeCount: .byte 21,19,18,17
highBits: .byte $1f,7,3,1
ramHeader:
    .byte "RAM1541"
    .res 11,$a0
    .byte "RM",$a0,"2A",$a0,$a0,$a0,$a0
    .byte DIR_TRACK,2,"GEOS format V1.0"
headerEnd:
