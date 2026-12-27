; GEOS 3.53 boot test with one C0/C1/C2 image in VICE.
.setcpu "6502"
.include "../include/geos.inc"
.include "../include/device.inc"
.import __BRIDGE_LOAD__, __BRIDGE_SIZE__
.import __PROBE_LOAD__, __PROBE_SIZE__

.import __MENU_LOAD__, __MENU_RUN__, __MENU_SIZE__
    .include "../input/layout.inc"
inputWidth = 19
.segment "START"
    jmp install
    jmp start
    .byte 9, "CBM"
    .assert * = ROM_SWITCH, lderror, "ROM driver entry"
.ifdef MAGIC
    jmp magicSwitch
.else
    jmp switchDriver
magicUpload = transfer
.endif

; Phoenix sets $FB. Use the same SYS locations as Parobek.
install:
    lda $fb
    and #3
    tax
    dex
    stx $76                 ; KEY index (0=F1, 1=F2, 2=F3)
    ldy sysOffset,x
    ldx #0
:   lda stub,x
    sta $05f5,y
    iny
    inx
    cpx #stubEnd-stub
    bne :-
    lda $fb
    sta $05f5-stubEnd+stub+2,y

    ldx $76
    ldy keyOffset,x
    ldx #0
:   lda keys,y
    sta $0340,x
    iny
    inx
    cpx #13
    bne :-
    stx $05f2               ; text length
    lda #$40
    sta $22
    lda #$03
    sta $23
    lda #$07                 ; keep IRQs masked during the ROM scan
    sta $05f4
    lda #$49
    sta $05f0
    lda #$ff
    sta $05f1
    lda $fb
    ldx #0
    jsr $fcfa               ; BASIC KEY via $FF49, return to Phoenix
    sei
    LoadB $05f0, $d2        ; CHROUT via the same system ROM trampoline
    ldy #0
:   lda greeting,y
    beq showKey
    jsr printChar
    iny
    bne :-
showKey:
    lda $fb
    and #3
    ora #'0'
    jsr printChar
    lda #13
printChar:
    sta $05f2
    tya
    pha
    LoadB $05f4, 7
    lda $fb
    ldx #0
    jsr $fcfa
    sei
    pla
    tay
    rts
greeting: .byte " GEOS 3.53 ON KEY F"
; The zero offset for C0 also terminates the greeting.
sysOffset: .byte 0,1578-1525,1546-1525
keyOffset: .byte 0,13,26
keys: .byte "SYS1525: GEOS","SYS1578: GEOS","SYS1546: GEOS"
stub:
    sei
    ldx #0                  ; patch the selector in RAM
    sta $fdd0,x
    stx $fb
    jmp $8003
stubEnd:
    .assert $05f5+stubEnd-stub <= $0600, error, "SYS stub overlaps request"

start:
    cld
    ; The SYS stub, zero page and stack are common. Select home before
    ; staging anything above $0FFF, even after a reset in another bank.
    LoadB HANNES_REG, HANNES_RESET
    ldx #<__BRIDGE_SIZE__
:   lda __BRIDGE_LOAD__-1,x
    sta bridge-1,x
    dex
    bne :-
    lda $fb
    sta selectBank+1
.export prepareVideo, stageSystem, restoreVideo
prepareVideo:
    ; TED would fetch glyphs from the cartridge until system ROM returns.
    lda $ff06
    and #$ef
    sta $ff06
    ; Save BASIC's screen before staging code over its text and color RAM.
    lda $ff14
    pha
    lda $ff15
    pha
    lda $ff19
    pha
    jsr clearSetup
stageSystem:
    jsr copySystem
    jmp detectDrives

clearSetup:
    ldx #0
:   lda #$20
    .repeat 4, page
        sta screen+page*256,x
    .endrepeat
    lda #$71
    .repeat 4, page
        sta colors+page*256,x
    .endrepeat
    inx
    bne :-
    lda #6
    sta $ff19
    lda #0
    sta $ff15
    rts
; Copy whole pages and the remaining bytes from ROM to RAM underneath it.
.macro copy source, dest, length, routine
    lda #<source
    sta $02
    lda #>source
    sta $03
    lda #<dest
    sta $04
    lda #>dest
    sta $05
    ldx #>length
    lda #<length
    .ifnblank routine
        jsr routine
    .else
        jsr transfer
    .endif
