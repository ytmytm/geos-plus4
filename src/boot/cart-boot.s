; Keep both C332 calls, with the display disabled in the TED table
; until the GEOS pattern, attributes and configuration are complete.
.setcpu "6502"
.include "../include/geos.inc"
.segment "LOADADDR"
    .word $0900
.code
tedControl = $c31d+6        ; register table used by $C332
    ; Extend the initial jump into the unused disk reload entry at $0903.
    lda #$2b
    sta tedControl
    jmp $0924
    .incbin "build/boot.bin", 2+8, $1f-8
    .assert * = $091f, lderror, "initial GEOS clock"
    .byte 26, 12, 31, 12, 30   ; 2026-12-31 12:30, binary YY MM DD hh mm
    .incbin "build/boot.bin", 2+$24, $b8-$24
    .assert * = $09b8, lderror, "reference i_PutString"
    jsr $0e00              ; validate and install the selected input driver
.ifdef EMBEDDED
    jsr $c3b6              ; initialize TED attributes, keep the pattern from $C332
.else
    jsr $1000              ; Summary::draw, checked by the cartridge linker
.endif
    lda #$3b
    sta tedControl
    sta $ff06
    jsr $0e03              ; commit a pending calibration with TED visible
    jmp autoExec
    .res $e8-$b8-20, 0
loadDesktop:
.ifdef TOPDESK
    ; Record 0 covers the booter and AUTO_EXEC. Start in high RAM so
    ; a failed class check can retry without returning to overwritten code.
    jmp EnterDeskTop
.else
.ifdef EMBEDDED
    .include "../include/device.inc"
    jsr ROM_DESKTOP_LOAD
    jmp $09fa               ; original screen initialization and StartAppl
    .res $12-(*-loadDesktop), 0
    .incbin "build/boot.bin", $ea+$12, $0a11-$09fa
.else
    LoadB r0L, 0
    LoadW r6, $c006
    jsr GetFile
    txa
    bne retry
    lda fileHeader+$57
    cmp #'4'
    bne retry
    lda fileHeader+$5c
    cmp #'1'
    bne retry
    jsr $c3b6
    jmp $c0c4
retry:
    jmp EnterDeskTop       ; retry with the normal drive search
    .res $2f-(*-loadDesktop), 0
    .incbin "build/boot.bin", $119
.endif
.endif
    .assert * <= $0b00, lderror, "booter overlaps SFX payload"
.include "autoexec.s"
