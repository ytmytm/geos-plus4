; Shared Hannes LRU. A tag packs the server identity into the high
; two sector bits. The track is zero for a free page.
.scope Cache
.segment "CACHECODE"
written = $f7f8            ; four drop flags each for 18/0 and 40/0
tracks = $f700
counts = tracks            ; pages $00..$0F are never in the LRU
trackMask = $0f
tags = $f800
prevPage = $f900
prevBank = $fa00
nextPage = $fb00
nextBank = $fc00
; Links use the physical page and selector. Page $FF in the control
; bank is the sentinel, with next = newest and prev = oldest.
root = $ff
control = SHADOW_CONTROL
bridge = $011d
; The leading bytes of the saved gate are dead after the JSR at $0115.
page = $0100
bank = $0101
left = $0102
right = $0104
owner = $0106
key = $0107
different = $0108
request = different         ; dead before the physical comparison
route:
    .assert * = SHADOW_ENTRY, lderror, "resident cache entry"
    cmp #SHADOW_FILL
    bcc :+
    beq fillPending
    jmp swap
fillPending:
    ; A checked hit was reported as a miss. Compare only after the
    ; physical read succeeded. The next request cancels a failed read.
    lda pending
    sta key
    ldx checkPage
    beq insert
    ldy checkBank
    sty HANNES_REG
    jsr unlink
    lda #0
    sta different
    lda #$d9                ; CMP abs,Y, preserve the physical data
    jsr promote             ; keep the reference near the front of the LRU
    lda different
    beq miss
    jsr reset
insert:
    jmp fill
:
    ldx #0
    stx checkPage
    sta request
    and #3
    sta slot
    lsr
    ror
    ror
    ora r1H
    sta key
    sta pending
    lda request
    cmp #SHADOW_LOOKUP
    bcs lookup
reset:
    ldx slot
    lda #0
    sta written,x
    sta written+4,x
    lda key
    and #$c0
    sta owner
    ; Only this physical server loses its entries.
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
skip:
    inx
    bne resetPage
resetNext:
    iny
    cpy #control+1
    bne resetBank
miss:
    ldy #0
    ldx #HANNES_RESET       ; cacheGate needs INX to return zero
    rts

lookup:
    ldy firstBank
searchBank:
    sty HANNES_REG
    lda r1L
    and #trackMask
    tax
    lda counts,x
    beq next
    lda key
    ldx firstPage
search:
    cmp tags,x
    bne advance
    lda tracks,x
    cmp r1L
    beq found
    lda key
advance:
    inx
    cpx #$f4
    bne search
next:
    iny
    cpy #control+1
    bne searchBank
sectorMissing:
    lda r1H
    bne miss
    ; A D81 may also write 18/0 as ordinary data. Keep separate flags
    ; so that this does not hide a preceding write to its 40/0 header.
    ldx slot
    lda r1L
    cmp #18
    beq :+
    cmp #40
    bne miss
    txa
    ora #4
    tax
:   lda request
    cmp #SHADOW_DROP
    bcc readMiss
    sta written,x
    bne miss
readMiss:
    lda written,x
    beq :+
    lda #0
    sta written,x
    beq miss
:   lda r4L
    bne miss
    lda r4H
    cmp #>curDirHead
    bne miss
    jmp reset
found:
    lda request
    cmp #SHADOW_DROP
    bcc readHit
    jsr discard
    lda #control
    sta HANNES_REG
    bne sectorMissing
readHit:
    ; Read the GEOS header into $8200 from disk even on a hit. D81
    ; streams the two BAM pages through $8900 instead of keeping both.
    lda r4L
    bne hit
    lda r4H
    cmp #>curDirHead
    beq check
    cmp #$89
    bne hit
    lda request             ; a real 1581 has already sampled PA7 via $87
    cmp #SHADOW_IMAGE
    bcc hit
    lda r1L
    cmp #40
    bne hit
check:
    lda #control
    sta HANNES_REG
    stx checkPage
    sty checkBank
    jmp miss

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
    stx page
    lda r1L
    and #trackMask
    tax
    inc counts,x
    ldx page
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
    ldy #0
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
:   ldx #HANNES_RESET       ; cacheGate needs INX to return zero
    rts

discard:
    inc freePages
    stx page
    lda tracks,x
    and #trackMask
    tax
    dec counts,x
    ldx page
    lda #0
    sta tracks,x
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
    ldy #HANNES_512_BASE+3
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

move:
    ldx #HANNES_HOME
    stx HANNES_REG
loop:
    lda (r4),y
select:
    ldx #0
    stx HANNES_REG
access:
    sta $1000,y
    beq :+
    stx different           ; nonzero bank selector on any unequal byte
:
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

; Only pages $10..$F3 can hold sectors. The installer zeroes tracks
; after setting the bank layout, so keep layout bytes in tags instead.
checkPage = tracks+$f4
checkBank = tracks+$f5
pending   = tracks+$f6
slot      = tags+$f9
appStart  = tracks+$f7
appEnd    = tags+$f7
direction = tags+$f8
freePages = tags+$f4
firstBank = tags+$f5
firstPage = tags+$f6
    .out .sprintf("cache spare: %d", $300-(*-route))
    .assert * <= counts, lderror, "cache code overlaps index"
    .export firstBank, firstPage
.endscope
