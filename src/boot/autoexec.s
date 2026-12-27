; Scan only the selected boot disk, in physical directory order. AUTO_EXEC
; programs can replace the original booter, including its $09E8 handoff.
.include "../../reference/geos/inc/diskdrv.inc"
.segment "AUTO"
    .word $5c00
autoExec:
    .assert * = $5c00, lderror, "AUTO_EXEC entry"
    MoveB curDrive, unit+1
    jsr Get1stDirEntry
sector:
    txa
    bne finished
    dec sectorsLeft         ; stop even if a directory link loops
    beq finished
    MoveW r1, position
    ldy #0
entry:
    lda diskBlkBuf+FRST_FILE_ENTRY,y
    and #$bf                ; allow locked files
    cmp #$80|USR            ; closed GEOS USR file
    bne next
    lda diskBlkBuf+FRST_FILE_ENTRY+OFF_GFILE_TYPE,y
    cmp #AUTO_EXEC
    beq launch
next:
    tya
    clc
    adc #OFF_NXT_FILE
    tay
    bne entry
    MoveW diskBlkBuf, r1
    beq finished
    jsr ReadBuff
    jmp sector
finished:
    lda EnterDeskTop+2
    cmp #>resumeAuto
    bne noPrograms
    LoadW EnterDeskTop+1, $c05d
    jmp EnterDeskTop
noPrograms:
    jmp loadDesktop

launch:
    sty offset+1
    ldx #0
:   lda diskBlkBuf+FRST_FILE_ENTRY,y
    sta dirEntryBuf,x
    iny
    inx
    cpx #OFF_NXT_FILE-FRST_FILE_ENTRY
    bne :-
    LoadW r9, dirEntryBuf
    jsr GetFHdrInfo
    txa
    bne resumeAuto
    ; Keep the whole $5000-$5FFF boot area free, as on GEOS 64.
    ldx #O_GHST_VEC-O_GHST_ADDR
:   lda fileHeader+O_GHST_ADDR+1,x
    cmp #$04
    bcc resumeAuto
    cmp #$50
    bcs resumeAuto
    dex
    dex
    bpl :-
    LoadW EnterDeskTop+1, resumeAuto
    LoadW r9, dirEntryBuf
    LoadB r0L, 0
    jsr LdApplic           ; only returns here on failure
resumeAuto:
    sei
    cld
    ldx #$ff
    txs
unit:
    lda #0
    jsr SetDevice
    txa
    bne finished
    jsr OpenDisk
    txa
    bne finished
    MoveW position, r1
    jsr ReadBuff
    txa
    beq offset
    jmp finished
offset:
    ldy #0
    jmp next
position:
    .word 0
sectorsLeft:
    .byte 40                ; D81 has at most 37 directory sectors
