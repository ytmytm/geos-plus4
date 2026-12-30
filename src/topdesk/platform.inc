; Compiled inside the original record 0. Keep MP3's private state out of
; the Plus/4 attribute planes. All references use offsets from $9F7E.
.export p4State, p4Screen, p4Color, p4Pause
p4State:
    .res $9fef-$9f7e,0
; MP3 normally supplies these VIC ink/paper pairs. Use inverse titles
; and black on white for text and buttons until preferences are loaded.
    .assert * = C_DBoxTitel, error, "dialog palette offset"
    .byte $10,$01,$01
    .assert * = C_FBoxTitel, error, "file selector palette offset"
    .byte $10,$01,$01,$01
    .res $9ffb-$9ff6,0
    .assert * = C_InputField, error, "input field palette offset"
    .byte $01,$01
    .res $a000-$9ffd,0
V238F: .byte 0
p4Screen:
    jsr $c3b6
    lda #2
    jsr SetPattern
    jsr i_Rectangle
    .byte 0,199
    .word 0,319
    rts
.include "color.inc"
p4Pause:
    rts
.include "menu.inc"
.export p4Embedded
p4Embedded: .byte 0
.include "drive-buttons.inc"

; The Plus/4 driver keeps the native DOS layout in curDirHead.
.export p4DiskName, p4NameOffset
p4DiskName:
    jsr p4NameOffset
    sty r0L
    lda #>curDirHead
    sta r0H
    rts
p4NameOffset:
    ldy #$90
    lda curType
    and #ST_DMODES
    cmp #Drv1581
    bne :+
    ldy #4
:   rts
