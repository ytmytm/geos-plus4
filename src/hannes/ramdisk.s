; RAM1541. Reuse the Plus/4 directory, BAM and file routines.
.setcpu "6502"
.include "../include/geos.inc"
.include "hannes.inc"
.code
base:
.macro keep first, last
    .assert *-base = first-DISK_BASE, error, "D64 code offset"
    .incbin "build/tcbm2sd.overlay", first-DISK_BASE, last-first
.endmacro
.macro pad target
    .res target-DISK_BASE-(*-base), $ea
.endmacro
    keep DISK_BASE, $9004
    .word leave, leave, success, reject, success
    keep $900e, $9012
    .word verify
    keep $9014, $904d

ramFirst = HANNES_FIRST
.include "ram-gates.inc"
reject:
    ldx #DEV_NOT_FOUND
leave:
    rts
    pad $90d2
success:
    keep $90d2, $923e
verify:
    ldx #verifyGate-readGate
    jmp transfer
    pad $925e
    keep $925e, $926b
    ldx #0
    jmp transfer
    pad $92cb
    keep $92cb, $92d8
    ldx #writeGate-readGate
    jmp transfer
    pad $9331
    keep $9331, $957a

sectors:
    .res 17,21
    .res 7,19
    .res 6,18
    .res 5,17
.include "ram-transfer.inc"
    pad $96d2
