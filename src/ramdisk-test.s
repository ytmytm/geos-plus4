; Run from DeskTop's application area in VICE.
.setcpu "6502"
.include "geos.inc"
.export done
.code
    sei
    lda #9
    jsr SetDevice
    stx $5300
    jsr OpenDisk
    stx $5301
    ldy #0
:   lda curDirHead,y
    sta $5400,y
    iny
    bne :-
    LoadW r1, $1023          ; last sector of track 35
    LoadW r4, $5000
    jsr WriteBlock
    stx $5302
    jsr VerWriteBlock
    stx $5303
    inc $50ff
    jsr VerWriteBlock
    stx $5304
    lda #8
    jsr SetDevice
    stx $5305
    jsr OpenDisk
    stx $5306
    lda #9
    jsr SetDevice
    stx $5307
    jsr OpenDisk
    stx $5308
    LoadW r1, $1023
    LoadW r4, $5200
    jsr ReadBlock
    stx $5309
done:
    jmp done
