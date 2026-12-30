; Four 64-pixel columns, two rows per directory sector. Use the same
; entry offset for text and icon clicks, including gaps from deleted files.
iconMode: .byte 0
iconData: .res 64
iconX:    .byte 0
iconY:    .byte 0
iconHit:
    cmp #48
    bcc outside
    cmp #168
    bcs outside
    cmp #108
    lda #0
    ror
    sta hitRow
    lda mouseXPos
    sec
    sbc #56
    tax
    lda mouseXPos+1
    sbc #0
    bne outside
    txa
    and #$c0
    lsr
    ora hitRow
    tax
    jmp fileHit
outside:
    rts
hitRow: .byte 0

drawFileIcon:
    ; TopDesk module 5 takes a 16-byte name followed by the header T/S.
    lda offset
    clc
    adc #OFF_FNAME
    sta TD::a1L
    LoadB TD::a1H, >directory
    LoadW TD::a2, iconData
    jsr TD::z2E5F
    txa
    bne outside
    ; z2E5F stores the file type in the compression byte.
    LoadB iconData, $80+3*21
    lda offset
    and #$60
    lsr
    lsr
    clc
    adc #8
    sta iconX
    lda offset
    bmi lower
    lda #60
    bne drawImage
lower:
    lda #120
drawImage:
    sta iconY
    sta r1H
    lda iconX
    clc
    adc #2
    sta r1L
    LoadW r0, iconData
    LoadB r2L, 3
    LoadB r2H, 21
    jsr BitmapUp
    LoadW r0, miniFont
    jsr LoadCharSet
    jsr fileName
    LoadW r0, buffer
    ; Use the original width routine to center the caption inside its cell.
measure:
    jsr Text::S244C
    lda r1L
    cmp #61
    bcc fits
    ldx r13L
    dex
    lda #0
    sta buffer,x
    jmp measure
fits:
    lsr
    sta r1L
    lda iconX
    asl
    asl
    asl
    sta r11L
    lda #0
    rol
    sta r11H
    clc
    lda r11L
    adc #24
    sta r11L
    sec
    lda r11L
    sbc r1L
    sta r11L
    bcs :+
    dec r11H
:   lda iconY
    clc
    adc #31
    sta r1H
    jsr Text::S14C8
    jmp UseSystemFont
