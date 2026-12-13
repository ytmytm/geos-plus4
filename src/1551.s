; Keep the original entry and the following allocator at their Plus/4 addresses.
.setcpu "6502"
.code
    .incbin "build/1551.bin", 0, $3f3
openDisk:
    ldy $8489
    lda $8486,y
    pha
    and #$bf
    sta $8486,y
    jsr attempt
    cpx #$21                ; NO_SYNC after returning from the other drive
    bne restore
    jsr attempt
restore:
    ldy $8489
    pla
    sta $8486,y
    rts
attempt:
    jsr $92c6               ; NewDisk
    txa
    bne done
    jsr $92e4               ; GetDirHead sets r4 to $8200
    txa
    bne done
    stx $0c
    lda #$82
    sta $0d
    jsr $923e               ; ChkDkGEOS preserves r4
    lda #$90
    sta $0a
    ldx #$0c
    jsr $c298
    ldx #$0a
    ldy #$0c
    lda #18
    jsr $c268
    ldx #0
done:
    rts
    .assert *-openDisk = $943b-$93f3, error, "OpenDisk size"
    .incbin "build/1551.bin", $43b
