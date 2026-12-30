; Record the source allocation decisions with each batch. Selecting the
; target can replace the driver's entire BAM, especially on 1581 drives.
batchSize = (DCOPYEND-DCOPYSTART)/256
.assert <DCOPYSTART = 0, error, "unaligned copy buffer"
@batch:
    jsr z709E
    cpx #0
    beq :+
    rts
:
    stx @count
    stx @finished
    jsr EnterTurbo
    cpx #0
    beq :+
    rts
:
    jsr InitForIO
@scan:
    lda r1L
    sta r6L
    lda r1H
    sta r6H
    jsr FindBAMBit
    bne @advance
    ldx @count
    lda r1L
    sta @tracks,x
    lda r1H
    sta @sectors,x
    jsr @buffer
    jsr ReadBlock
    cpx #0
    bne @ioError
    inc @count
@advance:
    jsr z7066
    cpx #INV_TRACK
    beq @last
    cpx #0
    bne @ioError
    lda @count
    cmp #batchSize
    bcc @scan
    bcs @flush
@last:
    inc @finished
@flush:
    jsr DoneWithIO
    lda r1L
    sta @next
    lda r1H
    sta @next+1
    lda #1
    tay
    jsr z6FEA
    cpx #0
    bne @return
    jsr EnterTurbo
    cpx #0
    bne @return
    jsr InitForIO
    ldx #0
@write:
    cpx @count
    beq @written
    stx @index
    lda @tracks,x
    sta r1L
    lda @sectors,x
    sta r1H
    jsr @buffer
    jsr z6FB9
    cpx #0
    bne @ioError
    ldx @index
    inx
    bne @write
@ioError:
    jmp DoneWithIO
@return:
    rts
@written:
    jsr DoneWithIO
    ldx #NO_ERROR
    lda @finished
    bne @ldone
    lda #1
    ldy #0
    jsr z6FEA
    cpx #0
    bne @return
    jsr GetDirHead
    cpx #0
    bne @return
    lda @next
    sta r1L
    lda @next+1
    sta r1H
    jmp @batch
@buffer:
    txa
    clc
    adc #>DCOPYSTART
    sta r4H
    lda #0
    sta r4L
    rts
@next: .word 0
@index: .byte 0
@finished: .byte 0
@count: .byte 0
@tracks: .res batchSize
@sectors: .res batchSize
