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
    lda memoryOption,x
    sta screen+40*5,x
    lda cacheOption,x
    sta screen+40*18,x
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
    ldy #0
    lda hannesBanks
    beq :+
    ldy #8
    cmp #15
    bne :+
    ldy #16
:   sty summaryMemory
    ldx #0
:   lda memoryNames,y
    sta screen+40*5+21,x
    iny
    inx
    cpx #8
    bne :-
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
    sta screen+40*17+30
    cpx #0
    beq drawState
    lda ramChoice
    asl
    asl
    asl
    adc #8
    tay
drawState:
    ldx #0
:   lda ramNames,y
    sta screen+40*17+20,x
    iny
    inx
    cpx #8
    bne :-
    jsr cachePlan
    ldx #0
:   lda cacheNames,y
    sta screen+40*18+20,x
    iny
    inx
    cpx #8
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
    bcc manual
    jmp startBoot
manual:
    lda #$fd
    jsr contacts
.export shadowKey
shadowKey:
    and #$20               ; S
    bne checkInput
    jsr waitRelease
    lda cacheMode
    beq :+
    lda #0
    beq :++
:   lda hannesBanks
:   sta cacheMode
    jmp redraw
checkInput:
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
noAction:
    jmp setupWait
pressed:
    cpx #5
    beq startBoot
    cpx #4
    beq toggle
    lda profiles,x
    beq noAction
    txa
    ora #8
    sta bootUnit+1
    jmp redraw
toggle:
    jsr ramSlot
    cpx #0
    beq noAction
    jsr waitRelease
    ldx ramChoice
    inx
    lda hannesBanks
    cmp #15
    beq :+
    cpx #2
    bcs off
:   cpx #4
    bcc :+
off:
    ldx #0
:   stx ramChoice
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
; Select the native cache layout on each redraw. D64 uses banks
; $7C..$7E. Larger RAM drives grow from $70. Only the small cache
; can share $7D with RAM1581. The 1541 has its own eight fixed slots.
cachePlan:
    ldy #0
    lda hannesBanks
    beq disable
    ldx #3
:   lda profiles,x
    cmp #PROFILE_1551
    beq nativeCache
    cmp #PROFILE_1571
    bcs nativeCache
    dex
    bpl :-
    ldx #3
:   lda profiles,x
    cmp #PROFILE_1541
    beq smallCache
    dex
    bpl :-
disable:
    lda #0
    beq planned
nativeCache:
    lda hannesBanks
    cmp #15
    bne partial
    ldx ramChoice
    beq fullCache
    cpx #3
    beq smallCache
    lda #7                 ; 224 slots in bank $78
    bne mediumCache
partial:
    ldx ramChoice
    bne smallCache
mediumCache:
    ldy #24
    bne planned
fullCache:
    ldy #32
    bne planned
smallCache:
    lda #1
    ldy #16
planned:
    ldx cacheMode
    bne apply
    cpy #0
    beq :+
    ldy #8
:   rts
apply:
    sta cacheMode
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
ramOption: .byte "   R    NEW RAMDISK          >          "
    .assert *-title = 160, error, "setup row width"
memoryOption: .byte "            HANNES                      "
cacheOption:  .byte "   S    SHADOW                SECTORS   "
memoryNames: .byte "NONE    ","256 KB  ","1024 KB "
cacheNames: .byte "N/A     ","OFF     ","ON     8","ON   224","ON  3200"
inputOption: .byte "   I    INPUT                           "
inputNames:  .byte "JOYSTICK","1351    ","KOALAPAD","PC JOY  ","LIGHTPEN"
calLabel: .byte "K  CALIBRATE"
models:    .byte "   -    ","  1541  ","  1551  "," TCBM2SD","  1571  ","  1581  "
ramNames: .byte "N/A     ","OFF     ","RAM1541 ","RAM1571 ","RAM1581 "
.repeat 26,i
    .charmap $41+i,$41+i
.endrepeat
