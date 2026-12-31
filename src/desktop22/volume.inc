; Validation walks directory and VLIR chains with ReadBlock. Keep both
; halves of the D81 BAM available throughout the traversal.
ST_DMODES = 7
BAD_BAM = 6
.include "../topdesk/bam.inc"

markCurrent:
    lda r1L
    sta r6L
    lda r1H
    sta r6H
    jmp p4Allocate

emptyMap:
    lda dvTypSource
    cmp #Drv1581
    beq empty81
    jmp clearCurBAM
empty81:
    lda #40
    sta drv1stDirTr
    lda #3
    sta drv1stDirSe
    ldy #16
:   lda #40
    sta dir2Head,y
    sta p4Second,y
    iny
    ldx #5
    lda #$ff
:   sta dir2Head,y
    sta p4Second,y
    iny
    dex
    bne :-
    tya
    bne :--
    rts

; Adapt the shared quick format to the DeskTop 2.2 directory helpers.
V0472 = buf_TempName
z794E:
    jsr get1stDirTrSe
    sty r1H
    rts
PutBlock_dskBuf:
    lda #<diskBlkBuf
    sta r4L
    lda #>diskBlkBuf
    sta r4H
    jmp PutBlock
z75BC:
    jsr testDiskMode
    sta dvTypSource
    jsr emptyMap
    lda drv1stDirTr
    sta curDirHead
    sta r1L
    lda drv1stDirSe
    sta curDirHead+1
    sta r1H
:   jsr markCurrent
    txa
    bne :+
    dec r1H
    bpl :-
    lda curDirHead+$ac
    sta r1H
    jmp markCurrent
:   rts
.include "../topdesk/format.inc"
