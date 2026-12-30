; Compiled inside the original record 0. Keep MP3's private state out of
; the Plus/4 attribute planes. All references use offsets from $9F7E.
.export p4State, p4Screen, p4Color, p4Pause
p4State: .res $a000-$9f7e,0
V238F: .byte 0
p4Screen:
    jsr $c3b6
    lda #2
    jsr SetPattern
    jsr i_Rectangle
    .byte 0,199
    .word 0,319
    rts
p4Color:
p4Pause:
    rts
Z21B5:
Z21C6:
    rts
.export p4Embedded
p4Embedded: .byte 0
