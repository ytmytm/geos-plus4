; Shared Hannes LRU. A tag packs the server identity into the high
; two sector bits. The track is zero for a free page.
.scope Cache
.segment "CACHECODE"
counts = $f6af             ; number of live sectors per track in this bank
tracks = $f700
tags = $f800
prevPage = $f900
prevBank = $fa00
nextPage = $fb00
nextBank = $fc00
; Links use the physical page and selector. Page $FF in the control
; bank is the sentinel, with next = newest and prev = oldest.
root = $ff
control = SHADOW_CONTROL
bridge = $0120
; The leading bytes of the saved gate are dead after the JSR at $0115.
page = $0100
bank = $0101
left = $0102
right = $0104
owner = $0106
key = $0107
route:
    .assert * = SHADOW_ENTRY, lderror, "resident cache entry"
    cmp #SHADOW_FILL
    bcc :+
    beq fillPending
    jmp swap
fillPending:
    lda pending
    sta key
    jmp fill
:
    pha
    and #3
    lsr
    ror
    ror
    sta owner
    ora r1H
    sta key
    sta pending
    pla
    cmp #SHADOW_LOOKUP
    bcs lookup
    ; Only the server reporting a media change loses its entries.
    ldy firstBank
resetBank:
    sty HANNES_REG
    ldx firstPage
resetPage:
    cpx #$f4
    beq resetNext
    lda tracks,x
    beq skip
    bmi skip                ; page held by a desk accessory
    lda tags,x
    and #$c0
    cmp owner
    bne skip
    jsr discard
    lda #0
    sta tracks,x
skip:
    inx
    bne resetPage
resetNext:
    iny
    cpy #control+1
    bne resetBank
miss:
    ldy #0
    ldx #HANNES_HOME
    rts

lookup:
    ldy firstBank
searchBank:
    sty HANNES_REG
    ldx r1L
    lda counts,x
    beq next
    lda key
    ldx firstPage
search:
    cmp tags,x
    bne advance
    lda tracks,x
    cmp r1L
    beq hit
    lda key
advance:
    inx
    cpx #$f4
    bne search
next:
    iny
    cpy #control+1
    bne searchBank
    beq miss

fill:
    ldy firstBank
freeBank:
    sty HANNES_REG
    lda freePages
    beq full
    ldx firstPage
findFree:
    lda tracks,x
    beq vacant
    inx
    bne findFree
full:
    iny
    cpy #control+1
    bne freeBank
    ldx prevPage+root
    ldy prevBank+root
    sty HANNES_REG
    jsr discard
vacant:
    dec freePages
    txa
    ldx r1L
    inc counts,x
    tax
    lda r1L
    sta tracks,x
    lda key
    sta tags,x
    lda #$99                ; STA abs,Y
    bne promote
hit:
    jsr unlink
    lda #$b9                ; LDA abs,Y
promote:
    pha
    stx page
    sty bank
    lda #control
    sta HANNES_REG
    ldx nextPage+root
    ldy nextBank+root
    lda page
    sta nextPage+root
    sty HANNES_REG
    sta prevPage,x
    lda bank
    sta prevBank,x
    lda #control
    sta HANNES_REG
    lda bank
    sta nextBank+root
    sta HANNES_REG
    txa
    ldx page
    sta nextPage,x
    tya
    sta nextBank,x
    lda #root
    sta prevPage,x
    lda #control
    sta prevBank,x

    jmp copyPage
copySwap:
    pha
copyPage:
    ; Only the page mover needs common RAM. Preserve the caller's stack.
    ldx #size-1
:   lda bridge,x
    pha
    lda move,x
    sta bridge,x
    dex
    bpl :-
    lda page
    sta dataPage
    lda bank
    sta dataBank
    tsx
    lda $0101+size,x
    sta operation
    jsr bridge
    ldx #0
:   pla
    sta bridge,x
    inx
    cpx #size
    bne :-
    pla
    ldy #0
    cmp #$b9
    bne :+
    iny
:   ldx #HANNES_HOME
    rts

discard:
    inc freePages
    stx page
    lda tracks,x
    tax
    dec counts,x
    ldx page
; Splice X in bank Y out of a circular list. Return in the same bank.
unlink:
    stx page
    sty bank
    lda prevPage,x
    sta left
    lda prevBank,x
    sta left+1
    lda nextPage,x
    sta right
    lda nextBank,x
    sta right+1
    ldx left
    ldy left+1
    lda right
    sty HANNES_REG
    sta nextPage,x
    lda right+1
    sta nextBank,x
    sta HANNES_REG
    ldx right
    lda left
    sta prevPage,x
    tya
    sta prevBank,x
    ldx page
    ldy bank
    sty HANNES_REG
    rts

; One outstanding LdDeskAcc, matching the single native return frame.
; Reserve whole pages at the tail. On RAM1541 the last three banks
; contain the disk except for a single page, so use the preceding bank.
swap:
    cmp #swapSave
    bne restore
    MoveB r4H, appStart
    MoveB r2H, appEnd
    lda #$99
    bne begin
restore:
    lda #$b9
begin:
    sta direction
    MoveB appStart, r4H
    LoadB r4L, 0
    ldx #$f3
again:
    ldy #control
    lda firstPage
    cmp #$f3
    bne :+
    ldy #$7b
:   lda direction
    sty HANNES_REG
    cmp #$99
    bne release
    lda tracks,x
    beq reserve
    jsr discard
reserve:
    dec freePages
    lda #$ff
    bne mark
release:
    inc freePages
    lda #0
mark:
    sta tracks,x
    stx page
    sty bank
    lda #control
    sta HANNES_REG
    lda direction
    jsr copySwap
    ldx page
    dex
    inc r4H
    lda appEnd
    cmp r4H
    bcs again
    jmp miss
appStart: .byte 0
appEnd: .byte 0
direction: .byte 0

move:
    ldy #0
loop:
    ldx #HANNES_HOME
    stx HANNES_REG
    lda (r4),y
select:
    ldx #0
    stx HANNES_REG
access:
    sta $1000,y
    ldx #HANNES_HOME
    stx HANNES_REG
    sta (r4),y
    iny
    bne loop
    ldx #control
    stx HANNES_REG
    rts
size = *-move
dataBank = bridge+select-move+1
operation = bridge+access-move
dataPage = operation+2

freePages: .byte 0
pending: .byte 0
firstBank: .byte 0
firstPage: .byte 0
    .assert * <= counts, lderror, "cache code overlaps index"
    .export firstBank, firstPage
.endscope
