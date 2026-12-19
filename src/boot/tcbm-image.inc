.export probeImage
; Identify mounted geometry only after the TPI and U0 protocol checks.
; copySystem staged the native U0 reader under ROM. Both formats accept
; track 18. Probe track 40 only if 18/0 is not a Commodore BAM.
probeImage:
    jsr probe
    cmp #PROFILE_SD
    beq :+
    rts
:   php
    sei
    sta $ff3f
    ldy unit+1
    lda #$30
    cpy #8
    beq :+
    lda #0
:   sta $90a2
    ldx #5
matchPi:
    lda $0803,x             ; 73,PI1551 ... (TCBM2SD COMPAT)
    cmp piBanner,x
    bne :+
    dex
    bpl matchPi
    sta piName-8,y
:   lda #18
    jsr readHeader
    bnex default64
    lda diskBlkBuf
    cmp #18
    bne try81
    lda diskBlkBuf+2
    cmp #'A'
    bne try81
    bit diskBlkBuf+3
    bpl default64
    lda #PROFILE_T71A-8
    bne fixedPort
try81:
    lda #40
    jsr readHeader
    bnex default64
    lda diskBlkBuf
    cmp #40
    bne default64
    lda diskBlkBuf+2
    cmp #'D'
    bne default64
    lda #PROFILE_T81A-8
fixedPort:
    clc
    adc unit+1
    bne restoreROM
default64:
    lda #PROFILE_SD
restoreROM:
    sta $ff3e
    plp
    rts
readHeader:
    sta r1L
    LoadB r1H, 0
    jmp $90b9               ; _ReadBuff with D71 track bounds
piBanner: .byte "PI1551"
