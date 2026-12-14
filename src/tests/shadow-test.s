; Replace DeskTop after boot. All operations use T1 S0 on disposable images.
.setcpu "6502"
.include "../include/geos.inc"
.include "../include/device.inc"
.code
.export first, second, done
    sei
.ifdef SWITCH
    ; Seed an incorrect header without touching the image or its sensor.
    LoadW r1, SWITCH
    LoadW r4, $5000
    lda #SHADOW_RESET
    jsr SHADOW_CALL
    lda #$ff
    sta $5000               ; impossible directory link
    lda #SHADOW_FILL
    jsr SHADOW_CALL
    jsr readTwice
    jsr OpenDisk
    stx $520b
    jsr readTwice
    MoveB $5204, $520c      ; mismatch must drop the old T1 S0
    MoveB $5205, $520d
    jsr OpenDisk
    stx $520e
.endif
    jsr readTwice
.ifdef SWITCH
    jsr visitB
    jsr returnA
    jsr readTwice
    jsr visitB
.endif
first:
    ; Let the emulated write-protect sensor settle after monitor attachment.
    ldy #8                  ; cover the last 1541 transition after 2.4M drive cycles
:   ldx #0
:   dex
    bne :-
    dec counter
    bne :--
    dey
    bne :--
.ifdef SWITCH
    jsr returnA
.endif
    jsr readTwice
second:
    jsr neighbor
    LoadW r1, 1
    LoadW r4, $5100
    inc $5102
    jsr WriteBlock
    stx $5202
    jsr VerWriteBlock
    stx $5203
    jsr PurgeTurbo
    jsr EnterTurbo
    stx $5206
    jsr neighbor
    stx $520f
    MoveB SHADOW_HIT, $5210
    jsr readTwice
done:
    jmp done
neighbor:
    LoadW r1, $0101
    LoadW r4, $5300
    jmp ReadBlock
counter: .byte 0
readTwice:
    LoadW r1, $0001
    LoadW r4, $5000
    jsr ReadBlock
    stx $5200
    MoveB SHADOW_HIT, $5204
    LoadW r4, $5100
    jsr ReadBlock
    stx $5201
    MoveB SHADOW_HIT, $5205
    rts

.ifdef SWITCH
visitB:
    lda #9
    jsr SetDevice
    stx $5207
    jsr OpenDisk
    stx $5208
    rts
returnA:
    lda #8
    jsr SetDevice
    stx $5209
    jsr OpenDisk
    stx $520a
    rts
.endif
