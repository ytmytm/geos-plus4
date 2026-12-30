; Plus/4 entry for the English DTopDesk64 1.08a rebuild.
; Load the core and its icon generator together, without MP3 bank transfers.
.include "../include/geos.inc"
.include "../../reference/geos/inc/diskdrv.inc"
.ifdef TOPDESK
.org $3400
; Four drive bitmap buffers, DoIcons table and task manager artwork.
.incbin "record00.bin", $3400-$0400, $300
.scope TD
    .include "icons.inc"
    .include "file-icons.inc"
.endscope
.assert TD::V72DD = $3400, error, "drive table moved"
.else
.org $0400
core: .incbin "record00.bin"
    .res $6c26-*, 0
.scope TD
    .include "record07.s"
.endscope
.assert $0400 + .sizeof(core) = TD::DIRBUF1, error, "core length"
.assert TD::BASE_MOD_A = $6c26, error, "module 7 address"
.endif
drives = TD::DI3616 + 4 + 8*TD::MENU_ICONS
exitIcon = drives-8
icons = exitIcon-4
.export preview, buffer
preview:
    jsr drawDesktop
    jmp MainLoop
drawDesktop:
    LoadB dispBufferOn, ST_WR_FORE
    MoveB curDrive, home
    jsr UseSystemFont
    lda #0
    jsr SetPattern
    jsr i_Rectangle
    .byte 0,199
    .word 0,319
    jsr i_PutString
    .word 6
    .byte 11,BOLDON,"TopDesk   /   Plus/4",PLAINTEXT,0
    jsr i_PutString
.ifdef TOPDESK
    .word 194
    .byte 11,"Click a file to open",0
    LoadW otherPressVec, click
    jsr colors
.else
    .word 188
    .byte 11,"First directory sector",0
.endif
    jsr i_FrameRectangle
    .byte 16,199
    .word 0,319
    .byte $ff

    ; Keep the original four bitmap pointers and positions. Replace MP3
    ; callbacks and use the task manager icon to return to DeskTop.
    .repeat 4, slot
        LoadW drives+slot*8+6, handlers+slot*5
        ldx #8+slot
        jsr makeIcon
        jsr i_PutString
        .word 4
        .byte 37+slot*24,'A'+slot,0
    .endrepeat
    LoadB exitIcon+2, 2
    LoadB exitIcon+3, 151
    jsr i_PutString
    .word 10
.ifdef TOPDESK
    .byte 182,"BASIC",0
.else
    .byte 182,"Exit",0
.endif
    LoadW exitIcon+6, leave
    LoadB icons, 5
    LoadW icons+OFF_IC_XMOUSE, 150
    LoadB icons+OFF_IC_YMOUSE, 100
    LoadW r0, icons
    jsr DoIcons
    lda home
    jmp show

; The English build uses one floppy icon for both 1541 and 1571.
makeIcon:
        stx r10L
        lda _driveType,x
        beq empty
        bmi ram
        cmp #DRV_1581
        lda #TD::OFF_CBM41
        bcc draw
        lda #TD::OFF_CBM81
        bne draw
ram:    lda #TD::OFF_RAM
        bne draw
empty:  lda #TD::OFF_UNKNOWN
draw:   jmp TD::z7170

handlers:
    .repeat 4, slot
    lda #8+slot
    jmp show
    .endrepeat
leave:
    lda home
    jsr SetDevice
.ifdef TOPDESK
    jmp ToBASIC
.else
    jmp EnterDeskTop
.endif

show:
.ifdef TOPDESK
    ldx #0
    stx page
refresh:
    ldx #0
    stx available
.endif
    sta unit
    jsr MouseOff
    lda #0
    jsr SetPattern
    jsr i_Rectangle
    .byte 18,196
    .word 52,316
    lda unit
    clc
    adc #'A'-8
    sta letter
    jsr i_PutString
    .word 62
    .byte 36,BOLDON
letter:
    .byte "A:",PLAINTEXT,0
    lda unit
    jsr SetDevice
    txa
    bne failed
    jsr OpenDisk
    txa
    bne failed
    ldx #r4
    jsr GetPtrCurDkNm
    LoadB row, 36
    jsr print
.ifdef TOPDESK
    jsr readPage
.else
    jsr Get1stDirEntry
.endif
    txa
    bne failed
    LoadB row, 55
    LoadB offset, FRST_FILE_ENTRY
next:
    ldx offset
.ifdef TOPDESK
    lda directory,x
.else
    lda diskBlkBuf,x
.endif
    beq skip
.ifdef TOPDESK
    jsr displayEntry
.else
    txa
    clc
    adc #<(diskBlkBuf+OFF_FNAME)
    sta r4L
    lda #>(diskBlkBuf+OFF_FNAME)
    adc #0
    sta r4H
    jsr print
.endif
skip:
    lda row
    clc
    adc #16
    sta row
    lda offset
    clc
    adc #OFF_NXT_FILE
    sta offset
    bcc next
    jmp MouseUp
failed:
    jsr i_PutString
    .word 88
    .byte 36,"Drive unavailable",0
    jmp MouseUp

print:
    ldy #0
:   lda (r4),y
    cmp #$a0
    beq :+
    cmp #32
    bcc :+
    sta buffer,y
    iny
    cpy #16
    bne :-
:   lda #0
    sta buffer,y
    LoadW r0, buffer
    LoadW r11, 88
    MoveB row, r1H
    jmp PutString

home:   .byte 0
unit:   .byte 0
row:    .byte 0
offset: .byte 0
buffer: .res 17

.ifdef TOPDESK
.include "topdesk-files.inc"
.endif
