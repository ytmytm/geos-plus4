; GEOS directory and allocation ABI adapted from reference/geos/drv1551.s.
; Berkeley Softworks, disassembly by Maciej Witkowiak and Michael Steil.
bam = $8900
.ifdef D81
dirTrack = 40
counts = bam
firstDir = 3
lastTrack = 80
.else
dirTrack = 18
counts = curDirHead
firstDir = 1
lastTrack = 70
.endif
checkParams:
    ldx #INV_TRACK
    lda r1L
    beq invalidTS
    cmp #lastTrack+1
    bcs invalidTS
.ifdef D81
    lda r1H
    cmp #40
    bcs invalidTS
.else
    jsr sectorsOnTrack
    cmp r1H
    beq invalidTS
    bcc invalidTS
.endif
    sec
    rts
invalidTS:
    clc
    rts
.ifndef D81
sectorsOnTrack:
    cmp #36
    bcc :+
    sbc #35
:   ldy #21
    cmp #18
    bcc :+
    ldy #19
    cmp #25
    bcc :+
    dey
    cmp #31
    bcc :+
    dey
:   tya
    rts
.endif
__BlkAlloc:
    ldy #1
    sty r3L
    dey
    sty r3H
__NxtBlkAlloc:
    PushW r9
    PushW r3
    LoadW r3, $00fe
    ldx #r2
    ldy #r3
    jsr Ddiv
    lda r8L
    beq :+
    inc r2L
    bne :+
    inc r2H
:
    PopW r3
    ldx #INSUFF_SPACE
    CmpW r2, freeCount
    beq :+
    bcs BlkAlc4
:
    MoveW r6, r4
    MoveW r2, r5
BlkAlc2:
    jsr __SetNextFree
    bnex BlkAlc4
    ldy #0
    lda r3L
    sta (r4),y
    iny
    lda r3H
    sta (r4),y
    AddVW 2, r4
    lda r5L
    bne @X
    dec r5H
@X: dec r5L
    lda r5L
    ora r5H
    bne BlkAlc2
    ldy #0
    tya
    sta (r4),y
    iny
    lda r8L
    bne :+
    lda #$fe
:
    clc
    adc #1
    sta (r4),y
    ldx #0
BlkAlc4:
    PopW r9
    rts

_Get1stDirEntry:
    LoadB r1L, dirTrack
    LoadB r1H, firstDir
    LoadB borderFlag, 0
    beq nextDirectory

_GetNxtDirEntry:
    ldx #0
    ldy #0
    ; Eight 32-byte entries start at diskBlkBuf+2 on one aligned page.
    lda r5L
    addv $20
    sta r5L
    bcc endDirectory
    ldy #$ff
    MoveW diskBlkBuf, r1
    bne nextDirectory
    lda borderFlag
    bne endDirectory
    sty borderFlag
    jsr _GetBorder
    bnex endDirectory
    tya
    bne endDirectory
nextDirectory:
    jsr _ReadBuff
    ldy #0
    LoadW r5, diskBlkBuf+FRST_FILE_ENTRY
endDirectory:
    rts

_GetBorder:
    jsr __GetDirHead
    bnex GetBord2
    LoadW r5, curDirHead
    jsr __ChkDkGEOS
    bne GetBord0
    ldy #$ff
    bne GetBord1
GetBord0:
    MoveW curDirHead+OFF_OP_TR_SC, r1
    ldy #0
GetBord1:
    ldx #0
GetBord2:
    rts

__ChkDkGEOS:
    ldy #OFF_GS_ID
    ldx #0
    LoadB isGEOS, 0
ChkDkG0:
    lda (r5),y
    cmp GEOSDiskID,x
    bne ChkDkG1
    iny
    inx
    cpx #11
    bne ChkDkG0
    LoadB isGEOS, $ff
ChkDkG1:
    lda isGEOS
    rts

GEOSDiskID:
    .byte "GEOS format V1.0",NULL
__OpenDisk:
    jsr newDisk
    bnex OpenDsk1
    jsr __GetDirHead
    bnex OpenDsk1
    LoadW r5, curDirHead
    jsr __ChkDkGEOS
.ifdef D81
    LoadW r4, curDirHead+4
