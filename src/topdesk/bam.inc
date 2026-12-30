; Validation and undelete must not page out a partially rebuilt bitmap.
; Keep 40/1 at dir2Head and 40/2 in the overlay until PutDirHead.
.scope P4
.include "../include/device.inc"
.endscope
p4Head:
    jsr GetDirHead
    txa
    bne headReturn
    jsr is81
    bne headReturn
    jsr pointSecond
    jsr GetBlock
    lda #0
    sta r1H
    sta r4L
    lda #>curDirHead
    sta r4H
headReturn:
    rts
is81:
    lda curType
    and #ST_DMODES
    cmp #Drv1581
    rts
pointSecond:
    lda #40
    sta r1L
    lda #2
    sta r1H
    lda #<p4Second
    sta r4L
    lda #>p4Second
    sta r4H
    rts
p4Commit:
    jsr is81
    bne writeHeader
    jsr pointSecond
    jsr PutBlock
    txa
    bne headReturn
    lda #1
    sta P4::NATIVE_STATE+2
    sta P4::NATIVE_STATE+3
writeHeader:
    jmp PutDirHead

; $9048 is Add2 on the Plus/4. Use the resident driver's bit lookup for
; tracks handled by its current BAM page. Keep the 1581 second half local.
p4Allocate:
    jsr is81
    bne lookup
    lda r6H
    cmp #40
    bcs invalid
    lda r6L
    cmp #41
    bcc lookup
    cmp #81
    bcs invalid
    sec
    sbc #41
    asl
    sta r7H
    asl
    adc r7H
    adc #16
    sta r7H
    lda r6H
    and #7
    tax
    lda bits,x
    sta r8H
    lda r6H
    lsr
    lsr
    lsr
    sec
    adc r7H
    tax
    lda p4Second,x
    and r8H
    beq invalid
    eor p4Second,x
    sta p4Second,x
    ldx r7H
    dec p4Second,x
    jmp allocated
lookup:
    jsr FindBAMBit
    beq invalid
    jsr is81
    beq first81
    lda r6L
    cmp #36
    bcs second71
    lda curDirHead,x
    eor r8H
    sta curDirHead,x
    jmp count
first81:
    lda dir2Head,x
    eor r8H
    sta dir2Head,x
    ldx r7H
    dec dir2Head,x
    jmp allocated
second71:
    lda dir2Head,x
    eor r8H
    sta dir2Head,x
count:
    ldx r7H
    dec curDirHead,x
allocated:
    ldx #0
    rts
invalid:
    ldx #BAD_BAM
    rts
bits: .byte 1,2,4,8,16,32,64,128
p4Second: .res 256
