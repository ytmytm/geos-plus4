; Preserve a matching RAM disk on a warm launch.
; Do not consume a bank until we have both a verified pool and a slot.
.export ramChoice
ramChoice: .byte 0
RAM_BAM = $1000 + (17*21-PAGES_PER_BANK)*256
.export initRAM
.export ramUnit
ramUnit: .byte 0
retainedRAM: .byte 0
ramMarker = $f8fe           ; bank $3E, unused tags above the last data page
initRAM:
    ldx ramUnit
    bne allocate
    rts
allocate:
    ldy ramChoice
    lda ramProfiles-1,y
    sta profiles-8,x
    php
    sei
    sta $ff3f
    LoadB HANNES_REG, SHADOW_CONTROL
    cpy retainedRAM
    bne fresh
    cpy ramMarker
    bne fresh
    lda ramMarker+1
    cmp #$a5
    bne fresh
    jmp returnHome
fresh:
    LoadB ramMarker+1, 0
    lda #HANNES_FIRST+1
    cpy #1
    beq :+
    cpy #3
    bne sideOne
    jmp format81
sideOne:
    lda hannesBanks
    eor #(HANNES_512_BASE+6)     ; bank containing track 18
:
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
    lda ramChoice
    cmp #2
    bne formatted
    ; D71 side two stores counts on 18/0 and bitmaps on 53/0.
    LoadB RAM_BAM+3, $80
    LoadB RAM_BAM+$95, '7'
    ldx #0
    ldy #0
:   lda trackSizes,x
    cpx #17
    bne count71
    lda #0                   ; track 53 holds the second BAM
count71:
    sta RAM_BAM+$dd,x
    inx
    cpx #35
    bne :-
    lda hannesBanks
    eor #(HANNES_512_BASE+3)   ; bank containing track 53
    sta HANNES_REG
    lda #0
    tax
:   sta $9000,x
    inx
    bne :-
    ldx #0
map71:
    cpx #17
    beq skip71
    lda #$ff
    sta $9000,y
    sta $9001,y
    lda trackSizes,x
    sec
    sbc #17
    stx savedTrack
    tax
    lda topBits,x
    sta $9002,y
    ldx savedTrack
skip71:
    iny
    iny
    iny
    inx
    cpx #35
    bne map71
    ; Publish the marker only after all filesystem metadata is ready.
formatted:
    LoadB HANNES_REG, SHADOW_CONTROL
    MoveB ramChoice, ramMarker
    LoadB ramMarker+1, $a5
returnHome:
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

ramProfiles: .byte PROFILE_RAM, PROFILE_RAM71, PROFILE_RAM81
savedTrack: .byte 0
topBits: .byte 1,3,7,15,31
trackSizes:
    .res 17,21
    .res 7,19
    .res 6,18
    .res 5,17

; D81 track 40 starts at linear page 1560, selector $36 page $D0.
format81:
    LoadB HANNES_REG, $36
    ldx #0
    lda #0
:   sta $d000,x
    sta $d100,x
    sta $d200,x
    sta $d300,x
    sta $d400,x
    inx
    bne :-
    ldx #end81-header81-1
:   lda header81,x
    sta $d000,x
    dex
    bpl :-
    ldx #17
:   lda ramHeader+27,x
    sta $d0ab,x
    dex
    bpl :-
    LoadB $d0ab, 40
    LoadB $d0ac, 4
    ldx #6
:   lda bam81,x
    sta $d100,x
    sta $d200,x
    dex
    bpl :-
    LoadB $d200, 0
    lda #$ff
    sta $d201
    sta $d301
    sta $d401
    ldx #16
:   sta $d100,x
    sta $d200,x
    inx
    bne :-
    ldx #16
    lda #40
:   sta $d100,x
    sta $d200,x
    txa
    clc
    adc #6
    tax
    lda #40
    bcc :-
    LoadB $d1fa, 35
    LoadB $d1fb, $e0
    jmp formatted
header81: .byte 40,3,'D',0,"RAM1581"
    .res 11,$a0
    .byte "RM",$a0,"3D",$a0,$a0
end81:
bam81: .byte 40,2,$44,$bb,"RM",$c0
