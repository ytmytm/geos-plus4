; Ordinary CBM PRG on the selected boot disk, before any turbo upload.
; Secondary address zero loads at our scratch buffer above the 1581 image.
.segment "MENU"
.scope Config
.export pcBoot, pcSuccess, pcError
record = $7800
values = record+4
checkByte = values+8
endRecord = checkByte+1

pcBoot:
    lda inputChoice
    cmp #3
    bne done
    lda #0
    sta haveCalibration
    jsr $ff90               ; suppress BASIC LOAD and SAVE messages
    jsr load
    bcs missing
    jsr validate
    bcs pcError
    lda saveCalibration
    bne replace
    ldx #7
:   lda values,x
    sta calibration,x
    dex
    bpl :-
    LoadB haveCalibration, 1
pcSuccess:
done:
    rts
missing:
    lda saveCalibration
    beq done                 ; keep the driver's defaults
    jsr selectFile           ; no replacement prefix on a failed LOAD
    jmp write
replace:
    lda #endName-replaceName
    ldx #<replaceName
    ldy #>replaceName
    jsr selectName
write:
    ldx #3
:   lda signature,x
    sta record,x
    dex
    bpl :-
    ldx #7
:   lda calibration,x
    sta values,x
    dex
    bpl :-
    jsr checksum
    sta checkByte
    LoadW $02, record
    lda #$02
    ldx #<endRecord
    ldy #>endRecord
    jsr $ffd8               ; SAVE
    sei
    bcs pcError
    MoveB bootUnit+1, unit+1
    lda #0
    jsr readStatus
    lda $0800
    cmp #'0'
    bne pcError
    cmp $0801
    beq pcSuccess
pcError:
    ; Preserve the measured profile for this session.
    ldx #39
:   lda warning,x
    and #$3f
    sta screen+40*20,x
    dex
    bpl :-
    lda $ff06
    ora #$10
    sta $ff06
    jsr waitRelease
:   lda #$fe
    jsr contacts
    and #2
    bne :-
    jmp startBoot

load:
    jsr selectFile
    lda #0
    ldx #<record
    ldy #>record
    jsr $ffd5               ; LOAD
    sei
    rts
selectFile:
    lda #endName-fileName
    ldx #<fileName
    ldy #>fileName
selectName:
    jsr $ffbd
    lda #1
    ldx bootUnit+1
    ldy #0
    jmp $ffba

validate:
    cpx #<endRecord
    bne invalid
    cpy #>endRecord
    bne invalid
    ldx #3
:   lda record,x
    cmp signature,x
    bne invalid
    lda values+4,x
    beq invalid
    dex
    bpl :-
    jsr checksum
    cmp checkByte
    bne invalid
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
replaceName: .byte "@0:"
fileName: .byte "PC-JOY CALIB"
endName:
signature: .byte "PCJ",1
warning: .byte " PC-JOY CALIB ERROR   RETURN TO CONTINUE"
    .assert *-warning = 40, error, "profile warning width"
.endscope
