; Prototype for a committed GEOS slot map. No bus I/O.
.setcpu "6502"
.export resolve, slots, kind, baseLo, baseHi
.export IEC, TCBM1551, TCBM2SD, RAMDISK
IEC      = 1
TCBM1551 = 2
TCBM2SD  = 3
RAMDISK  = 4

; A = logical GEOS number. C set on missing or invalid entry.
; Success returns X = kind, A = IEC number or TCBM offset from $FEC0.
; For RAM disks Y:A is the first page in the Hannes allocation pool.
.code
resolve:
    cmp #8
    bcc missing
    cmp #12
    bcs missing
    tax
    ldy slots-8,x
    beq missing
    cpy #5
    bcs missing
    ldx kind-1,y
    cpx #IEC
    beq ready
    lda baseLo-1,y
    cpx #RAMDISK
    beq ram
    cpx #TCBM1551
    bcc missing
    cpx #TCBM2SD+1
    bcs missing
    cmp #0
    beq ready
    cmp #$30
    bne missing
ready:
    ldy #0
    clc
    rts
ram:
    pha
    lda baseHi-1,y
    tay
    pla
    clc
    rts
missing:
    sec
    rts

.segment "ROUTES"
; Only slots rotate. Device IDs 1..4 index the three stationary arrays.
slots:  .byte 0,0,0,0
kind:   .byte 0,0,0,0
baseLo: .byte 0,0,0,0
baseHi: .byte 0,0,0,0
