; Run from the disposable summary code, after TED has been enabled.
.segment "CONFIG"
.export pcBoot, pcError
data = diskBlkBuf+2
profile = data+(limits-inputBase)

pcBoot:
    lda inputChoice
    cmp #3
    bne pcDone
    lda saveCalibration
    beq pcDone
    jsr locate
    bne pcError
    LoadW r4, diskBlkBuf
    jsr GetBlock
    bnex pcError
    lda diskBlkBuf          ; the 368-byte driver must have a second sector
    beq pcError

    ; Allow a different PC JOY revision with the same calibration layout.
    lda data+(inputId-inputBase)
    cmp #3
    bne pcError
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
