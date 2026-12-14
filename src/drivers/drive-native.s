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
    lda $73
    pha
    lda #0
    sta via
    jsr turnaround
    lda #1
    jsr sendByte
    jmp loop
change:
    sta $77
    eor #$60
    sta $78
exit:
    jsr turnaround
    lda #1
    jsr sendByte
    pla
    sta $73
    plp
    rts
invalidate:
    lda #SHADOW_RESET
    sta state
loop:
.ifdef D81
    bit $4000               ; PA7 retains a change until the next seek
    bmi :+
.else
    ; DOS IRQ $F9A2 -> $A634 -> $AB96 also runs during submit.
    ; Check its latch before trusting the sample it left in $1E.
    lda enable
    beq :+
    lsr $1c
    bcs invalidate
    lda $1c00
    and #$10
    cmp $1e
    sta $1e
    beq :+
.endif
    lda #SHADOW_RESET
    sta state
:   lda via
    and #5
    beq loop
    jsr recvByte
    beq exit
    cmp #TURBO_INIT
    bne :+
    jmp ready
:
    cmp #TURBO_LISTEN
    bcs change
    pha
    jsr recvByte
    sta track
    jsr recvByte
    sta track+1
    pla
    cmp #TURBO_WRITE
    bne :+
    jmp write
:   cmp #TURBO_READ
    bne uncached
    lda enable
    beq uncached
    jsr turnaround
    lda state
    ora enable
    jsr sendByte
    lda #SHADOW_LOOKUP
    sta state
    jsr recvByte
    bne loop
uncached:
.ifdef D81
    bit $4000
    bmi :+
    jsr refresh
    lda job
    cmp #1
    beq :+
    jsr report
    jmp invalidate
:
.endif
    lda #$80
    jsr submit
    jsr report
    lda job
    cmp #1
    beq :+
    jmp invalidate
:   ldy #0
:   lda buffer,y
    jsr sendByte
    iny
    bne :-
    jmp loop
write:
    lda #SHADOW_RESET
    sta state
    jsr Drv_RecvWord
.ifdef D81
    bit $4000
    bmi :+
    lda #$0b                ; disk changed, do not write to the new medium
    sta job
    jsr report
    jmp loop
:
.endif
    lda #$90
    jsr submit
.ifdef D81
    lda job
    cmp #1
    bne :+
    ldx #3
    jsr $ff6c
    lda #$86
    jsr submit
:
.endif
    jsr report
    jmp loop
ready:
    jsr turnaround
    lda #1
    jsr sendByte
    jmp loop                ; NewDisk alone is not a sensor transition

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
report:
    jsr turnaround
    lda job
    jmp sendByte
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
.include "iec-wire.inc"
    .res (25-((*-entry) .mod 25)) .mod 25, 0