.endmacro

transfer:
    sta $06
    ldy #0
:   lda ($02),y
    sta ($04),y
    iny
    bne :-
    inc $03
    inc $05
    dex
    bne :-
    ldy $06
    beq done
:   dey
    lda ($02),y
    sta ($04),y
    tya
    bne :-
done:
    rts

.segment "START"
copySystem:
    lda #PROFILE_T71A
    jsr ROM_SWITCH          ; stage the U0 probe under ROM
    copy __MENU_LOAD__, __MENU_RUN__, __MENU_SIZE__
    copy __PROBE_LOAD__, probe, __PROBE_SIZE__
    .assert systemEnd-system <= $4b06-$1001, error, "startup SFX overlaps staged 1571 code"
    copy drive1571, $4b06, (end1571-drive1571), magicUpload
    copy drive1581, $7b06, (end1581-drive1581), magicUpload
    copy drive1541, $5306, (driveEnd-drive1541), magicUpload
    copy tdisk, $5c06, 500, magicUpload
    copy system, $1001, (systemEnd-system)
    rts

; RESUME calls this address from the same packed startup in both builds.
stageKernel:
.ifdef MAGIC
    ldx #1
    stx magicReg
.endif
    copy kernelSFX, $2001, (kernelEnd-kernelSFX)
.ifdef MAGIC
    jmp magicHome

    .include "magic.inc"
.else
    rts
.endif
    .include "warm.s"
.segment "START"

; Called from the stack-page trampoline with IRQs masked. Copy exactly
; $06D2 bytes under ROM without changing GEOS registers in zero page.
; Copy a range with a final overlapping page when needed.
.macro overlaySpan source, dest, length
    .repeat (length / 256), page
        lda source+page*256,x
        sta DISK_BASE+dest+page*256,x
    .endrepeat
    .if length .mod 256
        lda source+length-256,x
        sta DISK_BASE+dest+length-256,x
    .endif
.endmacro

; Called through the regular stack-page gate. Keep our low ROM and
; select the system KERNAL above $C000 for the serial routines.
startSerial:
    pha
    and #3
    tax
    sta $fdd0,x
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
    tya
    jsr $e156
    lda #$6f
    jsr $e1f7
    tsx
    lda $011d,x             ; command below TED mask and 27 serial bytes
    ldy #0
    cmp #IEC_START_SD
    bcc :+
    ldy #5
:   lda execCommand,y
    jsr $e21d
    iny
    cpy #5
    beq :+
    cpy #10
    bne :-
:   jsr $e23d
    sei
    ldx #0
:   pla
    sta STATUS,x
    inx
    cpx #$1b
    bne :-
    pla
    sta $ff0a
    pla
    lda #10
    sta CPU_DATA
    ldy #0
:   bit CPU_DATA
    bpl :+
    dey
    bne :-
    iny                     ; report timeout through callService
    bne :++
:   ldy #0
:   ldx #0                  ; callService restores its saved stack bytes
    rts
execCommand:
    .byte "M-E",0,3,"M-E"
    .word SD2IEC_EXEC
    .assert * <= $c000, lderror, "serial gateway must execute from low ROM"

    .segment "DRIVERS"
    .include "printer.inc"
    .segment "START"
switchDriver:
    cmp #FETCH_PRINTER
    bcc profileCommand
    cmp #CLEAR_KERNEL
    bcs :+
    jmp printerTransfer
:   bne :+
    jmp clearKernel
:
    ldx #$4c
copyDialog:
    lda desktopDialog,x
    sta APP_RAM,x
    dex
    bpl copyDialog
    LoadW r0, APP_RAM
    inx
    rts
profileCommand:
    cmp #PROFILE_T71A
    bcc :+
    cmp #PROFILE_T81B+1     ; IEC commands begin at $15 (C0)
    bcs startSerialFar
    jmp installTCBM
startSerialFar:
    jmp startSerial
:
    cmp #PROFILE_SD2IEC
    bcc :+
    beq select1541
    sbc #PROFILE_SD71-PROFILE_1571
