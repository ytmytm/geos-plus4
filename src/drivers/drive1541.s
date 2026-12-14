; GEOS 1541 drive code, adapted from drv/drv1541.s in c128-geos-rom
; (GEOS by Berkeley Softworks, disassembly by Maciej Witkowiak and Michael Steil).
; The GEOS head, GCR and job routines below use 1541 DOS 325302-01+901229-05.
.setcpu "6502"
.include "../include/geos.inc"
.include "iec1541.inc"
.include "../include/device.inc"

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
    ; DOS IRQ $F9A2 latches write-protect transitions while turbo is off.
    lda enableShadow
    beq :+
    lsr $1c
    bcc :+
    jsr invalidate
:   PushB $49
    lda $180f
    and #$df
    sta $180f
    lda #0
    sta via
    sta $22
    sta $48
    ; Keep DATA low at block boundaries. M-E returns with CLK released.
    ldy #0
:   dey
    bne :-
    jsr busy
    lda #4
:   bit via
    beq :-
DriveLoop:
    jsr D_DUNK8
    LoadB $1805, $c0
idle:
    jsr sense
    lda #4
    bit via
    beq command
    bit $1805
    bmi idle
    dec $48
    bne DriveLoop
    jsr D_DUNK8_2
    jmp DriveLoop
command:
    ; The host sends a length byte and then the command in reverse.
    ldy #1
    jsr recv
    cmp #5
    bcs exitTurbo
    tay
    beq exitTurbo
    jsr recv
    cmp #$87                 ; private sensor query, no disk job
    bne :+
    jsr sense
    lda state
    ora enableShadow
    jsr sendOne
    lda #SHADOW_LOOKUP
    sta state
    jmp DriveLoop
:   cmp #$20
    beq exitTurbo
    cmp #$39
    bne block
    lda DDatas
    sta $77
    eor #$60
    sta $78
    bne DriveLoop
block:
    jsr D_DUNK8_1
    lda cmd
    cmp #$fe
    bne read
    lda cmd+1
    cmp #5
    beq write
    bne exitTurbo
read:
    ; Refresh the drive ID before the first physical read after insertion.
    lda $22
    bne :+
    jsr Drv_NewDisk
:   jsr readRetry
    lda $00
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
    bne status              ; busy returns X=2
write:
    jsr invalidate
    jsr Drv_WriteSec
status:
    lda #1
    jsr sendOne
    lda $00
    jsr sendOne
    jmp DriveLoop
exitTurbo:
    jsr waitClock
    LoadB $33, 0
    sta via
    jsr $f98f
    LoadB $1c0c, $ec
    PopB $49
    plp
    rts

; GEOS 1 MHz pair encoding from Drv_SendByte and Drv_RecvByte.
; The drive inputs invert the two IEC lines. Ignore VIA output bits.
upper:
    .byte $00,$80,$20,$a0,$40,$c0,$60,$e0
    .byte $10,$90,$30,$b0,$50,$d0,$70,$f0
nibbles:
    .byte $0f,$07,$0d,$05,$0b,$03,$09,$01
    .byte $0e,$06,$0c,$04,$0a,$02,$08,$00
    .assert >nibbles = >(*-1), lderror, "constant nibble timing"
sendOne:
    jsr sendByte
busy:
    ldx #2
    stx via
    rts
sendByte:
    tax
    lsr
    lsr
    lsr
    lsr
    sta $70
    txa
    and #15
    tax
    lda #4
    sta via
waitTrigger:
    bit via
    beq waitTrigger
    .assert >waitTrigger = >*, lderror, "seven-cycle CLK poll"
    bit via
    nop
    nop
    nop
    stx via
    txa
    asl
    and #15
    sta via
    ldx $70
    lda nibbles,x
    nop
    sta via
    nop
    asl
    and #15
    nop
    sta via
    rts

Drv_RecvWord:
    ldy #0
    sty dest+1
    lda #>buffer
    sta dest+2
    jsr recv
    lda #<cmd
    sta dest+1
    lda #>cmd
    sta dest+2
    rts
waitClock:
    lda #4
:   bit via
    bne :-
    rts
recv:
    jsr waitClock
    lda #0
    sta via
nextByte:
    lda #4
waitPair:
    bit via
    beq waitPair
    .assert >waitPair = >*, lderror, "seven-cycle CLK poll"
    nop
    nop
    nop
    lda via
    asl
    nop
    nop
    nop
    nop
    ora via
    and #15
    tax
    nop
    nop
    nop
    lda via
    asl
    pha
    lda $70
    pla
    ora via
    and #15
    ora upper,x
    dey
    bne dest
    ldx #2
    stx via
dest:
    sta cmd,y
    cpy #0
    beq done
    jsr waitClock
    jmp nextByte
done:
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

state: .byte SHADOW_RESET
sense:
    lda $1c00
    and #$10
    cmp $1e                 ; compare with the last DOS sensor sample
    sta $1e
    beq sensed
    lda #0
    sta $22
invalidate:
    lda #SHADOW_RESET
    sta state
sensed:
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
cmd: .word 0
DDatas: .word 0
    ; Round up to a whole number of the loader's M-W packets.
    .res (25-((*-DriveStart) .mod 25)) .mod 25, 0
