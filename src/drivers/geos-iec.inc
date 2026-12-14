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
    ; Only uploaded drive code implements the sensor command. Its reply
    ; includes the original slot, even after a physical renumbering.
    cmp #VERIFY_BLOCK
    beq physical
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
    cpx #VERIFY_BLOCK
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
    cmp #SHADOW_FILL
    beq dispatch
    ldx ACTIVE_KIND
    cpx #PROFILE_SD2IEC
    bcs imageCache
    cmp #TURBO_WRITE
    beq ready
    lda #2
    jsr length
    lda #$87
    jsr small
    jsr lastByte
    jmp cacheReply
; Use the original slot as the cache owner after a DeskTop drive swap.
; SD2IEC has no sensor in GEOS mode. A write drops this owner's pages.
imageCache:
    ldy curDrive
    cmp #TURBO_WRITE
    lda SD_OWNER,y
    and #$83
    bcs :+
    ora #(SHADOW_IMAGE-SHADOW_RESET)
:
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
.ifdef NATIVE
    jsr delay               ; allow a 1581 seek and track cache refresh
.endif
    dex
    bne :-
    inc ticks
    bne :-
stall:
    jmp timeout

ready:
    rts
