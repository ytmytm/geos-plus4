; GEOS IEC overlays. D64 keeps the shared binary routines at fixed offsets.
; The native D71 and D81 builds link their own geometry after the transport.
.setcpu "6502"
.include "../include/geos.inc"
.include "iec1541.inc"
.include "../hannes/hannes.inc"
.include "../include/device.inc"
; Verify bypasses the sector cache.
.ifndef NATIVE
checkParams = $956c         ; shared D64 track check
.endif
VERIFY_BLOCK = 4
ENTER_ONLY = $ff
.code
base:
.ifdef NATIVE
    .word $97dd, $97dd, leave, leave, enter, changeUnit, newDisk
    .word readSector, writeSector, verify, __OpenDisk, readSector, writeSector
    .word __GetDirHead, __PutDirHead, __GetFreeDirBlk, __CalcBlksFree
    .word __FreeBlock, __SetNextFree, __FindBAMBit, __NxtBlkAlloc
    .word __BlkAlloc, __ChkDkGEOS, __SetGEOSDisk
    jmp _Get1stDirEntry
    jmp _GetNxtDirEntry
    jmp _GetBorder
    jmp _AddDirBlock
    jmp _ReadBuff
    jmp _WriteBuff
    jmp newDisk
    jmp newDisk
    .assert *-base = $48, error, "Plus/4 Add2 slot"
    jmp $96d2
borderFlag: .byte 0
.else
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
.endif
.ifdef NATIVE
; The $0100 gateway runs with IRQ masked and uses the Plus/4 318004-05 serial routines for M-E.
gateway:
    jsr SELECT_ROM_AT_BORDER
    sta $ff3e
    jsr $e156
    lda #$6f
    jsr $e1f7
    ldy #0
:   lda $0100+command-gateway,y
    jsr $e21d
    iny
    cpy #5
    bne :-
    jsr $e23d
    sei
    sta $ff3f
    rts
command: .byte "M-E"
    .word TURBO_ENTRY
gateSize = *-gateway
listenUnit: .byte 0
; Save the original stack-page contents before installing the gateway.
runGate:
    ldy #0
:   lda $0100,y
    pha
    lda gateway,y
    sta $0100,y
    iny
    cpy #gateSize
    bne :-
    lda listenUnit
    jsr $0100                ; X=0 selects system ROM
    ldx #gateSize-1
:   pla
    sta $0100,x
    dex
    bpl :-
    rts
    .res $97-(*-base), $ea  ; preserve the RAM driver entry points
.else
start:
    lda _turboFlags,y
    and #$10
    beq :+
    tay                     ; parked at #16
:   lda BANK_SAVE
    and #3
    ora #IEC_START
    ldx ACTIVE_KIND
    cpx #PROFILE_SD2IEC
    bne :+
    ora #IEC_START_SD
:   jsr CALL_SERVICE
    lda #10
    sta CPU_DATA
    ldx #0
:   bit CPU_DATA
    bpl :+
    dex
    bne :-
badReply:
    jmp timeout
:   rts
releaseBus:
    ldy curDrive
    lda #0
    sta _turboFlags,y
    lda #8
    sta CPU_DATA
    jmp noSync
cacheReply:
    ; Keep a damaged reply out of the Hannes swap-file command range.
    tax
    and #$ec
    cmp #SHADOW_RESET
    bne badReply
    txa
    jmp SHADOW_CALL
lastByte:
    jsr receive
    ldx #10
    stx CPU_DATA
    rts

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
    jmp newDisk
    keep $90d5, $923e
.endif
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
ticks: .byte 0
.ifndef NATIVE
mismatch: .byte 0
length:
    pha
    jsr sync
    pla
    jmp sendBoundary
.else
    .byte 0
renumber:
    ora #TURBO_LISTEN
    jmp request
.endif
.ifndef NATIVE
    pad $925e
    keep $925e, $9270
.else
_ReadBuff:
    LoadW r4, diskBlkBuf
readSector:
    jsr checkParams
    bcc invalid
.endif
    lda #TURBO_READ
    bne request

.ifndef NATIVE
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
.else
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

.endif
; GEOS callers may carry an error in X across ExitTurbo.
leave:
    stx previousX
    lda #TURBO_STOP
    jsr request
    bnex :+
    ldx previousX
:   rts
previousX: .byte 0
.ifndef NATIVE
timeout:
    ldx savedSP
    txs
    jmp releaseBus
    pad $92ca
    rts
    keep $92cb, $92d8
.else
_WriteBuff:
    LoadW r4, diskBlkBuf
writeSector:
.endif
    jsr checkParams
    bcc invalid
    lda #TURBO_WRITE
    jmp request
invalid:
    rts

.ifndef NATIVE
; SD2IEC changes the two lines at 18,28,39,51 us. The first
; two pairs are inverted. Discard the unrelated CPU port bits.
receive:
    jsr window
    lda #11
    sta CPU_DATA
    nop                     ; cover the entire 1541 seven-cycle CLK poll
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
    keep $9331, $957a
    .include "geos-iec.inc"
.else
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
transaction:
    sta op
    php
    sei
    cld
    tsx
    cpx #$98
    bcs :+
unavailable:
    plp
    jmp reject
:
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
    jsr start
    cmp #1
    bne failed
    ldy curDrive
    lda #$c0
    sta _turboFlags,y
active:
    lda op
    bmi success
    jsr send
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
result:
    cmp #1
    beq success
    clc
    adc #$1e
    bne finish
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
    bpl normal
    jsr SHADOW_CALL
    tya
    jsr send
    cpy #0
    bne success
    jsr receive
normal:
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
    lda SHADOW_MODE
    beq success
    lda #SHADOW_FILL
    jsr SHADOW_CALL
    beq success
compare:
    sty mismatch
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
    ldx #$1a
:   lda STATUS,x
    pha
    dex
    bpl :-
    lda #0
    sta STATUS
    sta $94
    sta $a6
    ldy curDrive
    lda _turboFlags,y
    and #$10
    bne :+
    tya
:   sta listenUnit
    ldx #0
    jsr runGate
    ldx #0
:   pla
    sta STATUS,x
    inx
    cpx #$1b
    bne :-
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
    ; The shared Hannes replacement keeps all native transport targets.
    .assert newDisk = $9097 .and verify = $909b .and enter = $90a5, lderror, "RAM entry"
    .assert _ReadBuff = $90b4 .and readSector = $90bc .and leave = $9101, lderror, "RAM read"
    .assert _WriteBuff = $9111 .and writeSector = $9119 .and changeUnit = $915e, lderror, "RAM write"
    .assert * = $92bd, lderror, "native FS boundary"
    .include "native-fs.inc"
    .out .sprintf("Native overlay free: %d", NATIVE_STATE-DISK_BASE-(*-base))
    .res NATIVE_STATE-DISK_BASE-(*-base), $ea
    .res NATIVE_SIZE, 0
    .assert *-base = $6d2, error, "native state overlaps Add2"
.endif