.else
    LoadW r4, curDirHead+OFF_DISK_NAME
.endif
    ldx #r5
    jsr GetPtrCurDkNm
    ldx #r4
    ldy #r5
    lda #18
    jsr CopyFString
    ldx #0
OpenDsk1:
    rts

__GetFreeDirBlk:
    PushB r6L
    ldx r10L
    inx
    stx r6L
    LoadB r1L, dirTrack
    LoadB r1H, firstDir
GFDirBlk0:
    jsr _ReadBuff
GFDirBlk1:
    bnex GFDirBlk5
    dec r6L
    beq GFDirBlk3
GFDirBlk11:
    lda diskBlkBuf
    bne GFDirBlk2
    jsr _AddDirBlock
    bra GFDirBlk1
GFDirBlk2:
    sta r1L
    MoveB diskBlkBuf+1, r1H
    bra GFDirBlk0
GFDirBlk3:
    ldy #FRST_FILE_ENTRY
    ldx #0
GFDirBlk4:
    lda diskBlkBuf,y
    beq GFDirBlk5
    tya
    addv $20
    tay
    bcc GFDirBlk4
    LoadB r6L, 1
    ldx #FULL_DIRECTORY
    ldy r10L
    iny
    sty r10L
.ifdef D81
    cpy #36                 ; 40/3 through 40/38, with 40/39 reserved for the border
.else
    cpy #$12
.endif
    bcc GFDirBlk11
GFDirBlk5:
    PopB r6L
    rts

ClearAndWrite:
    lda #0
    tay
:   sta diskBlkBuf,y
    iny
    bne :-
    dey
    sty diskBlkBuf+1
    jmp _WriteBuff

SetGDisk2:
    rts
__SetGEOSDisk:
    jsr __GetDirHead
    bnex SetGDisk2
    LoadB r3L, 1
    jsr __SetNextFree
    bnex SetGDisk2
SetGDisk0:
    MoveW r3, r1
    jsr ClearAndWrite
    bnex SetGDisk2
    MoveW r1, curDirHead+OFF_OP_TR_SC
    ldy #OFF_GS_ID
    ldx #0
:   lda GEOSDiskID,x
    sta curDirHead,y
    iny
    inx
    cmp #0
    bne :-
    jmp __PutDirHead

__GetDirHead:
    jsr header
    jsr readSector
    bnex headDone
    stx freeCount
    stx freeCount+1
.ifdef D81
    stx dirty
    lda #2
    jsr fetch
    bnex headDone
    ldy #$10
:   lda bam,y
    jsr total
    tya
    addv 6
    tay
    bne :-
    lda #1
    jsr fetch
    bnex headDone
    ldy #$10
:   lda bam,y
    jsr total
    tya
    addv 6
    tay
    cpy #$fa
    bne :-
.else
    ldy #4
:   lda curDirHead,y
    jsr total
    tya
    addv 4
    tay
    cpy #$48
    bne :+
    ldy #$4c
:   cpy #$90
    bne :--
    bit curDirHead+3
    bpl headOK
    ldy #$dd
:   lda curDirHead,y
    jsr total
    iny
    bne :-
    jsr sideTwo
    jsr readSector
    bnex headDone
.endif
headOK:
    jsr header
    ldx #0
headDone:
    rts
total:
    clc
    adc freeCount
    sta freeCount
    bcc :+
    inc freeCount+1
:   rts
header:
    LoadW r1, dirTrack
    LoadW r4, curDirHead
    rts
__PutDirHead:
.ifdef D81
    jsr flush
    bnex headDone
.else
    bit curDirHead+3
    bpl :+
    jsr sideTwo
    jsr writeSector
    bnex headDone
:
.endif
    jsr header
    jmp writeSector

.ifdef D81
.export pageNumber, dirty
pageNumber = NATIVE_STATE+2
dirty = NATIVE_STATE+3
flush:
    ldx dirty
    beq headDone
    lda pageNumber
    jsr pointBAM
    jsr writeSector
    bnex headDone
    stx dirty
    rts
fetch:
    jsr pointBAM
    LoadB pageNumber, 0
    jsr readSector
    bnex headDone
    MoveB r1H, pageNumber
    rts
