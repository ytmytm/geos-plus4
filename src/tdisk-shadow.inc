; Extend only the staged TDISK image. DOS 318008-01 uses CPU port
; bit 4 for the write-protect sensor. Latch removal while idle.
.scope TDiskShadow
.segment "SHADOW"
patch:
.org $058d
state: .byte SHADOW_RESET
idle:
    lda $01
    and #$10
    bne poll
    lda #SHADOW_RESET
    sta state
poll:
    lda $4000
    cmp $4000
    bne idle
    asl
    bcc idle
    cmp #14
    beq query
    bcs idle
    cmp #2                 ; exit, initialize or write
    beq changed
    cmp #4
    beq changed
    cmp #12
    bne dispatch
changed:
    ldx #SHADOW_RESET
    stx state
dispatch:
    jmp $0410
query:
    sei
    lda #<$058b
    sta $16
    lda #>$058b
    sta $17
    jsr $048b              ; normal two-byte T/S packet
    jsr $04dc
    lda #<state
    sta $16
    ldy #1
    jsr $043f              ; one-byte reply, no disk job
    lda #SHADOW_LOOKUP
    sta state
    jmp $0400
length = *-$058d
.assert * <= $05f4, error, "TDISK extension exceeds padding"
.reloc
.endscope
