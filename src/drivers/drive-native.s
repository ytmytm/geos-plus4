; Native 1571 and 1581 jobs over the same Plus/4 turbo protocol.
; The 1581 DOS calls follow the GEOS driver disassembled by
; Maciej Witkowiak and Michael Steil (drv/drv1581.s).
.setcpu "6502"
.include "iec1541.inc"
.include "../include/device.inc"
.ifdef D81
via = $4001
buffer = $0600
job = $05
track = $11
.else
via = $1800
buffer = $0700
job = $04
track = $0e
.endif
.code
entry:
    jmp start
enable: .byte 0
state: .byte SHADOW_RESET
start:
    php
    sei
    lda #0
    sta via
    ldy #0
:   dey
    bne :-
    jsr busy
    lda #4
:   bit via
    beq :-
loop:
.ifndef D81
    jsr sense
.endif
    lda #4
    bit via
    bne loop
    ldy #1
    jsr recv
    cmp #5
    bcs exit
    tay
    beq exit
    jsr recv
    cmp #$20
    beq exit
    cmp #$39
    bne :+
    lda cmd+2
    sta $77
    eor #$60
    sta $78
    bne loop
:   cmp #$87
    bne sector
    jsr sense
    lda state
    ora enable
    jsr sendOne
.ifdef D81
    ; A low PA7 has already been reported to the cache owner.
    lda $4000
    sta media
.endif
    lda #SHADOW_LOOKUP
    sta state
    jmp loop
exit:
    jsr waitClock
    lda #0
    sta via
    plp
    rts
sector:
    ldx cmd+2
    stx track
    ldx cmd+3
    stx track+1
    cmp #$fe
    bne read
    lda cmd+1
    cmp #5
    bne exit
    jsr invalidate
    jsr Drv_RecvWord
.ifdef D81
    bit $4000
    bmi :+
    lda #$0b                ; reject a write after a media change
    sta job
    bne status
:
.endif
    lda #$90
    jsr submit
.ifdef D81
    lda job
    cmp #1
    bne status
    ldx #3
    jsr $ff6c
    lda #$86
    jsr submit
.endif
    jmp status
read:
.ifdef D81
    bit $4000
    bmi unchanged
    ; A verify can trigger a seek without a preceding sensor query.
    bit media
    bpl :+
    jsr invalidate
:   jsr refresh
    lda #$80
    sta media
    lda job
    cmp #1
    bne data
unchanged:
.endif
    lda #$80
    jsr submit
data:
    lda job
    cmp #1
    beq :+
    jsr invalidate
:   ldy #0
:   dey
    lda buffer,y
    jsr sendByte
    tya
    bne :-
    jsr busy
status:
    lda #1
    jsr sendOne
    lda job
    jsr sendOne
.ifdef D81
    jsr delay20              ; wait for host CLK hold after the status byte
.endif
    jmp loop

sense:
.ifdef D81
    bit $4000
    bmi sensed
.else
    lda enable
    beq sensed
    lsr $1c
    bcs invalidate
    lda $1c00
    and #$10
    cmp $1e
    sta $1e
    beq sensed
.endif
invalidate:
    lda #SHADOW_RESET
    sta state
sensed:
    rts

.ifdef D81
; CIA PA7 stays low until a seek. DOS 318045-02 can return the previous
; track even after jobs $92 and $B0. Force a cache replacement before
; retrying the original read, including when it requests the directory.
refresh:
    lda track
    pha
    lda track+1
    pha
    lda #40
    sta track
    lda #0
    sta track+1
    lda #$92
    jsr submit
    lda job
    cmp #1
    bne :+
    lda #$b0
    jsr submit
    lda job
    cmp #1
    bne :+
    tsx
    lda $0102,x
    cmp #40
    bne alternate
    dec track
alternate:
    lda #$80
    jsr submit
:   pla
    sta track+1
    pla
    sta track
    rts
.endif
submit:
    sta job
.ifdef D81
    ldx #3
    jsr $ff54
    sei
    lda job
    bne :+
    inc job
:
.else
    cli
:   bit job
    bmi :-
    sei
.endif
    rts
cmd: .res 4,0
pairHigh: .byte 0
.ifdef D81
media: .byte $80
.endif
DOUBLE_CLOCK = 1
.include "iec-wire.inc"
    .res (25-((*-entry) .mod 25)) .mod 25, 0
    .assert * <= buffer, lderror, "drive code overlaps sector buffer"
