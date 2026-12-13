; Called from the GEOS SetDevice vector with RAM visible and system ROM selected.
; Initially only the boot drive is enabled. A second drive requires a verified
; profile and a matching driveType. The original overlays still require A/B.
.export deviceBank, profile, activeKind, setDevice, switchEnd
deviceBank: .byte 0
.assert deviceBank = BANK_SAVE, lderror, "selector address"
profile:    .byte DRV_SD, 0, 0, 0
activeKind: .byte DRV_SD

other:
    jmp $d51d               ; original path for printers and other non-disk units
missing:
    ldx #13                 ; DEV_NOT_FOUND
    rts
setDevice:
    cmp #8
    bcc other
    cmp #12
    bcs other
    tay
    ldx $8486,y             ; driveType
    beq missing
    lda profile-8,y
    cmp #DRV_1541
    bcc missing
    beq supported
    cpy #10
    bcs missing
    cmp #DRV_SD+1
    bcs missing
supported:
    cmp activeKind
    bne change
    cpy $8489               ; EnterTurbo may reselect its own live overlay
    beq publish
change:
    tsx
    cpx #$30                ; room for the temporary bridge, backup and calls
    bcc missing
    lda $0102,x             ; reject a direct return into the outgoing overlay
    cmp #$90
    bcc safe
    cmp #$97
    bcc missing
safe:
    php
    sei
    tya
    pha
    ldx #0
    jsr $c232               ; ExitTurbo through the old vector
    pla
    cpx #0
    bne failed
    sei
    pha
    tay
    ldx #bridgeSize-1
save:
    lda $0100,x
    pha
    lda trampoline,x
    sta $0100,x
    dex
    bpl save
    lda profile-8,y
    ldx deviceBank
    jsr $0100
restore:
    pla
    sta $0100,x
    inx
    cpx #bridgeSize
    bne restore
    pla
    tay
    lda profile-8,y
    sta activeKind
    jsr publish               ; publish type and curDrive while IRQs remain masked
failed:
    plp
    rts
publish:
    tya
    jmp $d530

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
    txa
    bne :+
    jmp $c2a1               ; OpenDisk only after a successful SetDevice
:   rts
switchEnd:
