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
window = IEC_WINDOW

highPairs = IEC_PAIRS
lowPairs = IEC_PAIRS+16
decode = IEC_PAIRS+32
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

; Shared serial startup. The profile only selects the M-E entry and sensor.
start:
    lda _turboFlags,y
    and #$10
    beq :+
    tay                     ; parked at #16
:   lda BANK_SAVE
    ora #IEC_START
    ldx ACTIVE_KIND
    cpx #PROFILE_SD2IEC
    bcc :+
    ora #IEC_START_SD
:   jsr CALL_SERVICE
    tya                     ; Y=0 if DATA went low after M-E
    beq :+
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
length:
    pha
    jsr sync
    pla
    jmp sendBoundary
changeUnit:
    ; Accept GEOS slots and the temporary parking address.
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
.ifndef NATIVE
    pad $90d2
    jmp newDisk
    keep $90d5, $923e
.endif
newDisk = enter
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
op = IEC_STATE
savedSP = IEC_STATE+1
ticks = IEC_STATE+2
mismatch = IEC_STATE+3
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

; SD2IEC samples CLK/DATA at 15, 29, 43 and 59 us. Force TED slow
; clock for the transaction. Write the four pairs at cycles 7,18,31,44.
send:
    pha
    and #15
    tax
    pla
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
    bit op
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

.ifndef NATIVE
    pad $92b0
.endif
; GEOS callers may carry an error in X across ExitTurbo.
leave:
    stx previousX
    lda #TURBO_STOP
    jsr request
    bnex :+
    ldx previousX
:   rts
previousX = IEC_STATE+4
timeout:
    ldx savedSP
    txs
    jmp releaseBus
.ifndef NATIVE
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
.ifdef NATIVE
    bne request
.else
    jmp request
.endif
invalid:
    rts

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
small:
    pha
    lda #4
    jsr send
    pla
    jmp sendBoundary

.ifndef NATIVE
    pad $9331
    keep $9331, $957a
.endif
    .include "geos-iec.inc"
.ifdef NATIVE
    .assert _WriteBuff = $9118, lderror, "update ram-native.s"
    .assert _ReadBuff = $90b9, lderror, "update ram-native.s"
    .assert verify = $90aa, lderror, "update ram-native.s"
    .assert writeSector = $9120, lderror, "update ram-native.s"
    .assert readSector = $90c1, lderror, "update ram-native.s"
    .assert changeUnit = $9096, lderror, "update ram-native.s"
    .assert enter = $90b4, lderror, "update ram-native.s"
    .assert leave = $9102, lderror, "update ram-native.s"
    .out .sprintf("Native transport spare: %d", $2bd-(*-base))
    .res $2bd-(*-base), $ea
    .include "native-fs.inc"
    .res NATIVE_STATE-DISK_BASE-(*-base), $ea
    .res NATIVE_SIZE, 0
.else
    .out .sprintf("D64 spare: %d", $6d2-(*-base))
    pad $96d2
.endif
