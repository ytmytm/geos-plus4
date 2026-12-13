; GEOS 3.53 Plus/4. EnterDeskTop search and warm RESET path.
.setcpu "6502"
.include "device.inc"
.segment "LOADADDR"
    .word $bf40
.code
    .incbin "geoskernal.bf40-fcff.prg", 2, $c06b-$bf40

.segment "SEARCH"
search:
    lda $8489           ; curDrive
    sta $8868           ; the original code restores this number after GetFile
retry:
    ldx #0
next:
    txa
    clc
    adc $8868
    and #3
    tay
    lda $848e,y         ; driveType, skip unused slots
    beq skip
    txa
    pha
    tya
    ora #8
    jsr $c09d           ; success resets the stack at $C0D5 and never returns
    pla
    tax
skip:
    inx
    cpx #4
    bne next
    lda #$c0
    sta $03
    lda #$10
    sta $02
    jsr $c256           ; original dialog
    jmp retry
    .res $32-(*-search), $ea

.segment "REST"
    .incbin "geoskernal.bf40-fcff.prg", 2+$c09d-$bf40, 3
    jsr openSelected
    .incbin "geoskernal.bf40-fcff.prg", 2+$c0a3-$bf40, $c2b0-$c0a3
    jmp setDevice
    .incbin "geoskernal.bf40-fcff.prg", 2+$c2b3-$bf40, $ced8-$c2b3

; Keep $CEC1 stack setup, keyboard escape to ToBASIC and FirstInit.
; EnterDeskTop already calls $C332. Skip 1551 polling and GEOS BOOT.
.segment "WARM"
    jmp $c22c

.segment "SPARE"
    .include "device.s"
    .res $cf7a-$cedb-(*-deviceBank), 0

.segment "ENDHIGH"
    .incbin "geoskernal.bf40-fcff.prg", 2+$cf7a-$bf40, $d537-$cf7a
    .byte 12                 ; publish disk type and number for A through D
    .incbin "geoskernal.bf40-fcff.prg", 2+$d538-$bf40
