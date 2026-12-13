; Read-only IEC D64 overlay. Retain the checked GEOS directory and BAM code.
.setcpu "6502"
.include "geos.inc"
.code
base:
.macro keep first, last
    .assert *-base = first-DISK_BASE, error, "D64 code offset"
    .incbin "build/tcbm2sd.overlay", first-DISK_BASE, last-first
.endmacro
.macro pad target
    .res target-DISK_BASE-(*-base), $ea
.endmacro
    keep DISK_BASE, $900a
    .word reject
    keep $900c, $904d

; The Plus/4 318004-05 serial routines bypass the parallel port selector.
; The KERNAL can execute CLI. Mask TED interrupt sources during the call.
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
listen:
    lda curDrive
    serial $e156
    rts
secondary:
    serial $e1f7
    rts
send:
    serial $e21d
    rts
unlisten:
    serial $e23d
    rts
reject:
    ldx #WR_PR_ON
    rts
    pad $90d2
    keep $90d2, $923e
command:
    .byte "U1:2 0 "
track:  .byte "00 "
sector: .byte "00"
commandEnd:
decimal:
    ldx #'0'
:   cmp #10
    bcc :+
    sbc #10
    inx
    bne :-
:   ora #'0'
    rts
    pad $925e
    keep $925e, $9270
    jmp readSector
talk:
    pha
    lda curDrive
    serial $e153
    pla
    serial $e203
    rts
receive:
    serial $e252
    rts
untalk:
    serial $e22f
    rts
    pad $92ca
    rts
    keep $92cb, $92d8
    jmp reject
transfer:
    jsr listen
    lda STATUS
    bne missing
    lda #$f2
    jsr secondary
    lda #'#'
    jsr send
    jsr unlisten
    jsr listen
    lda #$6f
    jsr secondary
    ldy #0
:   lda command,y
    jsr send
    iny
    cpy #commandEnd-command
    bne :-
    jsr unlisten
    jmp checkStatus
missing:
    ldx #DEV_NOT_FOUND
    rts
    pad $9331
    keep $9331, $957a

readSector:
    tsx
    cpx #$30
    bcc missingStack
    php
    sei
    cld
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
    lda #0
:   lda STATUS,x
    sta savedZp,x
    dex
    bpl :-
    lda #0
    sta STATUS
    sta $94
    sta $a6
    lda r1L
    jsr decimal
    stx track
    sta track+1
    lda r1H
    jsr decimal
    stx sector
    sta sector+1
    jsr transfer
    txa
    pha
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
    tax
    pla
    sta $ff0a
    plp
    txa
    rts

missingStack:
    ldx #DEV_NOT_FOUND
    rts

checkStatus:
    lda #$6f
    jsr talk
    jsr receive
    sta error
    jsr receive
    sta error+1
:   jsr receive
    cmp #13
    beq :+
    lda STATUS
    beq :-
:   jsr untalk
    lda error
    cmp #'0'
    bne bad
    cmp error+1
    bne bad
    lda #0
    sta STATUS
    lda #$62
    jsr talk
    ldy #0
:   jsr receive
    sta (r4),y
    iny
    beq readEnd
    lda STATUS
    beq :-
readEnd:
    jsr untalk
    cpy #0
    bne bad
    lda STATUS
    and #$bf
    bne bad
    beq close
bad:
    lda #NO_SYNC
close:
    pha
    jsr listen
    lda #$e2
    jsr secondary
    jsr unlisten
    pla
    tax
    rts
error: .word 0
    pad $96d2
