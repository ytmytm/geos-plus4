; Extend only the staged TDISK image. DOS 318008-01 uses CPU port
; bit 4 for the write-protect sensor. Latch removal while idle.
.scope TDiskShadow
.segment "MENU"
patch:
.org $058d
state: .byte SHADOW_RESET
selector: .byte 0
idle:
    ; DOS 318008-01 sets $22 to 1 at $FA5D even outside TDISK.
    lsr $22
    bcs invalidate
    lda $01
    and #$10
    cmp $24
    sta $24
    beq poll
invalidate:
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
    cmp #12                ; write, not ExitTurbo
    bne dispatch
    ldx #SHADOW_RESET
    stx state
dispatch:
    jmp $0410
query:
    sei
    jsr $0420              ; normal T/S packet and LED off, pointer now $0300
    lda #>state
    sta $17
    lda state
    ora selector
    sta state
    lda #<state
    sta $16
    ldy #1
    jsr $043f              ; one-byte reply, no disk job
    lda #SHADOW_LOOKUP
    sta state
    jmp $0400
; Command $82 normally runs a DOS seek even on every DeskTop page key.
init:
    lda state
    cmp #SHADOW_LOOKUP
    bne seek
    lda #1
    sta $02
    rts
seek:
    jmp $0560
length = *-$058d
.assert * <= $05f4, error, "TDISK extension exceeds padding"
.reloc
.endscope
