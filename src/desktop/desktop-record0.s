; DeskTop P/4 V2.0, VLIR record 0. See docs/desktop.md for C64 parallels.
; The paired builds also extend GEOS-Info and DeskTop-Info in VLIR record 4.
.setcpu "6502"
.include "../include/geos.inc"
.include "../include/device.inc"
.include "desktop-layout.inc"
.include "../input/layout.inc"
profiles = BANK_SAVE+1
.segment "CVT"
.ifdef SPARSE
infoOffset = $6534          ; CVT file offset of record 4
infoLast = 508+2*4+1        ; last-sector byte count, including the link byte
.define desktopClass "DeskTop P/4 V2.1"
classOffset = 254+O_GHFNAME-2  ; CVT omits the info sector link
classEnd = classOffset+.strlen(desktopClass)
    .incbin "desktop.cvt", 0, classOffset
    .byte desktopClass
    .incbin "desktop.cvt", classEnd, infoLast-classEnd
    .byte infoEnd-overlayBase-10*254+1
    .incbin "desktop.cvt", infoLast+1, recordOffset-infoLast-1
.else
    .incbin "desktop.cvt", 0, recordOffset
.endif

.code
main:
.macro original first, limit
    .assert *-main = (first)-recordStart, error, "DeskTop record offset changed"
    .incbin "desktop.cvt", recordOffset+(first)-recordStart, (limit)-(first)
.endmacro

original recordStart, swapDriverImages
.ifdef SPARSE
    ; The original RAM-to-RAM driver exchange is obsolete with ROM overlays.
    rts
prepareView:
    lda #0
    sta rotateView
    ldx #2
:   lda driveType,x
    beq prepared
    dex
    bpl :-
    stx rotateView
    lda curDrive
    cmp #10
    bcc prepared
    lda #8
    jsr SetDevice
prepared:
    ldx #$48
    lda #0
    rts
.macro exchangeByte table
    lda table,x
    pha
    lda table,y
    sta table,x
    pla
    sta table,y
.endmacro
exchange:
    exchangeByte profiles-8
    exchangeByte _driveType
    exchangeByte _turboFlags
    exchangeByte driveData
    jmp success
    .res swapImagesEnd-recordStart-(*-main), $ea
.else
original swapDriverImages, swapImagesEnd
.endif
original swapImagesEnd, eraseMapsEntry
clearMaps:
    ldy #$dd
    lda #0
:   sta curDirHead,y
    iny
    bne :-
    ldy eraseType
    cpy #DRV_1571
    bcc cleared
.ifdef SPARSE
    bne cleared
.else
    bne twoMaps
.endif
    ldy #0
:   sta bam2,y
    iny
    bne :-
    beq cleared
twoMaps:
.ifdef SPARSE
    ; D81 pages are selected by the driver. Never touch TED color RAM.
stopSerial:
    LoadW IRQ_VECTOR, $f7e2
    rts
    .res eraseMapsEnd-recordStart-(*-main), $ea
.else
    ldy #$10
:   sta bam2,y
    sta bam3,y
    iny
    bne :-
.endif
cleared:
original eraseMapsEnd, saveMapsEntry

; A new ROM overlay has no knowledge of the saved destination BAM.
; Carry its free count, page number and dirty flag across the source read.
.macro copyNativeState source, dest
    .local done, loop
    ldy copyUnit
    lda _driveType,y
    and #2                  ; native types 2 and 3, excluding RAM1541
    beq done
    ldx #NATIVE_SIZE-1
loop:
    lda source,x
    sta dest,x
    dex
    bpl loop
    inx
done:
.endmacro

saveMaps:
    ldy #0
:   lda curDirHead,y
    sta savedHeader,y
    lda bam2,y
    sta savedBam2,y
    iny
    bne :-
.ifdef SPARSE
    copyNativeState NATIVE_STATE, savedBam3
    .res saveMapsEnd-recordStart-(*-main), $ea
.else
    ldy copyUnit
    lda _driveType,y
    and #$0f
    cmp #DRV_1581
    bne saved
    tya
    jsr selectDrive
    ldy #0
:   lda bam3,y
    sta savedBam3,y
    iny
    bne :-
.endif
saved:
original saveMapsEnd, restoreMapsEntry

