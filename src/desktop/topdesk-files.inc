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
    lda iconMode
    beq list
    jsr i_PutString
    .word 253
    .byte 34,"< List >",0
    jmp footer
list:
    jsr i_PutString
    .word 253
    .byte 34,"< Icons >",0
    LoadW r0, miniFont
    jsr LoadCharSet
    jsr i_PutString
    .word 62
    .byte 43,"Name",0
    jsr i_PutString
    .word 142
    .byte 43,"Blocks",0
    jsr i_PutString
    .word 167
    .byte 43,"Type",0
    jsr i_PutString
    .word 232
    .byte 43,"Date",0
    jsr i_PutString
    .word 275
    .byte 43,"Time",0
    jsr UseSystemFont
footer:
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
    cmp #40
    bcs body
    lda mouseXPos+1
    bne toggle
    lda mouseXPos
    cmp #248
    bcc ignore
toggle:
    lda iconMode
    eor #1
    sta iconMode
    jmp redraw
body:
    ldx iconMode
    beq listHit
    jmp iconHit
listHit:
    sec
    sbc #44
    bcc ignore
    bmi ignore
    and #$70
    asl
    tax
fileHit:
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
    cmp #APPL_DATA
    bne :+
    jmp document
:
    jmp MouseUp
launch:
    jsr $c3b6                 ; restore system colors before leaving TopDesk
    LoadW r9, dirEntryBuf
    LoadB r0L, 0
    LoadB r10L, 0
dispatch:
    ; The application can overwrite this code. Return through the kernel
    ; on a partial load instead of returning into the new program.
    lda #>(EnterDeskTop-1)
    pha
    lda #<(EnterDeskTop-1)
    pha
    jmp LdApplic
accessory:
    jsr $c3b6
    LoadW r9, dirEntryBuf
    LoadB r10L, 0
    jsr LdDeskAcc
    jmp drawDesktop
input:
    jsr GetFHdrInfo
    txa
    bne cancel
    lda r7L
    cmp #<inputBase
    bne cancel
    lda r7H
    cmp #>inputBase
    bne cancel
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

; Search the current disk using the first twelve bytes of the document's
; parent class as in TopDesk XSearchAppl. Ignore the application version.
document:
    jsr GetFHdrInfo
    txa
    bne cancel
    ldx #11
:   lda fileHeader+O_GHP_FNAME,x
    sta parent,x
    dex
    bpl :-
    LoadW r6, appName
    LoadW r10, parent
    LoadB r7H, 1
    LoadB r7L, APPLICATION
    jsr FindFTypes
    txa
    bne missing
    lda r7H
    bne missing
    LoadW r6, appName
    jsr FindFile
    txa
    bne missing
    jsr $c3b6
    ldx #r2
    jsr GetPtrCurDkNm
    LoadW r3, buffer
    LoadW r9, dirEntryBuf
    LoadB r10L, 0
    LoadB r0L, $80
    jmp dispatch
missing:
    jsr i_PutString
    .word 88
    .byte 25,"Application not found on this disk",0
    jmp MouseUp
parent: .res 13
appName: .res 17

; TED hires uses a luminance plane and a hue plane for 40 x 25 cells.
; Leave both 24-byte tails and the user's default palette untouched.
colors:
    ldx #79
:   lda #$27
    sta $9800,x
    lda #$16
    sta $9c00,x
    dex
    bpl :-
    rts

; DTopDesk module 6 expects a 12-byte metadata tuple next to each name.
; Point the text renderer at a single converted GEOS directory entry.
.scope Text
    .include "text.inc"
MT3E11: .byte '*'              ; display sizes in blocks
.endscope
miniFont: .incbin "record00.bin", $3216-$0400, $3400-$3216
metadata: .res 12
displayEntry:
    lda iconMode
    beq textEntry
    jmp drawFileIcon
textEntry:
    LoadW r0, miniFont
    jsr LoadCharSet
    ldx offset
    lda directory,x
    sta metadata
    lda directory+OFF_DE_TR_SC,x
    sta metadata+1
    ldy #0
:   lda directory+OFF_GSTRUC_TYPE,x
    sta metadata+3,y
    inx
    iny
    cpy #9
    bne :-
    LoadW Text::a3, 52
    LoadW Text::a6, metadata
    MoveB row, r1H
    jsr Text::z2C6D
    jsr fileName
    LoadW r0, buffer
    LoadW r11, 62
    MoveB row, r1H
    jsr Text::S14C8
    jmp UseSystemFont

fileName:
    ; TopDesk strings use NUL. The DOS name may have 16 non-padding bytes.
    ldx offset
    ldy #0
:   lda directory+OFF_FNAME,x
    cmp #$a0
    beq :+
    sta buffer,y
    inx
    iny
    cpy #16
    bne :-
:   lda #0
    sta buffer,y
    rts

.include "topdesk-icons.inc"
.assert * <= directory, error, "TopDesk overlaps the directory snapshot"