:
    cmp #PROFILE_RAM71
    bcc :+
    jmp installLargeRAM
:   cmp #PROFILE_1571
    bne :+
    jmp install1571
:   cmp #PROFILE_1581
    bne :+
    jmp install1581
:
    cmp #PROFILE_RAM
    bne :+
    jmp installRAM
:
    cmp #PROFILE_1541
    bne :+
select1541:
    jmp installIEC
:
    cmp #PROFILE_1551_A
    bcc native
    cmp #PROFILE_SD_A
    bcs fixedSD
    ; A migrated 1551 must never index the two-byte $97F8 table with C.
    ldx #$30
    cmp #PROFILE_1551_A
    beq :+
    ldx #0
:   txa
    pha
    jsr installReal
    pla
    sta $90ad
    LoadB $90ac, $a2         ; GetTCBMPortOffs becomes LDX #port / RTS
    LoadB $90ae, $60
    rts
fixedSD:
    pha
    jsr installSD
    pla
    cmp #PROFILE_SD_B
    beq portB
    rts
native:
    cmp #PROFILE_1551
    bne :+
    jmp installReal
:
    jsr installSD
    cpy #9
    bne ready
portB:
    .include "../../build/port9.inc"
ready:
    rts
installSD:
    ldx #0
:   overlaySpan tcbm, 0, $5d2
    lda #0
    sta $95d2,x
    inx
    bne :-
    rts

.ifndef EMBEDDED
    .include "summary.s"
.endif
.segment "START"
; Only EnterDeskTop requests the dialog, after the application has exited.
; Relocate the text pointer inside the original dialog to the application area.
desktopDialog:
    .incbin "geoskernal.bf40-fcff.prg", 2+$c010-$bf40, 4
    .word APP_RAM+10
    .incbin "geoskernal.bf40-fcff.prg", 2+$c016-$bf40, $c05d-$c016
    .include "../input/load.s"
.segment "BRIDGE"
; Both launch paths return to $0700. Copy the overlay after decompression
; because the SFX also overwrites gaps between segments.
bridge:
    sei
selectBank:
    ldx #0
    sta $fdd0,x
    stx BANK_SAVE
    lda cacheMode
    sta SHADOW_MODE
.ifdef HANNES_DIAGNOSTIC
    LoadB $ff19, $57        ; yellow after kernel decompression
    jsr installCache
.else
    nop                     ; preserve the published bridge offsets
    nop
    jsr installCache
    .res 3,$ea              ; keep the published bridge offsets
.endif
    ldx #3
:   lda profiles,x
    sta BANK_SAVE+1,x
    dex
    bpl :-
.export bootUnit
bootUnit:
    ldy #8
    lda profiles-8,y
    sta BANK_SAVE+5         ; activeKind
    .ifdef MAGIC
        jsr ROM_SWITCH
    .else
        jsr switchDriver
    .endif
    ldx #<initDrives
    stx $0995               ; redirect the booter's JSR SetDevice
    ldx #>initDrives
    stx $0996
    sta $fdd0
    LoadB curDeviceP4, 8
    jmp $0900
.export initDrives
initDrives:
    ldx #3
    lda #0
    sta NUMDRV
    sta driveType           ; undo the booter's default A
nextProfile:
    txa
    ora #SHADOW_DROP
    sta CACHE_OWNER+8,x
    lda BANK_SAVE+1,x
    beq skipTurbo
    inc NUMDRV
    inc driveType,x
    cmp #PROFILE_T71A
    bcc :+
    lsr
    sec
    sbc #PROFILE_T71A/2-DRV_1571
    sta driveType,x
    bne skipTurbo
:   cmp #PROFILE_SD2IEC
    bcc :+
    sbc #PROFILE_SD2IEC-DRV_1541
    sta driveType,x
    bne markTurbo
:
    cmp #PROFILE_RAM71
    bcc :+
    sbc #PROFILE_RAM71-DRV_1571
    ora #$80
    bne putRAM
:   cmp #PROFILE_RAM
    bne physical
    lda #$80 | DRV_1541
putRAM:
    sta driveType,x
    bne skipTurbo
physical:
    cmp #PROFILE_SD
    beq skipTurbo
    cmp #PROFILE_1571
    bcc markTurbo
    sbc #PROFILE_1571-DRV_1571
    sta driveType,x
