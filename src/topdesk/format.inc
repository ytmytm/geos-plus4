; Quick format only an existing DOS volume. Keep its ID and geometry.
; The original confirmation dialog selects the drive and supplies V0472.
p4Format:
    lda curType
    bmi badVolume
    lda V0472
    beq badVolume
    jsr OpenDisk
    txa
    bne formatReturn
    jsr p4Head
    txa
    bne formatReturn
    jsr is81
    beq check81
    lda curDirHead+2
    cmp #'A'
    bne badVolume
    lda curType
    and #ST_DMODES
    cmp #Drv1571
    beq :+
    bit curDirHead+3
    bmi badVolume
:   ldx #$90
    ldy #18
    bne newVolume
check81:
    lda curDirHead+2
    cmp #'D'
    bne badVolume
    ldx #4
    ldy #39
    bne newVolume
badVolume:
    ldx #BAD_BAM
formatReturn:
    rts
newVolume:
    sty curDirHead+$ac
    ldy #0
:   lda V0472,y
    beq padName
    sta curDirHead,x
    inx
    iny
    cpy #16
    bcc :-
    bcs signature
padName:
    lda #$a0
:   sta curDirHead,x
    inx
    iny
    cpy #16
    bcc :-
signature:
    ldx #15
:   lda geosId,x
    sta curDirHead+$ad,x
    dex
    bpl :-
    lda #0
    tax
:   sta diskBlkBuf,x
    inx
    bne :-
    dec diskBlkBuf+1
    jsr z794E
    lda r1L
    sta curDirHead+$ab
    jsr PutBlock_dskBuf
    txa
    bne formatReturn
    lda curDirHead+$ab
    sta r1L
    lda curDirHead+$ac
    sta r1H
    jsr PutBlock_dskBuf
    txa
    bne formatReturn
    jsr z75BC
    txa
    bne formatReturn
    jsr p4Commit
    txa
    bne formatReturn
    jmp OpenDisk
geosId: .byte "GEOS format V1.0"
