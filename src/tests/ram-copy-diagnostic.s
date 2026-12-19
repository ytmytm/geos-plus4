; Private D81 diagnostic. Only record 0 differs from the paired DeskTop.
.setcpu "6502"
.include "../include/geos.inc"
.include "../desktop/desktop-layout.inc"
.segment "CVT"
.segment "OTHER"
.code
main:
.macro keepUntil address
    .incbin "desktop-sparse.cvt", recordOffset+(*-main), address-recordStart-(*-main)
.endmacro
freeCall = $1ea4
allocCall = $200c
message = $279a
    keepUntil freeCall
    jsr countFree
    keepUntil allocCall
    jsr allocate
    keepUntil message
    .byte "?: DISK FULL"
    keepUntil $574e
    ; Normal execution falls through this 13-byte NOP run.
    jmp $575b
allocate:
    LoadB message, 'A'
    lda r7L                 ; restore the LDA $10 immediately before PHA
    jmp NxtBlkAlloc
    .assert *-main = $575b-recordStart, error, "allocation hook"
    keepUntil $5a69
countFree:
    jsr CalcBlksFree
    jmp markFree
    keepUntil $5b1e
markFree:
    LoadB message, 'F'      ; the caller immediately reloads A and X
    rts
    .assert *-main = recordEnd-recordStart, error, "record length"