markTurbo:
    lda #$80                ; M-W succeeded, M-E pending
    sta turboFlags,x
skipTurbo:
    dex
    bpl nextProfile
    lda bootUnit+1
    sta curDrive
    jmp SetDevice
.export profiles
profiles: .res 4,0
.export inputChoice
inputChoice: .byte 0
.export cacheMode
cacheMode: .byte 0
.export cacheLayout, cacheSize
cacheLayout: .byte 9
firstCacheBank: .byte 0
cacheBank: .byte 0
firstFreePage: .byte 0
cacheSize: .res 4,0
summaryMemory: .byte 0
piName: .byte 0,0
saveCalibration: .byte 0
calibration: .res 8,0
rememberedInput: .byte 0

; Scratch after the bridge survives both SFX passes. OPEN owns $07D9 up.
.export summaryInput
summaryInput = $07c2
.assert * <= summaryInput, lderror, "bridge overlaps input label"
.assert summaryInput+inputWidth <= $07d9, error, "input label overlaps OPEN"

.segment "PROBE"
    .include "probe.s"
detectDrives:
    MoveB curDeviceP4, hint+1
    lda #0
    sta $fdd0
    sta $fb
.export selectScreen
selectScreen:
    lda #>colors
    sta $ff14
    ldx #$30
    ldy #8
    jsr probeImage
    sta profiles
    ldx #0
    ldy #9
    jsr probeImage
    sta profiles+1
    ; Allow a cold 1541 to finish its reset before the first ATN.
    lda #8
    ldx #0
    ldy #0
:   dey
    bne :-
    dex
    bne :-
    sec
    sbc #1
    bne :-
    jsr detectHannes
    ldy #8
scanIEC:
    sty unit+1
    lda profiles-8,y
    bne advance
    jsr identifyIEC
    beq advance
    sta selectedProfile+1
    cmp #PROFILE_1571
    bne :+
    lda #5
    ldx #<doubleSide
    ldy #>doubleSide
    jsr openStatus
    lda $0800
    cmp #'0'
    bne advance
    cmp $0801
    bne advance
:   ldy unit+1
selectedProfile:
    lda #PROFILE_1541
    sta profiles-8,y
advance:
    ldy unit+1
    iny
    cpy #12
    bne scanIEC

; Prefer BASIC's last device only if its driver is ready.
hint:
    ldy #0
    cpy #8
    bcc first
    cpy #12
    bcs first
    lda profiles-8,y
    bne select
first:
    ldy #8
:   lda profiles-8,y
    bne select
    iny
    cpy #12
    bne :-
    jmp $fff6
.export select
select:
    sty bootUnit+1
    jsr readPreferences
    jsr setup
.export launch
launch:
    jsr uploadAll
    beq uploadOK
    ldx #39
:   lda uploadError,x
    sta screen+40*20,x
    dex
    bpl :-
    jsr show
    jmp launch
uploadOK:
.ifdef HANNES_DIAGNOSTIC
    LoadB $ff19, $42        ; red during RAM disk setup
.endif
    jsr initRAM
    jsr savePreferences
restoreVideo:
    pla
.ifdef HANNES_DIAGNOSTIC
    lda #$45                ; green before the first SFX
.endif
    sta $ff19
    pla
    sta $ff15
    pla
    sta $ff14
    jmp $100d               ; SYS4109 from the SFX header

identifyIEC:
    ; A parallel port with unknown firmware must never get an IEC reset.
    cpy #10
    bcs serialOnly
    ldx #0
    cpy #9
    beq :+
    ldx #$30
:   lda #$55
    sta $fec0,x
    cmp $fec0,x
    beq noMatch
serialOnly:
    lda #0
    jsr readStatus
    lda $0800
    cmp #'0'
    bne matchIEC
    cmp $0801
    bne noMatch
    lda #2
    jsr readStatus
.export matchIEC
matchIEC:
    ; SD2IEC has a version suffix. Physical DOS banners must match
    ; the complete reply, including the final status and terminator.
    ldx #doubleSide-sdBanner-1
:   lda $0800,x
    cmp sdBanner,x
    bne physicalBanner
    dex
    bpl :-
    jmp mountedImage
