; ACME host fixture. Mount the disposable image using the Plus/4 KERNAL.
* = $2000
    lda #endname-name
    ldx #<name
    ldy #>name
    jsr $ffbd
    lda #15
    ldx #8
    ldy #15
    jsr $ffba
    jsr $ffc0
    bcs failed
    lda #15
    jsr $ffc3
mounted:
    sei
    sta $ff3f
    lda #1
    sta $04
    lda #0
    sta $05
    sta $07
    sta $10
    lda #254
    sta $06
    lda #$50
    sta $11
    jsr $c1ff
    stx $0700
done:
    jmp done
failed:
    jmp failed
name:
    !text "CD:TEST.D64"
endname:
