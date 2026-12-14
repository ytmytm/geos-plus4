; GEOS 1541 drive code, adapted from drv/drv1541.s in c128-geos-rom
; (GEOS by Berkeley Softworks, disassembly by Maciej Witkowiak and Michael Steil).
; The GEOS head, GCR and job routines below use 1541 DOS 325302-01+901229-05.
.setcpu "6502"
.include "geos.inc"
.include "iec1541.inc"

via = $1800
buffer = $0700
.code
DriveStart:
    .assert * = TURBO_ENTRY, lderror, "M-E target"
    jmp start
enableShadow: .byte 0       ; set by the loader after the Hannes probe
start:
    php
    sei
    jsr invalidate
    PushB $49
    lda $180f
    and #$df
    sta $180f
    lda #0
    sta via
    sta $22
    sta $48
    jsr turnaround
    lda #1
    jsr sendByte
DriveLoop:
    jsr D_DUNK8
    ; Let the motor coast down on a long idle, as in GEOS 64.
    LoadB $1805, $c0
idle:
    jsr sense
    lda via
    and #5
    bne command
    bit $1805
    bmi idle
    dec $48
    bne DriveLoop
    jsr D_DUNK8_2
    jmp DriveLoop
command:
    jsr recvByte
    beq exitTurbo
    pha
    jsr D_DUNK8_1
    pla
    cmp #TURBO_LISTEN
    bcc :+
    sta $77                 ; DOS LISTEN and TALK addresses
    eor #$60
    sta $78
    jmp exitTurbo
:   cmp #TURBO_INIT
    bne block
    jsr invalidate
    jsr Drv_NewDisk
    jmp status
block:
    pha
    jsr recvByte
    sta DDatas
    jsr recvByte
    sta DDatas+1
    pla
    cmp #TURBO_WRITE
    beq write
    jsr cachedRead
    bcs DriveLoop
    lda $00
    cmp #1
    bne DriveLoop
    ldy #0
:   lda buffer,y
    jsr sendByte
    iny
    bne :-
    jmp DriveLoop
write:
    jsr invalidate
    jsr Drv_WriteSec
status:
    jsr report
    jmp DriveLoop
exitTurbo:
    jsr turnaround
    lda #1
    jsr sendByte
    LoadB $33, 0
    sta via
    jsr $f98f
    LoadB $1c0c, $ec
    PopB $49
    plp
    rts

report:
    jsr turnaround
    lda $00
    jmp sendByte
turnaround:
    ldx #64
:   dex
    bne :-
    rts

; One wire per bit value, acknowledge on the opposite wire. The VIA
; inverts the inputs. No fixed sampling interval across TED DMA.
sendByte:
    sta $73
    ldx #8
nextBit:
    lsr $73
    bcc zero
    lda #2
    sta via
    lda #4
:   bit via
    beq :-
    bne release
zero:
    lda #8
    sta via
    lda #1
:   bit via
    beq :-
release:
    lda #0
    sta via
:   lda via
    and #5
    bne :-
    dex
    bne nextBit
    rts

recvByte:
    ldx #8
nextInput:
    lda via
    and #5
    beq nextInput
    lsr
    ror $73
    cmp #2
    bcs ackZero
    lda #8
    sta via
    lda #1
:   bit via
    bne :-
    beq received
ackZero:
    lda #2
    sta via
    lda #4
:   bit via
    bne :-
received:
    lda #0
    sta via
    dex
    bne nextInput
    lda $73
    rts

Drv_RecvWord:
    ldy #0
:   jsr recvByte
    sta buffer,y
    iny
    bne :-
    rts

D_DUNK5:
	jsr D_DUNK12
	lda $22
	beq D_DUNK5_1
	ldx $00
	dex
	beq D_DUNK5_2
D_DUNK5_1:
	PushB $12
	PushB $13
	jsr Drv_NewDisk_1
	PopB $13
	tax
	PopB $12
	ldy $00
	cpy #$01
	bne D_DUNK5_41
	cpx $17
	bne D_DUNK5_5
	cmp $16
	bne D_DUNK5_5
	lda #0
D_DUNK5_2:
	pha
	lda $22
	ldx #$ff
	sec
	sbc DDatas
	beq D_DUNK5_4
	bcs D_DUNK5_3
	eor #$ff
	adc #1
	ldx #1
D_DUNK5_3:
	jsr D_DUNK6
	lda DDatas
	sta $22
	jsr Drv_NewDisk_6
D_DUNK5_4:
	pla
D_DUNK5_41:
	rts
D_DUNK5_5:
	LoadB $00, $0b
	rts

D_DUNK6:
	stx $4a
	asl
	tay
	lda $1c00
	and #$fe
	sta $70
	lda #$1e
	sta $71
D_DUNK6_1:
	lda $70
	add $4a
	eor $70
	and #%00000011
	eor $70
	sta $70
	sta $1c00
	lda $71
	jsr D_DUNK6_4
	lda $71
	cpy #5
	bcc D_DUNK6_2
	cmp #$11
	bcc D_DUNK6_3
	sbc #2
	bne D_DUNK6_3
D_DUNK6_2:
	cmp #$1c
	bcs D_DUNK6_3
	adc #4
D_DUNK6_3:
	sta $71
	dey
	bne D_DUNK6_1
	lda #$4b
D_DUNK6_4:
	sta $1805
	lda $1805
	bne *-3
	rts

Drv_NewDisk:
	jsr D_DUNK12
Drv_NewDisk_1:
	ldx $00
	dex
	beq Drv_NewDisk_2
	ldx #$ff
	lda #$01
	jsr D_DUNK6
	ldx #$01
	txa
	jsr D_DUNK6
	lda #$ff
	jsr D_DUNK6_4
Drv_NewDisk_2:
	LoadB $70, $04
Drv_NewDisk_3:
	jsr D_DUNK11
	ldx $18
	stx $22
	ldy $00
	dey
	beq Drv_NewDisk_5
	dec $70
	bmi Drv_NewDisk_4
	ldx $70
	jsr Drv_NewDisk_7
	sec
	bcs Drv_NewDisk_3
Drv_NewDisk_4:
	LoadB $22, 0
	rts
Drv_NewDisk_5:
	txa
Drv_NewDisk_6:
	jsr $f24b
	sta $43
Drv_NewDisk_7:
	lda $1c00
	and #$9f
	ora DTrackTab,x
Drv_NewDisk_8:
	sta $1c00
	rts

D_DUNK8:
	lda #$f7
	bne D_DUNK8_3
D_DUNK8_1:
	lda #$08
	ora $1c00
	bne Drv_NewDisk_8
D_DUNK8_2:
	LoadB $20, 0
	LoadB $3e, $ff
	lda #$fb
D_DUNK8_3:
	and $1c00
	jmp Drv_NewDisk_8

DTrackTab:
	.byte $00, $20, $40, $60

D_DUNK9:
	tax
	bbrf 7, $20, D_DUNK9_0
	jsr D_DUNK12_1
	LoadB $20, $20
	ldx #0
D_DUNK9_0:
	cpx $22
	beq D_DUNK9_1
	jsr Drv_NewDisk_2
	cmp #1
	bne D_DUNK9_1
	ldy $19
	iny
	cpy $43
	bcc @X
	ldy #0
@X:	sty $19
	LoadB $45, 0
	LoadW $32, $0018
	jsr D_DUNK11_1
D_DUNK9_1:
	rts

Drv_WriteSec:
	jsr D_DUNK5
	ldx $00
	dex
	bne D_DUNK10_1
	jsr D_DUNK9
D_DUNK10_1:
	jsr Drv_RecvWord
	lda #$10
	bne D_DUNK10_2
Drv_ReadSec:
	jsr D_DUNK5
	lda #0
D_DUNK10_2:
	ldx $00
	dex
	beq D_DUNK11_0
	rts

D_DUNK11:
	lda #$30
D_DUNK11_0:
	sta $45
	lda #>DDatas
	sta $33
	lda #<DDatas
	sta $32
D_DUNK11_1:
	LoadB $31, 7
	tsx
	stx $49
	ldx #1
	stx $00
	dex
	stx $3f
	LoadB $1c0c, $ee
	lda $45
	cmp #$10
	beq D_DUNK11_3
	cmp #$30
	beq D_DUNK11_2
	jmp $f4ca
D_DUNK11_2:
	jmp $f3b1
D_DUNK11_3:
	jsr $f5e9
	sta $3a
	lda $1c00
	and #$10
	bne D_DUNK11_4
	lda #$08
	bne D_DUNK11_9
D_DUNK11_4:
	jsr $f78f
	jsr $f510
	ldx #9
D_DUNK11_5:
	bvc D_DUNK11_5
	clv
	dex
	bne D_DUNK11_5
	lda #$ff
	sta $1c03
	lda $1c0c
	and #$1f
	ora #$c0
	sta $1c0c
	lda #$ff
	ldx #5
	sta $1c01
	clv
D_DUNK11_6:
	bvc D_DUNK11_6
	clv
	dex
	bne D_DUNK11_6
	ldy #$bb
D_DUNK11_7:
	lda $0100,y
	bvc *
	clv
	sta $1c01
	iny
	bne D_DUNK11_7
D_DUNK11_8:
	lda ($30),y
	bvc *
	clv
	sta $1c01
	iny
	bne D_DUNK11_8
	bvc *
	lda $1c0c
	ora #$e0
	sta $1c0c
	LoadB $1c03, 0
	sta $50
	lda #1
D_DUNK11_9:
	sta $00
	rts

D_DUNK12:
	lda $20
	and #$20
	bne D_DUNK12_3
	jsr $f97e
D_DUNK12_1:
	ldy #$80
D_DUNK12_2:
	dex
	bne D_DUNK12_2
	dey
	bne D_DUNK12_2
	sty $3e
D_DUNK12_3:
	LoadB $48, $ff
	rts

; Only the currently running server owns the eight Hannes pages.
; A blocked write-protect sensor during removal cancels all tags.
sense:
    lda $1c00
    and #$10
    bne sensed
invalidate:
    ldx #7
    lda #0
:   sta tracks,x
    dex
    bpl :-
    lda #0
sensed:
    rts
cachedRead:
    cmp #TURBO_READ          ; verify always reaches the medium
    bne uncached
    lda enableShadow
    beq uncached
    jsr sense
    beq uncached
    lda DDatas+1
    and #7
    tax
    lda DDatas
    cmp tracks,x
    bne miss
    lda DDatas+1
    cmp sectors,x
    bne miss
    clc
    txa
    adc #$f4
    pha
    jsr turnaround
    pla
    jsr sendByte
    sec
    rts
miss:
    txa
    pha
    jsr readRetry
    pla
    tax
    lda $00
    cmp #1
    bne error
    lda DDatas
    sta tracks,x
    lda DDatas+1
    sta sectors,x
    txa
    clc
    adc #$74
    pha
    jsr turnaround
    pla
    jsr sendByte
    clc
    rts
uncached:
    jsr readRetry
    lda $00
    cmp #1
    beq sendResult
error:
    jsr invalidate
sendResult:
    jsr report
    clc
    rts
; After insertion the first seek can report NO SYNC. Retry once with
; the same ID check as the normal recovery path. Never retry a write.
readRetry:
    jsr Drv_ReadSec
    lda $00
    cmp #3
    bne :+
    jmp Drv_ReadSec
:   rts
tracks: .res 8,0
sectors: .res 8,0
DDatas: .word 0
    ; Round up to a whole number of the loader's M-W packets.
    .res (25-((*-DriveStart) .mod 25)) .mod 25, 0