pointBAM:
    sta r1H
    LoadB r1L, dirTrack
    LoadW r4, bam
    rts
selectPage:
    cmp pageNumber
    bne :+
    ldx #0
    rts
:   tay
    PushW r1
    PushW r4
    tya
    pha
    jsr flush
    pla
    cpx #0
    bne :+
    jsr fetch
:   PopW r4
    PopW r1
    rts
.else
sideTwo:
    LoadW r1, 53
    LoadW r4, bam
    rts
.endif

freeCount = NATIVE_STATE
__CalcBlksFree:
    MoveW freeCount, r4
.ifdef D81
    LoadW r3, 3160
.else
    LoadW r3, 664
    bit curDirHead+3
    bpl :+
    LoadW r3, 1328
:
.endif
    ldx #0
    rts
_AddDirBlock:
    PushW r6
    LoadB r6L, dirTrack
    jsr countSectors
    bnex added
    MoveW r3, diskBlkBuf
    jsr _WriteBuff
    bnex added
    MoveW r3, r1
    jsr ClearAndWrite
added:
    PopW r6
    rts
__SetNextFree:
    MoveB r3L, r6L
scanTrack:
    lda r6L
    beq full
    cmp #lastTrack+1
    bcs full
    cmp #dirTrack
    beq nextTrack
countSectors:
.ifdef D81
    lda #40
.else
    cmp #36
    bcc :+
    bit curDirHead+3
    bpl full
:   jsr sectorsOnTrack
.endif
    sta r7L
    LoadB r6H, 0
scanSector:
    jsr __FindBAMBit
    bcs bitmapError
    bne allocate
    inc r6H
    lda r6H
    cmp r7L
    bcc scanSector
    lda r6L
    cmp #dirTrack
    bne nextTrack
    ldx #FULL_DIRECTORY
    rts
nextTrack:
    inc r6L
    bne scanTrack
full:
    ldx #INSUFF_SPACE
bitmapError:
    rts
allocate:
    MoveW r6, r3
    txa
    ldx r7H
    dec counts,x
    tax
    lda r6L
    cmp #dirTrack
    beq toggleBit
    lda freeCount
    bne :+
    dec freeCount+1
:   dec freeCount
    jmp toggleBit
__FreeBlock:
    lda r6L
    beq badBAM
    cmp #lastTrack+1
    bcs badBAM
.ifdef D81
    lda r6H
    cmp #40
    bcs badBAM
.else
    cmp #36
    bcc :+
    bit curDirHead+3
    bpl badBAM
:   jsr sectorsOnTrack
    cmp r6H
    bcc badBAM
    beq badBAM
.endif
    jsr __FindBAMBit
    bcs bitmapError
    beq used
badBAM:
    ldx #BAD_BAM
    rts
used:
    txa
    ldx r7H
    inc counts,x
    tax
    inc freeCount
    bne toggleBit
    inc freeCount+1
toggleBit:
    lda r8H
bitmapChange:
    eor bam,x
bitmapStore:
    sta bam,x
.ifdef D81
    LoadB dirty, 1
.endif
    ldx #0
    rts

__FindBAMBit:
    lda r6L
.ifdef D81
    ; Tracks 1–40 and 41–80 share a single host page.
    cmp #41
    lda #1
    adc #0
    jsr selectPage
    cpx #0
    beq :+
    sec
    rts
:   lda r6L
    cmp #41
    bcc :+
    sbc #40
:   asl
    sta r7H
    asl
    adc r7H
    adc #10
    sta r7H
    adc #1
.else
    ldx #>curDirHead
    cmp #36
    bcs otherSide
    asl
    asl
    sta r7H
    adc #1
    bne pointer
otherSide:
    ldx #>bam
    sbc #36
    sta r7H
    asl
    adc r7H
    pha
    lda r7H
    adc #$dd
    sta r7H
    pla
pointer:
    stx bitmapRead+2
    stx bitmapStore+2
    stx bitmapChange+2
.endif
    sta r8H
    lda r6H
    lsr
    lsr
    lsr
    clc
    adc r8H
    tax
    lda r6H
    and #7
    tay
    lda masks,y
    sta r8H
bitmapRead:
    and bam,x
    rts
masks: .byte 1,2,4,8,16,32,64,128