restoreMaps:
    jsr prepareRestore
    ldy #0
:   lda savedHeader,y
    sta curDirHead,y
    lda savedBam2,y
    sta bam2,y
    iny
    bne :-
.ifdef SPARSE
    copyNativeState savedBam3, NATIVE_STATE
    .res restoreMapsEnd-recordStart-(*-main)-1, $ea
.else
    ldy copyUnit
    lda _driveType,y
    and #$0f
    cmp #DRV_1581
    bne restored
    ldy #0
:   lda savedBam3,y
    sta bam3,y
    iny
    bne :-
.endif
restored:
    rts
original restoreMapsEnd, overlayClass
.ifdef SPARSE
    ; The VLIR loader locates its own disk file by class.
    .byte desktopClass
original overlayClass+.strlen(desktopClass), autoInput
.else
original overlayClass, autoInput
.endif
.ifdef SPARSE
    ; Startup owns the selection. Never load the first type-10 file.
    rts
copyInput:
    stx $fd02
    jsr stopSerial
    ; The two BAM snapshots are idle while the input picker is open.
:   lda savedBam2,x
    sta inputBase,x
    lda savedBam2+joystickLength-256,x
    sta inputBase+joystickLength-256,x
    inx
    bne :-
    jmp inputBase
    .res copyFirstName-recordStart-(*-main), $ea
.else
original autoInput, copyFirstName
.endif
original copyFirstName, copyVolumeName
.ifdef SPARSE
    jsr volumeName
    stx r0H
    sta r0L
    nop
original copyVolumeName+8, renameVolume
    jsr volumeName
    nop
.else
original copyVolumeName, renameVolume+4
.endif
original renameVolume+4, drawLetter
.ifdef SPARSE
    ; A is still on the stack at $3740. Use the actual descriptor Y.
    sec
    sbc #firstDriveIcon
    tay
    lda letterY,y
    sta r1H
    LoadW r11, letterX
    tya
    clc
    adc #'A'
    jsr PutChar
    jmp finishLetter
letterY: .byte $28,$4c,$78
drop:
    bit rotateView
    bpl :+
    jmp swap
:   rts
    .res finishLetter-recordStart-(*-main), $ea
.else
original drawLetter, finishLetter
.endif
original finishLetter, nameLookup
.ifdef SPARSE
    lda curDrive
    jsr iconIndex
    beq firstName
    cmp #1
    beq secondName
    lda #<thirdName
    bne storeName
firstName:
    lda #<primaryName
    bne storeName
secondName:
    lda #<partnerName
storeName:
    sta $00,x
    lda #>primaryName
    sta $01,x
    rts
iconUnit:
    eor curDrive
    and #1
    eor curDrive
    rts
    .res nameLookupEnd-recordStart-(*-main), $ea
.else
original nameLookup, nameLookupEnd
.endif
original nameLookupEnd, findFirstInput
.ifdef SPARSE
    ; No need to remember the first candidate for automatic loading.
    jmp nextFileType
activateInput:
    lda r2H
    bne :+
    lda r2L
    beq installInput
    cmp #joystickLength-inputLength
    bne :+
installInput:
    php
    sei
    jsr copyInput
    plp
    ldx #0
:   rts
    .res nextFileType-recordStart-(*-main), $ea
.else
original findFirstInput, nextFileType
.endif
original nextFileType, printerVolume
.ifdef SPARSE
    ; The original auto-selection has already set PrntFilename.
    ldx #r5
    jsr GetPtrCurDkNm
    LoadW r6, PrntDiskName
    ldy #r6
    lda #18
    jsr copyDiskString
    beq printer
    .assert *-main = refreshDrive-recordStart, error, "drive refresh entry"
refreshReturn:
    ; The former StashRAM call only reached the Plus/4 RTS stub.
    rts
printer:
    sta r0L                 ; copyDiskString returned its zero terminator
    lda PRINTER_BANK
    beq refreshReturn
    LoadB r6L, <PrntFilename
    jsr DISK_GET_FILE
    bnex reloadDirectory
    ldy PRINTER_BANK
    lda #STORE_PRINTER
    php
    sei
    jsr CALL_SERVICE
    plp
