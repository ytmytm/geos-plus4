; Keep a snapshot for hit testing. GEOS reuses diskBlkBuf during every
; FindFile and during driver changes. Never launch from stale sector links.
.include "../input/layout.inc"
.export page, click, openFile
page: .byte 0
available: .byte 0
directory = $5000
stage = $5100

readPage:
    lda #0
    sta available
    jsr Get1stDirEntry
    lda page
    sta pagesLeft
walk:
    txa
    beq :+
    rts
:
    lda pagesLeft
    beq found
    lda diskBlkBuf
    beq short
    MoveW diskBlkBuf, r1
    dec pagesLeft
    jsr ReadBuff
    jmp walk
short:
    lda #0
    sta page
    beq readPage
found:
    ldy #0
:   lda diskBlkBuf,y
    sta directory,y
    iny
    bne :-
    inc available
    jsr i_FrameRectangle
    .byte 176,195
    .word 56,310
    .byte $ff
    jsr i_PutString
    .word 147
    .byte 189,"Page ",0
    lda page
    clc
    adc #1
    sta r0L
    LoadB r0H, 0
    LoadW r11, 177
    LoadB r1H, 189
    lda #SET_LEFTJUST | SET_SURPRESS
    jsr PutDecimal
    lda page
    beq :+
    jsr i_PutString
    .word 66
    .byte 189,"< Prev",0
:   lda directory
    beq :+
    jsr i_PutString
    .word 261
    .byte 189,"Next >",0
:   ldx #0

    rts
pagesLeft: .byte 0

click:
    bit mouseData
    bmi ignore
    lda available
    beq ignore
    lda mouseXPos+1
    bne right
    lda mouseXPos
    cmp #52
    bcc ignore
right:
    lda mouseYPos
    cmp #176
    bcs navigate
    sec
    sbc #44
    bcc ignore
    bmi ignore
    and #$70
    asl
    tax
    lda directory+FRST_FILE_ENTRY,x
    and #$bf
    cmp #$80 | USR
    beq openFile
ignore:
    rts
navigate:
    lda mouseXPos+1
    beq previous
    lda directory
    beq ignore
    lda page
    cmp #254
    bcs ignore
    inc page
    bne redraw
previous:
    lda mouseXPos
    cmp #120
    bcs ignore
    lda page
    beq ignore
    dec page
redraw:
    lda unit
    jmp refresh

openFile:
    ldy #0
:   lda directory+FRST_FILE_ENTRY+OFF_FNAME,x
    cmp #$a0
    beq :+
    cmp #32
    bcc ignore
    sta buffer,y
    inx
    iny
    cpy #16
    bne :-
:   lda #0
    sta buffer,y
    jsr MouseOff
    jsr OpenDisk
    txa
    bne redraw
    LoadW r6, buffer
    jsr FindFile
    txa
    bne redraw
    LoadW r9, dirEntryBuf
    LoadB r0L, 0
    LoadB r10L, 0
    lda dirEntryBuf+OFF_GFILE_TYPE
    cmp #APPLICATION
    beq launch
    cmp #DESK_ACC
    beq accessory
    cmp #INPUT_DEVICE
    beq input
    jmp MouseUp
launch:
    ; The application can overwrite this code. Return through the kernel
    ; on a partial load instead of returning into the new program.
    lda #>(EnterDeskTop-1)
    pha
    lda #<(EnterDeskTop-1)
    pha
    jmp LdApplic
accessory:
    jsr LdDeskAcc
    jmp preview
input:
    jsr GetFHdrInfo
    txa
    bne redraw
    lda r7L
    cmp #<inputBase
    bne redraw
    lda r7H
    cmp #>inputBase
    bne redraw
    LoadW r7, stage
    LoadW r2, joystickLength
    jsr ReadFile
    txa
    bne cancel
    lda r2H
    bne cancel
    lda r2L
    beq install
    cmp #joystickLength-inputLength
    bne cancel
install:
    php
    sei
    stx $fd02
    LoadW IRQ_VECTOR, $f7e2
:   lda stage,x
    sta inputBase,x
    lda stage+joystickLength-256,x
    sta inputBase+joystickLength-256,x
    inx
    bne :-
    jsr inputBase
    plp
cancel:
    jmp redraw

; Labels for files that can be opened directly.
fileType:
    lda diskBlkBuf+OFF_GFILE_TYPE,x
    cmp #APPLICATION
    beq app
    cmp #DESK_ACC
    beq acc
    cmp #INPUT_DEVICE
    beq driver
    rts
app:
    LoadW r0, appText
    jmp label
acc:
    LoadW r0, accText
    jmp label
driver:
    LoadW r0, driverText
label:
    LoadW r11, 239
    MoveB row, r1H
    jmp PutString
appText:    .byte "Application",0
accText:    .byte "Accessory",0
driverText: .byte "Input",0
.assert * <= directory, error, "TopDesk overlaps the directory snapshot"
