; The cartridge staged the 500-byte payload at $0C06. Reuse the last
; six bytes of each transmitted chunk for the next binary M-W header.
upload:
    ; Let DOS find track 18 before TDISK takes over the drive.
    lda #1
    ldx #<initialize
    ldy #>initialize
    jsr openStatus
    lda #0
    sta $02
    lda #$0c
    sta $03
chunk:
    ldy #5
:   lda header,y
    sta ($02),y
    dey
    bpl :-
    lda #31
    ldx $02
    ldy $03
    jsr openStatus
    lda $0800
    cmp #'0'
    bne failedUpload
    cmp $0801
    bne failedUpload
    clc
    lda $02
    adc #25
    sta $02
    sta header+3
    bcc :+
    inc $03
    inc header+4
:   cmp #$f4                ; 20 * 25 = $01F4
    bne chunk
    lda #DRV_1551
    sta foundB+1
failedUpload:
    rts
header: .byte "M-W", 0, 4, 25
initialize: .byte "I"
