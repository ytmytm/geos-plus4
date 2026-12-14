; Called from the GEOS SetDevice vector with RAM visible and system ROM selected.
; A configured slot needs both a profile and a matching GEOS driveType.
originalSetDevice = $d51d
publishDevice     = $d530
.export deviceBank, profile, activeKind, setDevice, switchEnd
deviceBank: .byte 0
.assert deviceBank = BANK_SAVE, lderror, "selector address"
profile:    .byte PROFILE_SD, 0, 0, 0
activeKind: .byte PROFILE_SD

other:
    tya
    jmp originalSetDevice               ; original path for printers and other non-disk units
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
    cmp #PROFILE_RAM81+1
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
    cpx #$30                ; room for the temporary bridge, backup and calls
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
    jsr callROM
    pla
    tay
    jsr publish
failed:
    plp
    rts
publish:
    tya
    jmp publishDevice

callROM:
    sta service+1
    ldx #bridgeSize-1
save:
    lda $0100,x
    pha
    lda trampoline,x
    sta $0100,x
    dex
    bpl save
service:
    lda #0
    ldx deviceBank
    jsr $0100
restore:
    pla
    sta $0100,x
    inx
    cpx #bridgeSize
    bne restore
    rts

    .assert * = SHADOW_CALL, lderror, "cache service"
    ldy SHADOW_MODE
    jsr callROM
    sty SHADOW_HIT
    ldx #0
    tya
    rts
switchEnd:
    .res $cf7a-$cedb-(*-deviceBank), 0

.segment "CACHE"
    .assert * = SHADOW_MODE, lderror, "cache mode"
    .byte 0,0

; The stack page stays visible across both ROM changes. No zero-page scratch.
trampoline:
    sta $fdd0,x
    sta $ff3e
    jsr ROM_SWITCH
    sta $fdd0
    sta $ff3f
    rts
bridgeSize = *-trampoline

openSelected:
    bnex :+
    jmp OpenDisk               ; OpenDisk only after a successful SetDevice
:   rts
