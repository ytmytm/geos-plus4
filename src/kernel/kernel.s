; GEOS 3.53 Plus/4. EnterDeskTop search and warm RESET path.
.setcpu "6502"
.include "../include/geos.inc"
.include "../include/device.inc"
.segment "LOADADDR"
    .word $bf40
.code
    .incbin "geoskernal.bf40-fcff.prg", 2, $c010-$bf40
    .assert * = IEC_PAIRS, lderror, "IEC table location"
; Each nibble holds an inverted IEC output pair and cassette idle.
highPairs:
.repeat 16,n
    .byte $88 | ((n&1)<<1) | ((n&2)>>1) | ((n&4)<<3) | ((n&8)<<1)
.endrepeat
lowPairs:
.repeat 16,n
    .byte $88 | ((n&2)>>1) | ((n&8)>>2) | ((n&1)<<4) | ((n&4)<<3)
.endrepeat
decode:
.repeat 16,n
    .byte 15 ^ (((n&1)<<3) | (n&6) | ((n&8)>>3))
.endrepeat
    .assert * = IEC_WINDOW, lderror, "IEC sampling window"
window:
; Wait for a safe line before the CLK edge. TED fetches attributes on
; scroll and scroll+1. Leave two more lines for the timed part of a byte.
    lda #8
    sta CPU_DATA
    lda $ff1d
    sec
    sbc $ff06
    and #6
    beq window
    cmp #6
    bcs window
    rts
checkPlatform:
    lda fileHeader+$57
    cmp #'4'
    bne reject
    beq checkMinor
    .assert * = $c05d, lderror, "EnterDeskTop entry"
    .incbin "geoskernal.bf40-fcff.prg", 2+$c05d-$bf40, $c06b-$c05d

savedDrive = $8868       ; restored by the original GetFile caller at $C0BE

search:
.ifdef EMBEDDED
    jsr ROM_DESKTOP_LOAD
    jmp $c0c4               ; original successful EnterDeskTop handoff
    .assert * = ROM_DESKTOP_LOAD, lderror, "DeskTop load service"
    php
    sei
    lda #ROM_DESKTOP
    jsr CALL_SERVICE
    plp
    rts
.else
    MoveB curDrive, savedDrive
retry:
    ldx #$fc             ; negative pass for RAM, then 0..3 for physical drives
next:
    txa
    pha
    clc
    adc savedDrive
    and #3
    tay
    txa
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
dialog:
    php
    sei
    lda #LOAD_DIALOG
    jsr CALL_SERVICE
    plp
dialogReady:
    jsr DoDlgBox
    jmp retry
.endif
    .res $32-(*-search), $ea

    .assert * = $c09d, lderror, "DeskTop drive selection"
    jsr SetDevice
    jsr openSelected
    txa
    bne reject
    sta r0L
    LoadW r6, $c006        ; DESK TOP
    jsr GetFile
    txa
    beq checkPlatform
reject:
    rts
checkMinor:
.if .defined(DESKTOP22)
    lda fileHeader+$5c
    cmp #'2'               ; DeskTop P/4 V2.2
.elseif .defined(TOPDESK)
    lda fileHeader+O_GHFNAME
    cmp #'T'               ; TopDesk P/4, after the platform digit
.else
    lda fileHeader+$5c
    cmp #'1'               ; paired DeskTop P/4 V2.1
.endif
    bne reject
    .assert * = $c0be, lderror, "DeskTop handoff"
    .incbin "geoskernal.bf40-fcff.prg", 2+$c0be-$bf40, SetDevice-$c0be
    jmp setDevice
    .incbin "geoskernal.bf40-fcff.prg", 2+$c2b3-$bf40, $ce96-$c2b3

; Stop the active drive before the GEOS kernel and its vectors disappear.
toBasic:
    sei
    jsr ExitTurbo
    lda #CLEAR_KERNEL
    jmp CALL_SERVICE

    .assert * = PRINTER_GET_FILE, lderror, "printer GetFile entry"
    lda r6L
    cmp #<PrntFilename
    bne diskFile
    lda r6H
    eor #>PrntFilename
    ora r0L
    bne diskFile
    lda #FETCH_PRINTER
    .assert *+1 = PRINTER_BANK, lderror, "printer selector"
    ldy #0
    php
    sei
    jsr CALL_SERVICE
    plp
    ldx #0
    rts
diskFile:
    jmp DISK_GET_FILE
    .res $2b-(*-toBasic), $ea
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
    .incbin "geoskernal.bf40-fcff.prg", 2+$fb6e-$bf40, $fc69-$fb6e
    .byte $f9               ; TED $FF08 selects both joystick ports
    .incbin "geoskernal.bf40-fcff.prg", 2+$fc6a-$bf40, $fc94-$fc6a

; The filtered sample has active-high fire in bit 6 or 7.
; Treat either or both as one GEOS button.
    lda $fb90
    cmp #$40
    lda #$80
    bcc :+
    asl
:   cmp mouseData
    beq joyDone
    sta mouseData
    smbf MOUSE_BIT, pressFlag
joyDone:
    .assert * = $fcac, lderror, "joystick return"
    .incbin "geoskernal.bf40-fcff.prg", 2+$fcac-$bf40
