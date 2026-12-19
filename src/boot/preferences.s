; Startup preferences in home RAM under the system ROM. An XOR checksum covers all eight bytes.
.export readPreferences, savePreferences, cacheRequest
prefs = BOOT_PREFS
saved: .byte "P4",2
savedUnit: .byte 0
savedInput: .byte 0
savedShadow: .byte 0
savedBanks: .byte 0
savedRAM: .byte 0
prefsSize = *-saved

readPreferences:
    php
    sei
    sta $ff3f
    lda prefs+prefsSize
    ldx #prefsSize-1
:   pha
    lda prefs,x
    sta saved,x
    pla
    eor prefs,x
    dex
    bpl :-
    cmp #0
    bne prefsDone
    lda saved
    cmp #'P'
    bne prefsDone
    lda saved+1
    cmp #'4'
    bne prefsDone
    lda saved+2
    cmp #2
    beq current
    cmp #1
    bne prefsDone
    lda savedInput
    cmp #4
    bcc current
    LoadB savedInput, 0      ; the old profile 4 was retired
current:
    lda savedInput
    cmp #inputCount
    bcs prefsDone
    lda savedShadow
    cmp #2
    bcs prefsDone
    sta cacheRequest
    MoveB savedInput, inputChoice
    sta rememberedInput
    ldx savedUnit
    cpx #8
    bcc memory
    cpx #12
    bcs memory
    lda profiles-8,x
    beq memory
    stx bootUnit+1
memory:
    lda hannesBanks
    beq prefsDone
    cmp savedBanks
    bne prefsDone
    ldy savedRAM
    beq prefsDone
    cpy #4
    bcs prefsDone
    cmp requiredBanks-1,y
    bcc prefsDone
findSlot:
    jsr freeSlot
    bcs prefsDone
    sty ramChoice
    sty retainedRAM
    stx ramUnit
prefsDone:
    sta $ff3e
    plp
    rts

savePreferences:
    LoadB saved, 'P'
    LoadB saved+1, '4'
    LoadB saved+2, 2
    MoveB bootUnit+1, savedUnit
    MoveB inputChoice, savedInput
    MoveB cacheRequest, savedShadow
    MoveB hannesBanks, savedBanks
    MoveB ramChoice, savedRAM
    lda #0
    ldx #prefsSize-1
:   pha
    lda saved,x
    sta prefs,x
    pla
    eor saved,x
    dex
    bpl :-
    sta prefs+prefsSize
    .assert prefs+prefsSize+1 = $fff6, error, "preferences overlap reset stub"
    rts

requiredBanks: .byte 3,7,15