reloadDirectory:
    ; PRINTBASE overlaps the last six directory pages and the border.
    jmp readDirectory
    .res selectInput-recordStart-(*-main), $ea
    ; Stage the complete file before switching. An IRQ must never enter
    ; a partially loaded driver or the outgoing serial handler.
    LoadW r6, inputFilename
    jsr FindFile
    bnex inputDone
    stx r9L
    LoadB r9H, >dirEntryBuf
    jsr GetFHdrInfo
    bnex inputDone
    lda r7H
    cmp #>inputBase
    bne inputDone
    lda r7L
    cmp #<inputBase
    bne inputDone
    stx r7L
    LoadB r7H, >savedBam2
    LoadW r2, joystickLength
    jsr ReadFile
    bnex inputDone
    jsr activateInput
inputDone:
    jmp refreshDrive
    .res afterInput-recordStart-(*-main), $ea
.else
original printerVolume, afterInput
.endif
original afterInput, unitToIcon
.ifdef SPARSE
    lda curDrive
    jsr iconIndex
    adc #firstDriveIcon
    rts
    jmp iconUnit
    .res 4, $ea
.else
original unitToIcon, iconToUnitEnd
.endif
original iconToUnitEnd, desktopEntry
.ifdef SPARSE
    jsr prepareView
    nop
original afterViewHook, keyHook
.else
original desktopEntry, keyHook
.endif
.ifdef SPARSE
    jmp driveKey
original resumeKey, swapEntry

; Keep both jump targets used by the original C drop and keyboard table.
    lda #8
    .byte $2c
    lda #9
    jmp drop
normalKey:
    jmp resumeKey
driveKey:
    lda keyData
    cmp #$c1
    bcc normalKey
    cmp #$c5
    bcs normalKey
    sec
    sbc #$c1-8
    ldx rotateView
    beq choose
    cmp #10
    bcs ignored
swap:
    sta target
    jsr closeView
    lda target
    ldy #16
    jsr move
    bnex ignored
    lda #10
    ldy target
    jsr move
    bnex undoFirst
    lda driveType+3
    beq finishC
    lda #11
    ldy #10
    jsr move
    bnex undoSecond
    lda #11
    bne finishMove
finishC:
    lda #10
finishMove:
    tay
    jsr move
    bnex undoLast
    lda target
    jmp redraw
undoLast:
    lda driveType+3
    beq undoSecond
    lda #10
    ldy #11
    jsr move
    bnex ignored
undoSecond:
    lda target
    ldy #10
    jsr move
    bnex ignored
undoFirst:
    lda target
    tay
    jmp move
choose:
    tay
    lda _driveType,y
    beq ignored
    tya
    pha
    jsr closeView
    pla
redraw:
    jsr SetDevice
    bnex ignored
    jsr refreshDrive
    jmp desktopEntry
ignored:
    rts
; Help is read-only. Use the same skip flag as an already loaded record
; so the partner volume check cannot stop the current turbo server.
loadHelp:
    jsr skipVolumeCheck
    jmp loadHelpRecord
    .res swapEnd-recordStart-(*-main), $ea
.else
original keyHook, swapEntry

; Original physical renumbering via #11. Replace before enabling mixed drives.
swapA:
    lda #8
    .byte $2c            ; BIT abs consumes the LDA immediate at swapB
swapB:
    lda #9
    ldx driveType+2
    beq done
    bit swapFlags
    bvc done
    pha
    jsr closeView
    PopB r10L
    jsr selectDrive
    lda driveType+3
    bne done
    lda #11
    jsr moveDrive
    lda #10
    jsr selectDrive
    lda r10L
    jsr moveDrive
    lda #11
    jsr selectDrive
    lda #10
    jsr moveDrive
    lda r10L
    jsr selectDrive
    jsr refreshDrive
    jmp desktopEntry
done:
    rts

moveDrive:
    pha
    tay
    lda slotLow-8,y
    sta r1L
    lda slotHigh-8,y
    sta r1H
    LoadW r0, DISK_BASE
    LoadW r2, DISK_DRV_LGH
    LoadB r3L, 0
    jsr StashRAM         ; Plus/4 $C2C8 jumps to LDX #0 / RTS at $C25C
    PopB r0L
    PushB curDrive
    tay
    lda driveData,y
    pha
    lda _driveType,y
    pha
    bpl physical
    lda r0L
    jsr selectDrive
    clv
    bvc moved
