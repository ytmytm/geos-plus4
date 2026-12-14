; Called from the GEOS SetDevice vector with RAM visible and system ROM selected.
; A configured slot needs both a profile and a matching GEOS driveType.
.export deviceBank, profile, activeKind, setDevice, switchEnd
deviceBank: .byte 0
.assert deviceBank = BANK_SAVE, lderror, "selector address"
profile:    .byte PROFILE_SD, 0, 0, 0
activeKind: .byte PROFILE_SD
.assert activeKind = ACTIVE_KIND, lderror, "active profile"

other:
    tya
    jmp nonDiskDevice
missing:
    ldx #DEV_NOT_FOUND
    rts
setDevice:
    tay
    and #$fc
    cmp #8
    bne other
    ldx _driveType,y
    beq missing
    lda profile-8,y
    cmp #PROFILE_1541
    bcc missing
    beq supported
    cmp #PROFILE_SD2IEC+1
    bcs missing
    cmp #PROFILE_RAM
    bcs supported
    cpy #10
    bcs missing
supported:
    cmp activeKind
    bne change
    cpy curDrive               ; EnterTurbo may reselect its own live overlay
    beq publish
change:
    tsx
    cpx #$48                ; room for the temporary bridge, backup and calls
    bcc missing
    lda $0102,x             ; reject a direct return into the outgoing overlay
    cmp #>DISK_BASE
    bcc safe
    cmp #$97
    bcc missing
safe:
    php
    sei
    tya
    pha
    ldx #0
    jsr ExitTurbo               ; ExitTurbo through the old vector
    pla
    cpx #0
    bne failed
    sei
    pha
    tay
    lda profile-8,y
    sta activeKind
    jsr callService
    pla
    tay
    jsr publish
failed:
    plp
    rts
publish:
    tya
    jmp publishDevice

callService:
    .assert * = CALL_SERVICE, lderror, "driver service entry"
    sta service+1
    ldx #bridgeSize-1
save:
    lda $0100,x
    pha
    lda trampoline,x
    sta $0100,x
    dex
    bpl save
    ldx deviceBank
    ; LDA must set N immediately before the gate tests the command.
service:
    lda #0
    jsr $0100
restore:
    pla
    sta $0100,x
    inx
    cpx #bridgeSize
    bne restore
    rts

    .assert * = SHADOW_CALL, lderror, "cache service"
    ldy #SHADOW_CONTROL
    jsr callService
    sty SHADOW_HIT
    ldx #0
    tya
    rts
switchEnd:
    .res $cf7a-$cedb-(*-deviceBank), 0

.segment "CACHE"
    .assert * = SHADOW_MODE, lderror, "cache mode"
    .byte 0,0

publishDevice:
    sta curDeviceP4
    sty curDrive
    lda _driveType,y
    sta $88c6               ; Plus/4 type mirror from the original $D53E store
    ldx #0
    rts

openSelected:
    bnex :+
    jmp OpenDisk               ; OpenDisk only after a successful SetDevice
:   rts

; Reuse the old SetDevice body. The negative commands enter Hannes
; directly so TED continues to fetch both attribute planes from RAM.
.segment "SERVICES"
trampoline:
    bmi cacheGate
    jsr SELECT_ROM_AT_BORDER
    sta $ff3e
    jsr ROM_SWITCH
    sta $fdd0
    sta $ff3f
    rts
cacheGate:
    sty $fd16
    jsr SHADOW_ENTRY
    stx $fd16
    inx
    rts
bridgeSize = *-trampoline
    .assert bridgeSize <= $1d, error, "bridge overlaps page mover"

nonDiskDevice:
    pha
    lda curDeviceP4
    and #$fc
    cmp #8
    bne :+
    jsr ExitTurbo
:   pla
    sta curDeviceP4
    ldx #0
    rts
    .assert * = $d54c, lderror, "SetDevice boundary"
