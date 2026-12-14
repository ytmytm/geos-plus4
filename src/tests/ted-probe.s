; Replay a frozen GEOS screen without the cartridge boot sequence.
; The BASIC line loads at $1001. The gate runs below the Hannes window.
.setcpu "6502"
.org $0fff
    .word $1001
    .word endline,10
    .byte $9e,"4109",0
endline: .word 0
    .assert * = $100d, error, "SYS entry"
    sei
    lda #0
    sta $ff06
    sta $ff3f
    ldx #0
copy:
    .repeat 40,i
        lda screen+i*256,x
        sta $9800+i*256,x
    .endrepeat
    inx
    beq :+
    jmp copy
:   ldx #gateEnd-gate-1
:   lda gate,x
    sta $0700,x
    dex
    bpl :-
    jmp $0700

gate:
    ; MainLoop TED settings. Bitmap from $A000 RAM, attributes at $9800.
    lda #$08
    sta $ff07
    lda #$eb
    sta $ff12
    lda #0
    sta $ff13
    lda #$98
    sta $ff14
    lda #$3b
    sta $ff06
    sta $fdda
.ifdef HANNES
    ; Check for aliasing before leaving the expansion bank selected.
    lda #$7e
    sta $fd16
    lda #$5a
    sta $9800
    lda #$ff
    sta $fd16
    lda $9800
    cmp screen
    bne fail
    lda #$7e
    sta $fd16
    lda #$5a
.elseif .defined(ROM)
    sta $ff3e
    lda romByte
.else
    lda screen
.endif
    cmp $9800
    bne fail
    lda #$61
    bne done
fail:
    lda #$32
done:
    sta $ff19
spin:
    jmp $0700+(spin-gate)
gateEnd:
romByte:
    .incbin "build/geos.bin",$1800,1
screen:
    .incbin "build/input-vice/desktop.bin"
    .assert *-screen = $2800, error, "expected $9800 through $BFFF"
