; Disposable GEOS code after the first OpenDisk and before GetFile.
; The keyboard screen and probe no longer survive here.
.segment "CONFIG"
.scope Summary
draw:
    .assert * = $1000, lderror, "cart-boot.s summary entry"
    jsr $c3b6               ; initialize both TED attribute planes before GetFile
    lda #0
    jsr SetPattern
    jsr i_Rectangle
    .byte 12,184
    .word 20,299
    jsr i_FrameRectangle
    .byte 12,184
    .word 20,299
    .byte $ff              ; inline border pattern at $C742
    lda curDrive
    clc
    adc #'A'-8
    sta bootLetter
    ldx #3
drive:
    stx slot
    lda driveX,x
    sta xpos
    lda driveY,x
    sta ypos
    txa
    clc
    adc #'A'
    sta letter
    lda profiles,x
    cmp #PROFILE_SD
    bne :+
    ldy piName,x
    beq nameIndex
    lda #5
    bne nameIndex
:   cmp #PROFILE_T71A
    bcc nameIndex
    and #$fe
    ldy piName,x
    beq nameIndex
    ora #1
nameIndex:
    asl
    asl
    asl
    tax
    ldy #0
:   lda models,x
    sta driveName,y
    inx
    iny
    cpy #8
    bne :-
    jsr i_PutString
xpos: .word 0
ypos: .byte 0
letter: .byte "A   "
driveName: .res 8,0
    .byte 0
    ldx slot
    dex
    bpl drive
    lda inputChoice
    asl
    adc inputChoice         ; 12 bytes per name, carry clear after ASL
    asl
    asl
    tax
    ldy #0
:   lda inputs,x
    sta inputName,y
    inx
    iny
    cpy #12
    bne :-
    ldx summaryMemory
    ldy #0
:   lda sizes,x
    sta memory,y
    inx
    iny
    cpy #8
    bne :-
    ldx #3
:   lda cacheSize,x
    cmp #' '
    bcs :+
    ora #$40
:   sta cache,x
    dex
    bpl :--
    jsr i_PutString
    .word 40
    .byte 32,BOLDON,"GEOS 3.53   PLUS/4",PLAINTEXT,0
    jsr i_PutString
    .word 40
    .byte 98,"Hannes   "
memory: .res 8,0
    .byte 0
    jsr i_PutString
    .word 176
    .byte 98,"Cache    "
cache: .byte "OFF ",0
    jsr i_PutString
    .word 40
    .byte 116,"Input   "
inputName: .res 12,0
    .byte 0
    jsr i_PutString
    .word 40
    .byte 152,BOLDON,"Loading DESK TOP from "
bootLetter: .byte "A",PLAINTEXT,0
    jsr i_PutString
    .word 37               ; center the 243-pixel bold outline in the system font
    .byte 172,BOLDON,OUTLINEON,"Enhanced by YTM/Elysium in 2026",PLAINTEXT,0
    rts
slot: .byte 0
driveX: .byte 40,176,40,176
driveY: .byte 58,58,76,76
models: .byte "-       ","1541    ","1551    ","TCBM2SD ","RAM1541 "
    .byte " PI1551 "
    .res 3*8,' '            ; pinned TCBM profiles only exist after swaps
    .byte "1571    ","1581    ","RAM1571 ","RAM1581 ","SD2/D64 ","SD2/D71 ","SD2/D81 "
    .byte "TCBM D71","PI/D71  ","TCBM D81","PI/D81  "
inputs: .byte "Joystick    ","1351 Mouse  ","KoalaPad    "
        .byte "PC Joy      ","Amiga Mouse ","Serial Mouse","Keyboard    "
sizes: .byte "None    ","256 KB  ","1024 KB ","512 KB  "
.endscope
