; Keep the original entry and the following allocator at their Plus/4 addresses.
.setcpu "6502"
.include "geos.inc"
.code
    .incbin "build/1551.bin", 0, $3f3
openDisk:
    ldy curDrive
    lda _driveType,y
    pha
    and #$bf
    sta _driveType,y
    jsr attempt
    cpx #NO_SYNC            ; retry after returning from the other drive
    bne restore
    jsr attempt
restore:
    ldy curDrive
    pla
    sta _driveType,y
    rts
attempt:
    jsr $92c6               ; NewDisk
    bnex done
    jsr $92e4               ; GetDirHead sets r4 to $8200
    bnex done
    stx r5L
    LoadB r5H, >curDirHead
    jsr $923e               ; ChkDkGEOS preserves r4
    LoadB r4L, OFF_DISK_NAME
    ldx #r5
    jsr GetPtrCurDkNm
    ldx #r4
    ldy #r5
    lda #18
    jsr CopyFString
    ldx #0
done:
    rts
    .assert *-openDisk = $943b-$93f3, error, "OpenDisk size"
    .incbin "build/1551.bin", $43b
