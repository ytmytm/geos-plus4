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
    asl                     ; active in N, resident in C
    bmi active
    lda op
    beq success
    bcs :+
    lda #DEV_NOT_FOUND
    bne finish
:   jsr start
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
    ; Only an uploaded 1541 implements the sensor command. Its reply
    ; includes the original slot, even after a physical renumbering.
    cmp #TURBO_READ
    bne physical
    jsr cache
    bne success
physical:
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
    cmp #1
    bne stall
    jsr sync
    jsr lastByte
    cmp #1
    beq :+
    adc #$1d               ; nonzero job status plus $1E (carry set)
    bne finish
:   lda mismatch
    bne mismatchError
    lda op
    cmp #TURBO_READ
    bne completed
    lda #SHADOW_FILL
    jsr cache
completed:
    jmp success
mismatchError:
    lda #WR_VER_ERR
    jmp finish
cache:
    ldx SHADOW_MODE
    beq ready
    ldx ACTIVE_KIND
    cpx #PROFILE_SD2IEC
    beq ready
    cmp #SHADOW_FILL
    beq dispatch
    lda #2
    jsr length
    lda #$87
    jsr small
    jsr lastByte
    jmp cacheReply
dispatch:
    jmp SHADOW_CALL
sendBoundary:
    jsr send
    nop                     ; let the VIA pull DATA low after the last pair
sync:
    ldx #8
    stx CPU_DATA
    stx ticks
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
    cmp #16
    beq park
    tax
    and #$fc
    cmp #8
    beq :+
    ldx #DEV_NOT_FOUND
    rts
:   txa
park:
    ora #TURBO_LISTEN
    jmp transaction
    .out .sprintf("GEOS link spare: %d", $6d2-(*-base))
    pad $96d2
