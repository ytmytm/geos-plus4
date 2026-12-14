; Stock SD2IEC GEOS 1541 stage 3. Reuse the IEC gateway, D64 filesystem,
; GEOS vectors and entry stubs. The firmware receives each block backwards.
.setcpu "6502"
.include "../include/geos.inc"
.include "iec1541.inc"
.include "../include/device.inc"
.code
base:
.macro original first,last
    .assert *-base = first-DISK_BASE, error, "SD2IEC template offset"
    .incbin "build/iec1541.overlay", first-DISK_BASE, last-first
.endmacro
.macro pad target
    .res target-DISK_BASE-(*-base), $ea
.endmacro
op = $9251
bits = $9252
savedSP = $9253
ticks = $9254
start = $9668
    original $9000,$900a
    .word changeUnit
    original $900c,$9073
    .word SD2IEC_EXEC
    original $9075,$9097

; Wait for a safe line before the CLK edge. TED fetches attributes on
; scroll and scroll+1. Leave two more lines for the timed part of a byte.
window:
    lda #8
    sta CPU_DATA
    lda $ff1d
    sec
    sbc $ff06
    and #6
    beq window
    cmp #6
    bcs window
    rts
hold:
    lda #10
    sta CPU_DATA
    rts
    pad $90b0
; Each nibble holds an inverted IEC output pair and cassette idle.
highPairs:
.repeat 16,n
    .byte $88 | ((n&1)<<1) | ((n&2)>>1) | ((n&4)<<3) | ((n&8)<<1)
.endrepeat
lowPairs:
.repeat 16,n
    .byte $88 | ((n&2)>>1) | ((n&8)>>2) | ((n&1)<<4) | ((n&4)<<3)
.endrepeat
    pad $90d2
    original $90d2,$9256
length:
    pha
    jsr sync
    pla
    jmp sendBoundary
    pad $925e
    original $925e,$9274

; SD2IEC samples CLK/DATA at 15, 29, 43 and 59 us. Force TED slow
; clock for the transaction. Write the four pairs at cycles 7,18,31,44.
send:
    sta bits
    and #15
    tax
    lda bits
    lsr
    lsr
    lsr
    lsr
    ora #<highPairs
    sta index+1
    jsr window
    lda #11
    sta CPU_DATA
index:
    lda highPairs
    sta CPU_DATA
    lsr
    lsr
    lsr
    lsr
    sta CPU_DATA
    lda lowPairs,x
    bit bits
    nop
    sta CPU_DATA
    lsr
    lsr
    lsr
    lsr
    nop
    sta CPU_DATA
    jsr delay
    lda #10
    sta CPU_DATA
delay:
    rts
    pad $92b0
    original $92b0,$92c0
timeout:
    ldx savedSP
    txs
    jmp releaseBus
    pad $92ca
    original $92ca,$92e3

; SD2IEC changes the two lines at 18,28,39,51 us. The first
; two pairs are inverted. Discard the unrelated CPU port bits.
receive:
    jsr window
    lda #11
    sta CPU_DATA
    lda #8
    sta CPU_DATA
    ; P4 may be high with the cassette disconnected. It is XORed
    ; into CLK samples 1 and 3. Cancel the stable level in bits 3 and 4.
    lda CPU_DATA
    and #$10
    beq :+
    ora #8
:   sta mask+1
    lda CPU_DATA
    and #$c0
    lsr
    lsr
    eor CPU_DATA
    lsr
    lsr
    lsr
    lsr
    tax
    lda CPU_DATA
    and #$c0
    lsr
    lsr
    eor CPU_DATA
    and #$f0
    ora decode,x
mask:
    eor #0
    rts
decode:
.repeat 16,n
    .byte 15 ^ (((n&1)<<3) | (n&6) | ((n&8)>>3))
.endrepeat

small:
    pha
    lda #4
    jsr send
    pla
    jmp sendBoundary
    pad $9331
    original $9331,$957a

transaction:
    sta op
    php
    sei
    cld
    lda $ff13
    pha
    ora #2
    sta $ff13
    tsx
    stx savedSP
    cpx #$97
    bcs :+
noSync:
    lda #NO_SYNC
    bne finish
:
    ldy curDrive
    lda _turboFlags,y
    and #$40
    bne active
    lda op
    beq success
    jsr start
    ldy curDrive
    lda #$c0
    sta _turboFlags,y
active:
    lda op
    bmi success
    beq quit
    cmp #TURBO_INIT
    beq success
    cmp #TURBO_LISTEN
    bcc disk
    lda #3
    jsr length
    lda op
    jsr send
    lda #$39
    jsr small
quit:
    lda #2
    jsr length
    lda #$20
    jsr small
    ldy curDrive
    lda op
    cmp #TURBO_LISTEN+16
    lda #$80
    bcc :+
    ora #$10
:   sta _turboFlags,y
success:
    lda #0
finish:
    tax
    pla
    sta $ff13
    plp
    txa
    rts
; load_geos dispatches the combined 1571 operations for all three models.
; Keep the 1541 bit timings selected by M-W.
disk:
    lda #4
    jsr length
    lda r1H
    jsr send
    lda r1L
    jsr send
    ldy #0
    sty mismatch
    lda op
    cmp #TURBO_WRITE
    beq write
    lda #$af
    jsr small
:   dey
    jsr receive
    ldx op
    cpx #4
    beq compare
    sta (r4),y
compare:
    eor (r4),y
    ora mismatch
    sta mismatch
    tya
    bne :-
    beq status
write:
    lda #5
    jsr send
    lda #$fe
    jsr sendBoundary
:   dey
    lda (r4),y
    jsr send
    tya
    bne :-
status:
    jsr sync
    jsr receive
    jsr sync
    jsr receive
    ldx #10
    stx CPU_DATA
    cmp #1
    beq :+
    adc #$1d               ; nonzero job status plus $1E (carry set)
    bne finish
:   lda mismatch
    beq success
    lda #WR_VER_ERR
    bne finish
releaseBus:
    lda #8
    sta CPU_DATA
    jmp noSync
mismatch = $9255
    pad $9668
    original $9668,$96a6
    jsr hold
    ldx #0
:   bit CPU_DATA
    bpl ready
    dex
    bne :-
    beq stall
sendBoundary:
    jsr send
sync:
    lda #8
    sta CPU_DATA
    ldx #0
:   bit CPU_DATA
    bmi ready
    dex
    bne :-
    inc ticks
    bne :-
stall:
    jmp timeout

ready:
    rts
changeUnit:
    .assert * = SD2IEC_CHANGE, lderror, "SD2IEC change unit vector"
    ora #TURBO_LISTEN
    jmp transaction
    pad $96d2