physical:
    lda r0L
    jsr ChangeDiskDevice
moved:
    ldy curDrive
    pla
    sta _driveType,y
    pla
    sta driveData,y
    pla
    tay
    lda #0
    sta driveData,y
    sta _driveType,y
    rts
slotLow:  .byte $00,$80,$00,$80
slotHigh: .byte $83,$90,$9e,$ab
.endif
.ifdef EMBEDDED
original swapEnd, loadNewRecord
    sty activeRecord
    tya
    ora #ROM_DESKTOP
    php
    sei
    jsr CALL_SERVICE
    plp
    jmp recordReady
    .res recordReady-recordStart-(*-main), $ea
original recordReady, basicAfterMenu
.else
original swapEnd, basicAfterMenu
.endif
.ifdef SPARSE
    ; Record 4 assumes that the other drive has 1551 routines at $9074 etc.
    ; ToBASIC already stops the active server through the GEOS vector.
    jmp ToBASIC
.else
original basicAfterMenu, basicAfterMenu+3
.endif
original basicAfterMenu+3, helpLoadCall
.ifdef SPARSE
    jsr loadHelp
.else
original helpLoadCall, helpLoadCall+3
.endif
original helpLoadCall+3, iconVolumeName
.ifdef SPARSE
    jsr volumeName
    stx r2H
    sta r2L
    nop
.else
original iconVolumeName, iconVolumeName+8
.endif
original iconVolumeName+8, partnerCheck
.ifdef SPARSE
    ; Every configured slot has a ROM driver. No disk driver file is needed.
    tya
    eor #1
    tay
    lda _driveType,y
    beq noPartner
    inc NUMDRV
    jmp openPartner
noPartner:
    jmp noPartnerExit
iconIndex:
    bit rotateView
    bpl pairIndex
    and #3
    clc
    rts
pairIndex:
    and #1
    clc
    rts
target: .byte 0
rotateView: .byte 0
destUnit: .byte 0
portProfile:
    .byte PROFILE_1551_A, PROFILE_1551_B
    .byte PROFILE_SD_A, PROFILE_SD_B
    .res openPartner-recordStart-(*-main), $ea
original openPartner, thirdGate
    lda rotateView
original afterGate, loadDriver

; First park the outgoing IEC unit at #16. Each following exchange
; carries the parked identity forward until the last move unsets bit 4.
move:
    sty destUnit
    jsr SetDevice
    bnex failed
    ldy curDrive
    lda profiles-8,y
    cmp #PROFILE_1571
    bcs :+
    cmp #PROFILE_1541
    bne stop
:   lda destUnit
    jsr ChangeDiskDevice
    jmp stopped
stop:
    jsr ExitTurbo
stopped:
    bnex failed
    ldx curDrive
    ldy destUnit
    cpy #16
    beq :+
    jmp exchange
:
    lda profiles-8,x
    cmp #PROFILE_1551
    beq pin
    cmp #PROFILE_SD
    bne success
    inx
    inx
pin:
    lda portProfile-8,x
    ldx curDrive
    sta profiles-8,x
success:
    ldx #0
failed:
    rts

; DeskTop builds header pointers directly for the icon and rename dialog.
; D81 stores its native volume name at offset 4 instead of $90.
volumeName:
    ldx curDrive
    lda _driveType,x
    and #$0f
    cmp #DRV_1581
    ldx #>curDirHead
    ; LDX overwrites Z. Carry still distinguishes the native D81 type.
    lda #OFF_DISK_NAME
    bcc :+
    lda #4
:   rts
    .res recordEnd-recordStart-(*-main), $ea
.else
original partnerCheck, recordEnd
.endif

.segment "OTHER"
afterMain = recordOffset+(recordEnd-recordStart)
.ifdef SPARSE
    .incbin "desktop.cvt", afterMain, infoOffset-afterMain
    .include "geos-info.inc"
    .incbin "desktop.cvt", infoOffset+infoEnd-overlayBase
.else
    .incbin "desktop.cvt", afterMain
.endif