physicalBanner:
    ldy #0
nextBanner:
    ldx #0
compareBanner:
    lda banners,y
    iny
    cmp #$10
    bcc checkSuffix
    cmp $0800,x
    bne skipBanner
    inx
    bne compareBanner
skipBanner:
    lda banners,y
    iny
    cmp #$10
    bcs skipBanner
    lda banners,y
    bne nextBanner
noMatch:
    lda #0
    rts
checkSuffix:
    pha
    ldy #0
:   lda suffix,y
    cmp $0800,x
    bne badSuffix
    inx
    iny
    cpy #7
    bne :-
    pla
    rts
badSuffix:
    pla
    bne noMatch
suffix: .byte ",00,00",0
sdBanner: .byte "73,SD2IEC V"
doubleSide: .byte "U0>M1"
    .include "../hannes/hannes-probe.s"
    .include "../hannes/ram-init.s"
    .segment "MENU"
    ; A profile below $10 terminates each printable DOS banner.
banners:
    .byte "73,CBM DOS V2.6 1541", PROFILE_1541
    .byte "73,CBM DOS V3.0 1571", PROFILE_1571
    .byte "73,COPYRIGHT CBM DOS V10 1581", PROFILE_1581
    .byte "73,JIFFYDOS 5.0 1541", PROFILE_1541
    .byte "73,JIFFYDOS 6.0 1571", PROFILE_1571
    .byte "73,(C) 1989 JIFFYDOS 6.0 1581", PROFILE_1581
    .byte 0
    .assert *-banners <= 256, error, "DOS banner index"
; SD2IEC G-P with no argument returns the current partition. The first
; two bytes distinguish mounted images from DOS status text and FAT/DNP.
    .export mountedImage, openStatus
mountedImage:
    lda #3
    ldx #<partition
    ldy #>partition
    jsr openStatus
    lda $0801
    cmp #$e2
    bne unknownImage
    lda $0800
    sec
    sbc #2
    cmp #3
    bcs unknownImage
    adc #PROFILE_SD2IEC
    rts
unknownImage:
    lda #0
    rts
partition: .byte "G-P"
    .include "tcbm-image.inc"
    .include "setup.s"
    .include "preferences.s"
    .include "../input/calibrate.s"
    .include "upload.s"
    .include "tdisk-shadow.inc"
    .segment "MENU"

; The operator chooses shadow after detection. Do not start uploading
; until the selected drive flags and the staged TDISK code agree.
.export uploadAll
uploadAll:
    lda cacheMode
    beq :+
    ldx #TDiskShadow::length-1
copySensor:
    lda TDiskShadow::patch,x
    sta $5c06+$18d,x
    dex
    bpl copySensor
    LoadB $5c06+1, $4c
    LoadW $5c06+2, TDiskShadow::idle
    LoadW $5c06+$181, TDiskShadow::init-1
:
    ldy #8
nextUpload:
    sty unit+1
    lda cacheMode
    beq :+
    ; The original slot is a stable physical identity across renumbering.
    tya
    eor #8
    ora #SHADOW_RESET
    sta $5c06+(TDiskShadow::selector-$0400)
:   sta $4b06+3
    sta $7b06+3
    sta $5306+3
    lda profiles-8,y
    cmp #PROFILE_T71A
    bcs skipUpload
    cmp #PROFILE_SD2IEC
    bcc :+
    lda #uploadFailed-sdSignature
    ldx #<sdSignature
    ldy #>sdSignature
    jsr openStatus
    ldy unit+1
    lda $0800
    cmp #'0'
    bne uploadFailed
    cmp $0801
    beq skipUpload
    bne uploadFailed
:   cmp #PROFILE_SD
    beq skipUpload
    cmp #PROFILE_1571
    beq send71
    cmp #PROFILE_1581
    beq send81
    cmp #PROFILE_1551
    beq send51
    cmp #PROFILE_1541
    bne skipUpload
    ldx #$53
    lda #<(driveEnd-drive1541)
    bne sendImage
send71:
    ldx #$4b
    lda #<(end1571-drive1571)
    bne sendImage
send81:
    ldx #$7b
    lda #<(end1581-drive1581)
    bne sendImage
