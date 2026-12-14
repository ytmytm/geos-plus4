; Startup preferences in home RAM under the system ROM. The second copy
; is inverted so constant RAM patterns cannot masquerade as a profile.
.export readPreferences, savePreferences, cacheRequest
prefs = $ffb0
saved: .byte "P4",1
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
    ldx #prefsSize-1
:   lda prefs,x
    sta saved,x
    eor prefs+prefsSize,x
    cmp #$ff
    bne prefsDone
    dex
    bpl :-
    lda saved
    cmp #'P'
    bne prefsDone
    lda saved+1
    cmp #'4'
    bne prefsDone
    lda saved+2
    cmp #1
    bne prefsDone
    lda savedInput
    cmp #5
    bcs prefsDone
    lda savedShadow
    cmp #2
    bcs prefsDone
    sta cacheRequest
    MoveB savedInput, inputChoice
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
    cmp #15
    beq findSlot
    cpy #2
    bcs prefsDone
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
    LoadB saved+2, 1
    MoveB bootUnit+1, savedUnit
    MoveB inputChoice, savedInput
    MoveB cacheRequest, savedShadow
    MoveB hannesBanks, savedBanks
    MoveB ramChoice, savedRAM
    ldx #prefsSize-1
:   lda saved,x
    sta prefs,x
    eor #$ff
    sta prefs+prefsSize,x
    dex
    bpl :-
    rts
