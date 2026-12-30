; Z077F stacked the requested record number. Invalidate the module on
; any error so a retry never branches into a partially loaded overlay.
    jsr OpenRecordFile
    pla
    cpx #0
    bne @failed
    sta V0422
    jsr PointRecord
    txa
    bne @failed
    lda V0425
    sta r7L
    lda V0425+1
    sta r7H
    cmp #>BASE_MOD_B
    bne @normal
    lda #<$05d0
    ldx #>$05d0
    bne @read
@normal:
    lda #<(OS_VARS-BASE_MOD_A)
    ldx #>(OS_VARS-BASE_MOD_A)
@read:
    sta r2L
    stx r2H
    jsr ReadRecord
    txa
    beq @loaded
@failed:
    lda #0
    sta V0422
    sec
    bcs Z07B7
@loaded:
    clc
