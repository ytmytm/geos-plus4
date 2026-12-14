; GEOS 3.53 Plus/4. EnterDeskTop search and warm RESET path.
.setcpu "6502"
.include "../include/geos.inc"
.include "../include/device.inc"
.segment "LOADADDR"
    .word $bf40
.code
    .incbin "geoskernal.bf40-fcff.prg", 2, $c06b-$bf40

savedDrive = $8868       ; restored by the original GetFile caller at $C0BE
.segment "SEARCH"
search:
    MoveB curDrive, savedDrive
retry:
    ldx #$fc             ; negative pass for RAM, then 0..3 for physical drives
next:
    txa
    clc
    adc savedDrive
    and #3
    tay
    txa
    pha
    eor driveType,y     ; SetDevice rejects empty slots before OpenDisk
    bmi skip
    tya
    ora #8
    jsr $c09d           ; success resets the stack at $C0D5 and never returns
skip:
    pla
    tax
    inx
    cpx #4
    bne next
    LoadW r0, $c010     ; original dialog
    jsr DoDlgBox
    jmp retry
    .res $32-(*-search), $ea

.segment "REST"
    .incbin "geoskernal.bf40-fcff.prg", 2+$c09d-$bf40, 3
    jsr openSelected
    .incbin "geoskernal.bf40-fcff.prg", 2+$c0a3-$bf40, SetDevice-$c0a3
    jmp setDevice
    .incbin "geoskernal.bf40-fcff.prg", 2+$c2b3-$bf40, $ce96-$c2b3

; Stop the active drive before the GEOS kernel and its vectors disappear.
toBasic:
    sei
    jsr ExitTurbo
    ldx #clearEnd-clearCode-1
:   lda clearCode,x
    sta $ffe0,x
    dex
    bpl :-
    jmp $ffe0
clearCode:
    ldx #$c0
    ldy #0
    sty r0L
    sty $ff06
    tya
page:
    stx r0H
:   sta (r0),y
    iny
    bne :-
    inx
    cpx #$fd
    bcc page
    .assert *-clearCode = $fff6-$ffe0, error, "system ROM handoff"
    sta $ff3e                ; continue in system ROM at $FFF9
clearEnd:
    .assert *-toBasic = $cec1-$ce96, error, "ToBASIC size"
    .incbin "geoskernal.bf40-fcff.prg", 2+$cec1-$bf40, $ced8-$cec1

; Keep $CEC1 stack setup, keyboard escape to ToBASIC and FirstInit.
; EnterDeskTop already calls $C332. Skip 1551 polling and GEOS BOOT.
.segment "WARM"
    jmp EnterDeskTop

.segment "SPARE"
    .include "device.s"


.segment "ENDHIGH"
    .incbin "geoskernal.bf40-fcff.prg", 2+$cf7a-$bf40, $d51d-$cf7a
.segment "AFTER"
    .incbin "geoskernal.bf40-fcff.prg", 2+$d54c-$bf40, $fb55-$d54c
.segment "POINTER"
    .incbin "geoskernal.bf40-fcff.prg", 2+$fb6e-$bf40
