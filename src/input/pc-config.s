; Run from the disposable summary code, after TED has been enabled.
.segment "CONFIG"
.export pcBoot, pcError
data = diskBlkBuf+2
profile = data+(limits-inputBase)

.macro checkProfile error, missing
    jsr locate
    bne error
    LoadW r4, diskBlkBuf
    jsr GetBlock
    bnex error
    lda diskBlkBuf          ; the 368-byte driver must have a second sector
    beq missing

    ; Allow a different PC JOY revision with the same calibration layout.
    lda data+(inputId-inputBase)
    cmp #3
    bne error
.endmacro

pcBoot:
    lda inputChoice
    cmp #3
    bne pcDone
    lda saveCalibration
    beq pcDone
.ifdef MAGIC
    jsr readProfile
    bne pcError
.else
    checkProfile pcError, pcError
.endif
    ldx #7
:   lda limits,x
    sta profile,x
    dex
    bpl :-
    jsr PutBlock
    bnex pcError
pcDone:
    rts
pcError:
    ; The measured settings are already active for this session.
    jsr i_PutString
    .word 40
    .byte 134,BOLDON,"PC JOY calibration not saved",PLAINTEXT,0
    rts

.ifdef MAGIC
; Z set only for a complete first sector with the PC JOY layout.
readProfile:
    checkProfile profileDone, invalidProfile
profileDone:
    rts
invalidProfile:
    lda #1
    rts
.endif
