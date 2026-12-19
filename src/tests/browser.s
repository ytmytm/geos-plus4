; Run with the selected U0 overlay already installed under ROM.
.setcpu "6502"
.include "../include/geos.inc"

sendDOS = $904d
sector = $4000
result = $5000

.macro transfer vector, index
    LoadW r1, $0001
    LoadW r4, sector
    jsr vector
    stx result+index
.endmacro

.code
    sei
    lda #$55
    sta sector
    transfer read, 0
    transfer write, 1
    transfer read, 2

    LoadW $8b, mount
    ldy #mountEnd-mount
    jsr sendDOS
    ldy #0
:   tya
    sta sector,y
    iny
    bne :-
    transfer write, 3
    ldy #0
    lda #$ff
:   sta sector,y
    iny
    bne :-
    transfer read, 4
    jmp $2100

read:
    jmp (DISK_BASE+$0e)
write:
    jmp (DISK_BASE+$10)
mount: .byte "CD:A.D64"
mountEnd:
