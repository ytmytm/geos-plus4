; Run only on a disposable disk after EnterDeskTop has reloaded record 0.
.setcpu "6502"
.include "../include/geos.inc"
.code
    jmp transfer
    jmp dos
initialize: .byte "I"
transfer:
    sei
.ifdef LAST
    ; Prime the cache with the old contents before overwriting this sector.
    LoadW r1, LAST
    LoadW r4, $5100
    jsr ReadBlock
    stx $5208
.else
    LoadW r1, $0001         ; track 1, sector 0
.endif
    LoadW r4, $5000
    jsr WriteBlock
    stx $5200
    jsr VerWriteBlock
    stx $5201
    inc $5002               ; force a mismatch near the start of the sector
    jsr VerWriteBlock
    stx $5202
    ldx #$5a
    jsr ExitTurbo
    stx $5203
    ldy curDrive
    lda _turboFlags,y
    sta $5204
    jsr EnterTurbo
    stx $5205
    ldy curDrive
    lda _turboFlags,y
    sta $5206
    LoadW r4, $5100
    jsr ReadBlock
    stx $5207
    ; Return to BASIC with the turbo server still active.
    jmp ToBASIC

; At the BASIC prompt, confirm that DOS is accepting ordinary commands again.
dos:
    lda #1
    ldx #<initialize
    ldy #>initialize
    jsr $ffbd
    lda #15
    ldx #UNIT
    ldy #15
    jsr $ffba
    jsr $ffc0
    bcs done
    ldx #15
    jsr $ffc6
    bcs done
    jsr $ffcf
    sta $5208
    jsr $ffcf
    sta $5209
    jsr $ffcc
    lda #15
    jsr $ffc3
done:
