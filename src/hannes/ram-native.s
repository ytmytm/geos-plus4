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
    at $9097
    ldx #0
    rts
    at $909b
    ldx #verifyGate-readGate
    jmp transfer
    at $90a5
    ldx #0
    rts
    at $90b4
    LoadW r4, diskBlkBuf
    at $90bc
    ldx #0
    jmp transfer
    at $9101
    rts
    at $9111
    LoadW r4, diskBlkBuf
    at $9119
    ldx #writeGate-readGate
    jmp transfer
    at $915e
    ldx #0                   ; the RAM disk follows its logical slot
    rts
.include "ram-gates.inc"
.include "ram-transfer.inc"
.assert * <= $92bd, lderror, "RAM transport overlaps native FS"
