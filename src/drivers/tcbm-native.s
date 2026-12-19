; Native 1571/1581 filesystem with the parallel U0 block protocol.
; The installer supplies $904C..$90A3 from the D64 transport, including
; the port selector at $90A2. No KERNAL device lookup after a slot swap.
.setcpu "6502"
.include "../include/geos.inc"
.code
base:
.macro at target
    .res target-DISK_BASE-(*-base), $ea
.endmacro
port = $90a2
sendCommand = $904d
checkParams = $92bd
    at $90a4
command:
    .byte "U0",0,0,0,1
    at $90aa
    jmp write
    at $90b4
    ldx #0
    rts
    at $90b9
    LoadW r4, diskBlkBuf
read:
    jsr checkParams
    bcc invalid
    lda #0
    jsr send
    sta $fec3,x
    sta $fec0,x
    jsr first
    bcs invalid
pair:
    lda $fec0,x
    sta (r4),y
    iny
    lda #$40
    sta $fec2,x
:   lda $fec2,x
    bpl :-
    lda $fec0,x
    sta (r4),y
    iny
    lda #0
    sta $fec2,x             ; acknowledge byte 256 before restoring idle DAV
    tya
    beq finish
:   lda $fec2,x
    bmi :-
    bpl pair
invalid:
    rts
    at $9102
    rts
    at $9118
    LoadW r4, diskBlkBuf
write:
    jsr checkParams
    bcc invalid
    lda #2
    jsr send
    tay
    lda (r4),y
    sta $fec0,x
    jsr first
    bcs invalid
odd:
    iny
    lda (r4),y
    sta $fec0,x
    lda #$40
    sta $fec2,x
:   lda $fec2,x
    bpl :-
    iny
    beq finish
    lda (r4),y
    sta $fec0,x
    lda #0
    sta $fec2,x
:   lda $fec2,x
    bmi :-
    bpl odd
finish:
    lda #0
    sta $fec0,x
    lda #$ff
    sta $fec3,x
    lda #$40
    sta $fec2,x
    ldx #0
    rts
send:
    sta command+2
    MoveW r1, command+3
    LoadW $8b, command
    ldy #6
    jsr sendCommand
    ldx port
    lda #0
    rts

; The browser can accept a command without starting a data phase.
first:
    lda #0
    sta $fec2,x
    tay
    sty rounds
poll:
    lda $fec2,x
    bpl ready
    dey
    bne poll
    dec rounds
    bne poll
    jsr finish
    ldx #NO_SYNC
    sec
    rts
ready:
    ldy #0
    clc
    rts
rounds: .byte 0
.assert read = $90c1 .and write = $9120, lderror, "native sector ABI"
.assert * <= $92bd, lderror, "native transport size"