send51:
    ldx #$5c
    lda #<(tdiskEnd-tdisk)
sendImage:
    stx uploadPage+1
    sta uploadEnd+1
    jsr upload
    ldy unit+1
    cmp #0
    beq uploadFailed
skipUpload:
    iny
    cpy #12
    bne nextUpload
    lda #0
    rts
; SD2IEC recognizes Configure 1541 by CRC $B272 and M-E $03DC.
sdSignature: .byte "M-W",0,3,2,$45,$c7
uploadFailed:
    tya
    sec
    sbc #7
    sta uploadError+7
    rts
.repeat 26,i
    .charmap $41+i,1+i
.endrepeat
uploadError: .byte " DRIVE - UPLOAD FAILED    RETURN RETRY  "
.repeat 26,i
    .charmap $41+i,$41+i
.endrepeat
.assert __PROBE_SIZE__ >= 256, lderror, "probe size"
.assert __BRIDGE_SIZE__ < 256, lderror, "bridge size"

.segment "BOOTADDR"
    .word __CACHECODE_LOAD__

.segment "SYSTEM"
system:
.ifndef PRELINK
    .incbin "system.prg", 2
.endif
systemEnd:
.ifdef MAGIC
    .segment "KERNEL"
.endif
kernelSFX: .incbin "resident-sfx.prg", 2
kernelEnd:
.assert kernelEnd-kernelSFX <= $8000-$2001, error, "resident SFX exceeds low RAM"

.segment "DRIVERS"
parallel: .incbin "build/tcbm-native.bin", $a4
parallelEnd:
    .assert parallelEnd-parallel >= 256, error, "U0 copy size"

installTCBM:
    pha
    cmp #PROFILE_T81A
    bcs :+
    jsr install1571
    jmp patchTCBM
:   jsr install1581
patchTCBM:
    ; Keep the native directory and BAM entry points. ChangeDiskDevice
    ; must be a no-op on a fixed TPI, just like EnterTurbo.
    LoadB $900a, $b4
    ldx #$58
:   lda tcbm+$4b,x
    sta $904b,x
    dex
    bne :-
:   overlaySpan parallel, $a4, (parallelEnd-parallel)
    inx
    bne :-
    pla
    lsr
    bcc :+
    stx $90a2
:   rts
installReal:
    ldx #0
:   overlaySpan real, 0, $104
    overlaySpan tcbm+$d4, $104, $16a
    overlaySpan realMiddle, $26e, $1b8
    overlaySpan tcbm+$34c, $426, $1bf
    ; The last page includes 19 earlier bytes.
    overlaySpan realTail, $5d2, $100
    inx
    bne :-
    .include "../../build/real-fixups.inc"
    rts
tcbm:   .incbin "build/tcbm2sd.overlay", 0, $5d2
real:   .incbin "build/1551.overlay", 0, $104
realMiddle: .incbin "build/1551.overlay", $26e, $1b8
realTail: .incbin "build/1551.overlay", $5d2, $100
.ifdef MAGIC
    .segment "UPLOAD"
.endif
tdisk:  .incbin "build/tdisk-0400.bin"
tdiskEnd:
.assert *-tdisk = 500, error, "driver size"
; These two drivers share D64 code with the unmodified TCBM2SD image.
; Cover the vectors and all three transport-specific ranges. Copy under
; ROM from the A template even on B, without the TCBM port fixups.
.macro d64Overlay image
    .local parts
    jsr installSD           ; returns X=0
:   lda parts,x
    sta $9000,x
    lda parts+$100,x
    sta $923e,x
    lda parts+$200,x
    sta $957a,x
    inx
    bne :-
:   lda parts+$300,x
    sta $967a,x
    inx
    cpx #$58
    bne :-
    ldx #0
    rts
parts:
    .incbin image, 0, $100
    .incbin image, $23e, $100
    .incbin image, $57a, $158
.endmacro

.segment "IEC1541"
installIEC:
    d64Overlay "build/iec1541.overlay"
.ifdef MAGIC
    .segment "UPLOAD"
.endif
drive1541: .incbin "build/drive1541.bin"
driveEnd:
.assert (driveEnd-drive1541) .mod 25 = 0, error, "partial M-W chunk"
.segment "IEC1571"
install1571:
    ldx #0
:   overlaySpan native71, 0, $6d2
    inx
    bne :-
    rts
native71: .incbin "build/iec1571.overlay"
.ifdef MAGIC
    .segment "UPLOAD"
.endif
drive1571: .incbin "build/drive1571.bin"
end1571:
.assert (end1571-drive1571) .mod 25 = 0, error, "partial 1571 M-W chunk"
.segment "IEC1581"
install1581:
    ; Share the native IEC transport ($904C..$92BC) with the 1571.
    ; Relocate two more pages and correct the differing bytes below.
    ldx #0
:   .repeat 2, page
        lda native71+$4c+page*$100,x
        sta $904c+page*$100,x
    .endrepeat
    .repeat 2, page
        lda native71+$2da+page*$100,x
        sta $92bd+page*$100,x
        lda fs81+page*$100,x
        sta $94bd+page*$100,x
    .endrepeat
    inx
    bne :-
:   lda native71+$24c,x
    sta $924c,x
    inx
    cpx #$71
    bne :-
    ldx #$4c-1
:   lda vectors81,x
    sta DISK_BASE,x
    dex
    bpl :-
    ldx #$15-1
:   lda fs81+$200,x
    sta $96bd,x
    dex
    bpl :-
    .include "../../build/native-fixups.inc"
    inx
    rts
vectors81: .incbin "build/iec1581.overlay", 0, $4c
fs81: .incbin "build/iec1581.overlay", $4bd
.ifdef MAGIC
    .segment "UPLOAD"
.endif
drive1581: .incbin "build/drive1581.bin"
end1581:
.assert (end1581-drive1581) .mod 25 = 0, error, "partial 1581 M-W chunk"
.assert __MENU_SIZE__ <= $7b06-$6800, lderror, "menu overlaps staged 1581 code"
.segment "RAMDISK"
installRAM:
    ; RAM1541 has long NOP gaps between fixed D64 entry points.
    ; Rebuild those gaps in RAM and copy only the live spans from ROM.
    jsr installSD
    lda #$ea
:   sta $960f,x
    inx
    cpx #$c3
    bne :-
    ldx #$5a
:   sta $9270,x
    sta $92d6,x
    dex
    bpl :-
    ldx #$23
:   sta $90ae,x
    dex
    bpl :-
    inx
:   lda ramHead,x
    sta $9000,x
    lda ramBody,x
    sta $957a,x
    inx
    cpx #$95
    bne :-
:   lda ramHead,x
    sta $9000,x
    inx
    cpx #$ae
    bne :-
    ldx #$31
:   lda ramRead,x
    sta $923e,x
    dex
    bpl :-
    ldx #$11
:   lda ramWrite,x
    sta $92cb,x
    dex
    bpl :-
    inx
    rts
ramHead:  .incbin "ramdisk.overlay", 0, $ae
ramRead:  .incbin "ramdisk.overlay", $23e, $32
ramWrite: .incbin "ramdisk.overlay", $2cb, $12
ramBody:  .incbin "ramdisk.overlay", $57a, $95
installLargeRAM:
    cmp #PROFILE_RAM81
    beq :+
    jsr install1571
    jmp patchRAM
:   jsr install1581
patchRAM:
    ; Preserve GEOS zero page and return with X zero.
:   lda ramParts,x
    sta $904c,x
    inx
    bne :-
:   lda ramParts+$100,x
    sta $914c,x
    inx
    cpx #<(ramPartsEnd-ramParts)
    bne :-
    ldx #0
    rts
ramParts: .incbin "ram-native.bin", $4c
ramPartsEnd:
.assert ramPartsEnd-ramParts > $100 .and ramPartsEnd-ramParts <= $200, error, "transport size"
.import __CACHECODE_LOAD__, __CACHECODE_SIZE__
swapSave = $b0
swapRestore = $c0
    .include "../hannes/shadow.s"
