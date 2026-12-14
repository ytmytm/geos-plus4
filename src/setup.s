; Keyboard setup. The normal TED screen contains the live probe.
; Use an alternate text screen above the two staged drive programs.
.export setup, setupWait, setupKey, calInputKey, timerKey, calibrateKey
screen = $6400
colors = $6000
timerLine = screen+40*20
setup:
    ldx #39
:   lda timerText,x
    sta timerLine,x
    dex
    bpl :-
    LoadB bootSeconds, 10
show:
    ldx #39
:   lda #$20
    sta screen+40*10,x      ; remove the detection message
    lda #$63
    sta colors+40*3,x
    sta colors+40*13,x
    lda title,x
    sta screen+40*3,x
    lda choices,x
    sta screen+40*7,x
    lda actions,x
    sta screen+40*13,x
    lda inputOption,x
    sta screen+40*15,x
    lda ramOption,x
    sta screen+40*17,x
    dex
    bpl :-
    ldx #3
slot:
    txa
    pha
    lda profiles,x
    cmp #PROFILE_1571
    bcc :+
    sbc #PROFILE_1571-4
:   asl
    asl
    asl
    tay
    lda column,x
    tax
:   lda models,y
    sta screen+40*9,x
    inx
    iny
    tya
    and #7
    bne :-
    pla
    tax
    dex
    bpl slot
    lda RAM_REQUEST
    cmp #'R'
    beq redraw
    LoadB RAM_REQUEST, 0
redraw:
    ldy #3
:   lda #$20
    ldx column,y
    sta screen+40*7,x
    lda #$71
    sta colors+40*7+2,x
    dey
    bpl :-
    ldy bootUnit+1
    ldx column-8,y
    lda #$3e
    sta screen+40*7,x
    lda #$75
    sta colors+40*7,x
    sta colors+40*7+2,x
    jsr ramSlot
    ldy #0
    lda #$2d
    cpx #0
    beq drawSlot
    txa
    sec
    sbc #7
drawSlot:
    sta screen+40*17+20
    cpx #0
    beq drawState
    ldy #3
    lda RAM_REQUEST
    cmp #'R'
    bne drawState
    ldy #6
drawState:
    ldx #0
:   lda states,y
    sta screen+40*17+28,x
    iny
    inx
    cpx #3
    bne :-
    ldx #11
:   lda #' '
    ldy inputChoice
    cpy #3
    bne :+
    lda calLabel,x
:   sta screen+40*16+3,x
    dex
    bpl :--
    lda inputChoice
    asl
    asl
    asl
    tax
    ldy #0
:   lda inputNames,x
    sta screen+40*15+20,y
    inx
    iny
    cpy #8
    bne :-
setupWait:
    lda bootSeconds
    beq manual
    jsr countdown
    bcs startBoot
manual:
    lda #$ef
    jsr contacts
calInputKey:
    and #2
    bne checkCal
    jsr waitRelease
    inc inputChoice
    lda inputChoice
    cmp #5
    bcc :+
    LoadB inputChoice, 0
:   jmp redraw
checkCal:
    lda inputChoice
    cmp #3
    bne scanDrives
    lda #$ef
    jsr contacts
calibrateKey:
    and #$20               ; K
    bne scanDrives
    jsr waitRelease
    jmp calibrate
scanDrives:
    ldx #5
:   lda rows,x
    jsr contacts
setupKey:
    and masks,x
    beq pressed
    dex
    bpl :-
    bmi setupWait
pressed:
    cpx #5
    beq startBoot
    cpx #4
    beq toggle
    lda profiles,x
    beq setupWait
    txa
    ora #8
    sta bootUnit+1
    jmp redraw
toggle:
    jsr ramSlot
    cpx #0
    beq setupWait
:   lda rows+4
    jsr contacts
    and masks+4
    beq :-
    lda #0
    ldx RAM_REQUEST
    cpx #'R'
    beq :+
    lda #'R'
:   sta RAM_REQUEST
    jmp redraw
startBoot:
release:
    lda #$ff
contacts:
    sta $fd30
    lda #$ff
    sta $ff08
    lda $ff08
    rts
; Require a sustained release. A transient open contact must not
; turn one key press into a sequence of option changes.
waitRelease:
    ldx #4
    ldy #0
:   lda #0
    jsr contacts
    cmp #$ff
    bne waitRelease
    dey
    bne :-
    dex
    bne :-
    rts
; Count TED raster wraps while polling all keyboard rows.
; Only the initial setup arms this timer. Mount errors wait for Return.
bootSeconds: .byte 0
countdown:
    ldy #0
second:
    ldx #0
poll:
    lda #0
    jsr contacts
timerKey:
    cmp #$ff
    bne cancelTimer
    lda $ff1c
    and #1
    beq lowRaster
    ; Both standards reach line 256. Only PAL reaches line 288.
    ldy #1
    lda $ff1d
    and #$20
    beq poll
    lda #50
    sta framesPerSecond
    bne poll
lowRaster:
    cpy #0
    beq poll
    ldy #0
    inx
    cpx framesPerSecond
    bne poll
    dec bootSeconds
    beq expired
    lda #' '
    sta timerLine+15
    lda bootSeconds
    ora #'0'
    sta timerLine+16
    jmp second
framesPerSecond: .byte 60
expired:
    sec
    rts
cancelTimer:
    LoadB bootSeconds, 0
    ldx #39
    lda #' '
:   sta timerLine,x
    dex
    bpl :-
    clc                     ; scan the same key normally
    rts
rows:  .byte $fd,$f7,$fb,$fb,$fb,$fe
masks: .byte 4,16,16,4,2,2  ; A B C D R RETURN
column:
    .repeat 4,i
        .byte 1+10*i
    .endrepeat
.repeat 26,i
    .charmap $41+i,1+i
.endrepeat
timerText: .byte " AUTO START IN 10 S   ANY KEY TO STOP   "
    .assert *-timerText = 40, error, "timer row width"
title:     .byte "          GEOS PLUS/4  STARTUP          "
choices:   .byte "   A  #8     B  #9     C  #10    D  #11 "
actions:   .byte "   A-D  SELECT BOOT     RETURN  START   "
ramOption: .byte "   R    NEW RAM1541                     "
    .assert *-title = 160, error, "setup row width"
inputOption: .byte "   I    INPUT                           "
inputNames:  .byte "JOYSTICK","1351    ","KOALAPAD","PC JOY  ","LIGHTPEN"
calLabel: .byte "K  CALIBRATE"
models:    .byte "   -    ","  1541  ","  1551  "," TCBM2SD","  1571  ","  1581  "
states:    .byte "N/AOFFON "
.repeat 26,i
    .charmap $41+i,$41+i
.endrepeat
