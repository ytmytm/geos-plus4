; Replace only the IEC transport. Keep native vectors, directory and BAM.
.setcpu "6502"
.include "../include/geos.inc"
.include "hannes.inc"
.include "../include/device.inc"
.code
base:
.macro at target
    .res target-DISK_BASE-(*-base), $ea
.endmacro
NATIVE_RAM = 1
ramFirst = $70
    at $904c
sectors:
.repeat 2
    .res 17,21
    .res 7,19
    .res 6,18
    .res 5,17
.endrepeat
    at $9096
    ldx #0
    rts
    at $90aa
    ldx #verifyGate-readGate
    jmp transfer
    at $90b4
    ldx #0
    rts
    at $90b9
    LoadW r4, diskBlkBuf
    at $90c1
    ldx #0
    jmp transfer
    at $9102
    rts
    at $9118
    LoadW r4, diskBlkBuf
    at $9120
    ldx #writeGate-readGate
    jmp transfer
.include "ram-gates.inc"
.include "ram-transfer.inc"
.assert * <= $92bd, lderror, "RAM transport overlaps native FS"