.segment "SHADOW"
.export installCache
installCache:
    ; The SFX stages the manager below the Hannes window in common RAM.
    .assert Cache::route+__CACHECODE_SIZE__ <= ramMarker, lderror, "RAM disk marker"
    .assert __CACHECODE_LOAD__+__CACHECODE_SIZE__ <= $1000, lderror, "banked cache source"
    ; The same code executes across bank switches. Each RAM disk uses
    ; only $1000..$F3FF, leaving code and index pages above the data.
    ldy cacheLayout
    lda printerBanks,y
    sta PRINTER_BANK
    cpy #8
    bcc :+
    rts
:   lda bankStart,y
    sta firstCacheBank
    sta cacheBank
installBank:
    MoveB cacheBank, HANNES_REG
    copy __CACHECODE_LOAD__, Cache::route, __CACHECODE_SIZE__
    MoveB firstCacheBank, Cache::firstBank
    ldy cacheLayout
    lda #$10
    ldx cacheBank
    cpx firstCacheBank
    beq firstExtent
    cpy #1
    beq reserve1541
    cpy #6
    bne minPage
reserve1541:
    cpx #HANNES_512_BASE+4
    bcc minPage
    lda #$f4
    cpx #HANNES_512_BASE+6
    bne minPage
    lda #$f3
    bne minPage
firstExtent:
    lda startPage,y
minPage:
    sta Cache::firstPage
    sta firstFreePage
    lda #$f4
    sec
    sbc firstFreePage
    sta Cache::freePages
    ldx #0
    lda #0
:   sta Cache::tracks,x
    inx
    bne :-
    inc cacheBank
    lda cacheBank
    cmp #SHADOW_CONTROL+1
    bne installBank
    lda #Cache::root
    sta Cache::prevPage+Cache::root
    sta Cache::nextPage+Cache::root
    lda #SHADOW_CONTROL
    sta Cache::prevBank+Cache::root
    sta Cache::nextBank+Cache::root
    LoadB HANNES_REG, HANNES_HOME
    ; Write through ROM into the home KERNAL only with a usable pool.
    ldx #saveEnd-savePart-1
:   lda savePart,x
    sta saveEntry,x
    dex
    bpl :-
    ldx #restoreEnd-restorePart-1
:   lda restorePart,x
    sta restoreEntry,x
    dex
    bpl :-
    LoadB $d5b5, <saveEntry     ; JSR operand in LdDeskAcc
    LoadB $d5ce, <(readError-$d5cf)
    rts

; Include the unused disk filename immediately before SaveSwapFile.
saveEntry = $d650
restoreEntry = $d5f9
savePart:
    .org saveEntry
    php
    sei
    tsx
    cpx #$98                ; allow both stack-page bridges and their backups
    bcc badRange
    lda fileHeader+O_GHST_ADDR+1
    cmp #4
    bcc badRange
    sta r4H
    lda fileHeader+O_GHEND_ADDR+1
    sta r2H
    bmi badRange
    cmp r4H
    bcc badRange
    lda #swapSave
    jsr SHADOW_CALL
    plp
    rts
    .reloc
saveEnd:
    .assert saveEnd-savePart <= $d676-saveEntry, error, "SaveSwapFile size"
restorePart:
    .org restoreEntry
    jsr restorePages
    jsr $f1be               ; original dialog cleanup
    lda #0
    jmp $d622               ; restore the caller's stack
readError:
    pha
    jsr restorePages
    pla
    tax
    rts
restorePages:
    php
    sei
    lda #swapRestore
    jsr SHADOW_CALL
    plp
    rts
badRange:
    plp
    ldx #1
    rts
    .reloc
restoreEnd:
    .assert restoreEnd-restorePart <= $d622-restoreEntry, error, "RstrAppl size"
; Only layout 4 can allocate cache on the four-bank 6502plus4 build.
bankStart: .byte $30,$30,$35,$3e,HANNES_FIRST
    .byte HANNES_512_BASE,HANNES_512_BASE,HANNES_512_BASE+5
startPage: .byte $18,$18,$f2,$18,$18,$18,$18,$f2
printerBanks:
    .byte $30,$30,$b0,$b0,HANNES_FIRST,HANNES_512_BASE,HANNES_512_BASE
    .byte HANNES_512_BASE|$80,HANNES_FIRST|$80,0
.ifdef MAGIC
    .include "embedded.inc"
.else
.segment "PAD"
    .byte $ff
.endif
