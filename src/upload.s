; Preserve the staged image at $0C06 for a possible second 1551.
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
    ldy #30
:   lda ($02),y
    sta $0840,y
    dey
    cpy #5
    bne :-
:   lda header,y
    sta $0840,y
    dey
    bpl :-
    lda $02
    sta $0843
    lda $03
    and #7                  ; $0C/$0D in host RAM -> $04/$05 in drive RAM
    sta $0844
    lda #31
    ldx #$40
    ldy #8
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
    bcc :+
    inc $03
:   cmp #$f4                ; 20 * 25 = $01F4
    bne chunk
    lda #PROFILE_1551
    rts
failedUpload:
    lda #0
    rts
header: .byte "M-W", 0, 4, 25
initialize: .byte "I"
