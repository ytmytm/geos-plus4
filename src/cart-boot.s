; Preserve the checked reference booter and replace its static credit only
; in the SFX build. OpenDisk, error handling and GetFile stay in place.
.setcpu "6502"
.segment "LOADADDR"
    .word $0900
.code
    .incbin "build/boot.bin", 2, $b8
    .assert * = $09b8, lderror, "reference i_PutString"
    jsr $1000              ; Summary::draw, checked by the cartridge linker
    jmp loadDesktop
    .res $e8-$b8-6, 0
loadDesktop:
    .incbin "build/boot.bin", $ea
    .assert * <= $0b00, lderror, "booter overlaps SFX payload"
