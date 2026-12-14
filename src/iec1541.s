; GEOS D64 overlay for the Plus/4 and the resident 1541 turbo server.
.setcpu "6502"
.include "geos.inc"
.include "iec1541.inc"
; Only host-side operations. Verify uses TURBO_READ on the wire.
checkParams = $956c         ; shared D64 track check
VERIFY_BLOCK = 4
ENTER_ONLY = $ff
.code
base:
.macro keep first, last
    .assert *-base = first-DISK_BASE, error, "D64 code offset"
    .incbin "build/tcbm2sd.overlay", first-DISK_BASE, last-first
.endmacro
.macro pad target
    .res target-DISK_BASE-(*-base), $ea
.endmacro
    keep DISK_BASE, $9004
    .word leave, leave, enter, changeUnit, newDisk
    keep $900e, $9012
    .word verify
    keep $9014, $904d

; The Plus/4 318004-05 serial routines run only during M-E.
gateway:
    sta $ff3e
    jsr $ffff
    sei
    sta $ff3f
    rts
gateSize = *-gateway
savedGate: .res gateSize
savedZp: .res $1b
.macro serial target
    ldx #<target
    stx $0104
    ldx #>target
    stx $0105
    jsr $0100
.endmacro
execute:
    ; A parked drive still belongs to a valid GEOS slot.
    ldy curDrive
    lda _turboFlags,y
    and #$10
    bne :+
    tya
:
    serial $e156
    lda #$6f
    serial $e1f7
    ldy #0
:   lda command,y
    serial $e21d
    iny
    cpy #5
    bne :-
    serial $e23d
    rts
command: .byte "M-E"
    .word TURBO_ENTRY
    pad $90d2
    jmp newDisk
    keep $90d5, $923e
newDisk:
    lda #TURBO_INIT
    bne request
verify:
    jsr checkParams
    bcc :+
    lda #VERIFY_BLOCK
    bne request
:   rts
enter:
    lda #ENTER_ONLY
request:
    jmp transaction
op: .byte 0
bits: .byte 0
savedSP: .byte 0
ticks: .word 0
renumber:
    ora #TURBO_LISTEN
    jmp request
    pad $925e
    keep $925e, $9270
    lda #TURBO_READ
    bne request

; Pull DATA low for one, CLK low for zero. Wait for the peer to
; acknowledge on the other wire before releasing our own output.
send:
    sta bits
    ldx #8
nextBit:
    lsr bits
    bcc zero
    lda #9
    sta CPU_DATA
:   bit CPU_DATA
    bvc release
    jsr tick
    jmp :-
zero:
    lda #10
    sta CPU_DATA
:   bit CPU_DATA
    bpl release
    jsr tick
    jmp :-
release:
    lda #8
    sta CPU_DATA
:   lda CPU_DATA
    and #$c0
    cmp #$c0
    beq :+
    jsr tick
    jmp :-
:   dex
    bne nextBit
    rts

; GEOS callers may carry an error in X across ExitTurbo.
leave:
    stx previousX
    lda #TURBO_STOP
    jsr request
    bnex :+
    ldx previousX
:   rts
previousX: .byte 0
    pad $92ca
    rts
    keep $92cb, $92d8
    jsr checkParams
    bcc invalid
    lda #TURBO_WRITE
    jmp request
invalid:
    rts

receive:
    ldx #8
nextInput:
    bit CPU_DATA
    bpl one
    bvc :+
    jsr tick
    jmp nextInput
:   clc
    lda #9
    sta CPU_DATA
:   bit CPU_DATA
    bvs received
    jsr tick
    jmp :-
one:
    sec
    lda #10
    sta CPU_DATA
:   bit CPU_DATA
    bmi received
    jsr tick
    jmp :-
received:
    ror bits
    lda #8
    sta CPU_DATA
    dex
    bne nextInput
    lda bits
    rts
changeUnit:
    cmp #16
    beq park
    cmp #8
    bcc reject
    cmp #12
    bcs reject
park:
    jmp renumber
reject:
    ldx #DEV_NOT_FOUND
    rts
    pad $9331
    keep $9331, $957a

transaction:
    sta op
    php
    sei
    cld
    tsx
    stx savedSP
    lda #0
    sta ticks
    sta ticks+1
    ldy curDrive
    lda _turboFlags,y
    and #$40
    bne active
    lda op
    beq success
    lda _turboFlags,y
    bpl unavailable
    cpx #$30
    bcc unavailable
    jsr start
    cmp #1
    beq :+
    jmp failed
:   ldy curDrive
    lda #$c0
    sta _turboFlags,y
active:
    lda op
    bmi success
    cmp #VERIFY_BLOCK
    bne :+
    lda #TURBO_READ
:   jsr send
    lda op
    beq stop
    cmp #TURBO_LISTEN
    bcs stop
    cmp #TURBO_INIT
    beq status
    lda r1L
    jsr send
    lda r1H
    jsr send
    lda op
    cmp #TURBO_WRITE
    bne read
    ldy #0
:   lda (r4),y
    jsr send
    iny
    bne :-
status:
    jsr receive
    jmp result
stop:
    jsr receive
    cmp #1
    bne failed
    ldy curDrive
    lda op
    cmp #TURBO_LISTEN+16
    lda #$80
    bcc :+
    ora #$10
:   sta _turboFlags,y
    bne success
unavailable:
    lda #DEV_NOT_FOUND
    bne finish
result:
    cmp #1
    beq success
    clc
    adc #$1e
    jmp finish
success:
    lda #0
finish:
    tax
    plp
    txa
    rts
failed:
    lda #NO_SYNC
    bne finish
read:
    jsr receive
    cmp #1
    bne result
    ldy #0
    lda op
    cmp #VERIFY_BLOCK
    beq compare
:   jsr receive
    sta (r4),y
    iny
    bne :-
    beq success
compare:
    lda #0
    sta mismatch
:   jsr receive
    eor (r4),y
    ora mismatch
    sta mismatch
    iny
    bne :-
    cmp #0
    beq success
    lda #WR_VER_ERR
    bne finish
mismatch: .byte 0

start:
    lda $ff0a
    pha
    and #1
    sta $ff0a
    ldx #gateSize-1
:   lda $0100,x
    sta savedGate,x
    lda gateway,x
    sta $0100,x
    dex
    bpl :-
    ldx #$1a
:   lda STATUS,x
    sta savedZp,x
    dex
    bpl :-
    lda #0
    sta STATUS
    sta $94
    sta $a6
    jsr execute
    ldx #$1a
:   lda savedZp,x
    sta STATUS,x
    dex
    bpl :-
    ldx #gateSize-1
:   lda savedGate,x
    sta $0100,x
    dex
    bpl :-
    pla
    sta $ff0a
    lda #8
    sta CPU_DATA
    jmp receive

; Limit stalled polls across a transaction. No KERNAL call or ROM mapping
; is outstanding when tick runs. Preserve carry for the receive shift.
tick:
    inc ticks
    bne :+
    inc ticks+1
    bne :+
    ldx savedSP
    txs
    LoadB CPU_DATA, 8
    ldy curDrive
    lda #0
    sta _turboFlags,y
    jmp failed
:   rts
    pad $96d2
