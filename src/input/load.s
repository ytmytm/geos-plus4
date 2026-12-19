; Stage the selected driver before replacing the live joystick.
.segment "INPUTLOAD"
.export limits
.scope Loader
.export loadInput, readInput, installInput, inputReady
buffer = $1800
loadInput:
    .assert * = $0e00, lderror, "boot input hook"
    jmp select
    .assert * = $0e03, lderror, "calibration hook"
    jmp pcBoot
select:
    ldy inputChoice
    beq finished
    cpy #keyboardMode
    bne :+
    jmp installKeyboard
:
.ifndef MAGIC
    ldx #0
next:
    dey
    beq selected
:   lda names,x
    inx
    cmp #0
    bne :-
    beq next
selected:
    stx row
.endif
    lda rememberedInput
    cmp inputChoice
    bne readInput
    jsr validate
    beq installInput
readInput:
.ifdef MAGIC
    php
    sei
    lda inputChoice
    ora #ROM_INPUT
    jsr CALL_SERVICE
    plp
    lda inputChoice
    cmp #3
    bne installInput
    lda saveCalibration
    bne installInput
    jsr readProfile
    bne installInput
    ldx #7
:   lda profile,x
    sta buffer+(limits-inputBase),x
    dex
    bpl :-
    bmi installInput
.else
    jsr locate
    bne failed
    LoadW r2, inputLength
    LoadW r7, buffer
    jsr ReadFile
    bnex failed
    lda r2L
    ora r2H
    bne failed
    jsr validate
    beq installInput
failed:
    LoadB inputChoice, 0
.endif
finished:
    rts
installInput:
    php
    sei
    ldx #0
:   lda buffer,x
    sta inputBase,x
    lda buffer+inputLength-256,x
    sta inputBase+inputLength-256,x
    inx
    bne :-
    lda inputChoice
    cmp #3
    bne init
    lda saveCalibration
    beq init
    ldx #7
:   lda calibration,x
    sta limits,x
    dex
    bpl :-
init:
    jsr inputBase
    plp
inputReady:
    rts

; Z set on a matching GEOS sequential file, r1 points to its first block.
; Repeat the lookup when saving even if the driver was retained in RAM.
locate:
.ifdef MAGIC
    LoadW r6, names
.else
    lda row
    clc
    adc #<names
    sta r6L
    lda #>names
    adc #0
    sta r6H
.endif
    jsr FindFile
    bnex return
    lda dirEntryBuf+OFF_GFILE_TYPE
    cmp #INPUT_DEVICE
    bne return
    lda dirEntryBuf+OFF_GSTRUC_TYPE
    bne return
    LoadW r9, dirEntryBuf
    jsr GetFHdrInfo
    bnex return
    ldx #6
:   lda fileHeader+O_GHCMDR_TYPE,x
    cmp expected,x
    bne return
    dex
    bpl :-
    inx                     ; X = 0, Z set after the final DEX to $FF
return:
    rts

; Identify a compatible driver without tying the ROM to its code bytes.
validate:
    lda buffer+(inputId-inputBase)
    cmp inputChoice
    bne done
    ldx #6
:   lda buffer,x
    cmp #$4c                ; JMP absolute
    bne done
    dex
    dex
    dex
    bpl :-
    ldx #0                  ; Z set
done:
    rts
expected:
    .byte $80 | USR, INPUT_DEVICE, 0
    .word inputBase, inputBase+inputLength
.ifdef MAGIC
names: .byte "PC JOY",0
.else
row: .byte 0
names:
    .include "../../build/input/names.inc"
.endif
    .include "keyboard.inc"
    .include "pc-config.s"
.endscope
