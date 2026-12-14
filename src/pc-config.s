; Boot-only code. The loader hooks the first OpenDisk only for PC input.
.segment "CONFIG"
.scope Config
header = $5800
data = diskBlkBuf+2
.export pcBoot, pcSuccess, pcError
pcBoot:
    jsr OpenDisk
    beqx :+
    rts
:   lda inputChoice
    cmp #4
    bne readBack
    ldx #7
:   lda calibration,x
    sta Pointer::limits,x
    sta values,x
    dex
    bpl :-
    jsr checksum
    sta checkByte
    jsr find
    cpx #FILE_NOT_FOUND
    beq create
    cpx #0
    beq :+
    jmp pcError
:
    jsr readConfig
    bcs pcError
    ldx #recordSize-1
:   lda record,x
    sta data,x
    dex
    bpl :-
    jsr PutBlock
    bnex pcError
    beq readBack
create:
    ldy #0
    tya
:   sta header,y
    iny
    bne :-
    LoadW header, name
    LoadB header+O_GHCMDR_TYPE, $80 | USR
    LoadB header+O_GHGEOS_TYPE, APPL_DATA
    LoadW header+O_GHST_ADDR, record
    LoadW header+O_GHEND_ADDR, record+recordSize
    LoadW r9, header
    LoadB r10L, 0
    jsr SaveFile
    bnex pcError
readBack:
    jsr find
    bnex pcError
    jsr readConfig
    bcs pcError
    ldx #7
:   lda data+4,x
    ldy inputChoice
    cpy #4
    bne load
    cmp calibration,x
    bne pcError
load:
    sta Pointer::limits,x
    dex
    bpl :-
pcSuccess:
    ldx #0
    rts
pcError:
    ; The current calibration or the built-in defaults remain usable.
    jsr UseSystemFont
    jsr i_PutString
    .word 10
    .byte 40,"PC-JOY config error. RETURN for session only.",0
:   lda #$fe
    sta $fd30
    lda #$ff
    sta $ff08
    lda $ff08
    and #2
    bne :-
    LoadB $fd30, $ff
    jmp pcSuccess
find:
    LoadW r6, name
    jmp FindFile

; Never replace an unrelated file. Require a closed, unlocked, sequential
; GEOS data file with a single complete data sector and a valid signature.
readConfig:
    lda dirEntryBuf+OFF_CFILE_TYPE
    cmp #$80 | USR
    bne invalid
    lda dirEntryBuf+OFF_GSTRUC_TYPE
    bne invalid
    lda dirEntryBuf+OFF_GFILE_TYPE
    cmp #APPL_DATA
    bne invalid
    MoveW dirEntryBuf+OFF_DE_TR_SC, r1
    LoadW r4, diskBlkBuf
    jsr GetBlock
    bnex invalid
    lda diskBlkBuf
    bne invalid
    lda diskBlkBuf+1
    cmp #recordSize+1
    bne invalid
    ldx #3
:   lda data,x
    cmp record,x
    bne invalid
    dex
    bpl :-
    ldx #7
    lda #0
:   eor data+4,x
    dex
    bpl :-
    cmp data+12
    bne invalid
    ldx #3
:   lda data+8,x
    beq invalid
    dex
    bpl :-
    clc
    rts
invalid:
    sec
    rts
checksum:
    ldx #7
    lda #0
:   eor values,x
    dex
    bpl :-
    rts
name: .byte "PC-JOY CONFIG",0
record: .byte "PCJ",1
values: .res 8,0
checkByte: .byte 0
recordSize = *-record
.endscope
