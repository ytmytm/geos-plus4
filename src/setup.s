; Keyboard setup. The normal TED screen contains the live probe.
; Use an alternate text screen above the two staged drive programs.
.export setup, setupWait, setupKey, calInputKey, timerKey, calibrateKey
screen = $6400
colors = $6000
timerLine = screen+40*20
setup:
    lda bootUnit+1
    and #3
    sta focus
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
    sta screen+40*12,x
    lda ramOption,x
    sta screen+40*18,x
    dex
    bpl :-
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
    jsr cachePlan
    ldx #3
slot:
    txa
    pha
    ora #8
    cmp ramUnit
    bne showPhysical
    lda ramChoice
    clc
    adc #5
    bne model
showPhysical:
    lda disabled,x
    beq :+
    lda #9
    bne model
:   lda profiles,x
    cmp #PROFILE_1571
    bcc model
    sbc #PROFILE_1571-4
model:
    asl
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
    ldy column,x
    lda #' '
    cpx focus
    bne :+
    lda #$3e
:   sta screen+40*7,y
    lda #$71
    sta colors+40*7+2,y
    txa
    ora #8
    cmp bootUnit+1
    bne :+
    lda #$75
    sta colors+40*7+2,y
:   lda cacheBanks,x
    bne enabled
    jsr eligible
    ldy #0
    bcc drawCache
    ldy #8
    bne drawCache
enabled:
    ldy #16
    lda cacheMode
    cmp #15
    bne drawCache
    ldy #24
drawCache:
    txa
    pha
    lda column,x
    tax
:   lda cacheNames,y
    sta screen+40*10,x
    inx
    iny
    tya
    and #7
    bne :-
    pla
    tax
    dex
    bmi :+
    jmp slot
:   lda bootUnit+1
    sec
    sbc #7
    sta screen+40*13+34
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
    ldx focus
    jsr eligible
    bcc unchanged
    lda cacheBanks,x
    beq :+
    lda #0
    beq :++
:   lda #1
:   sta cacheBanks,x
unchanged:
    jmp redraw
checkType:
    jsr waitRelease
    ldx focus
    txa
    ora #8
    cmp bootUnit+1
    beq unchanged
    lda profiles,x
    ora disabled,x
    beq unchanged
    lda profiles,x
    ldy disabled,x
    sta disabled,x
    tya
    sta profiles,x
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
    lda #$fb
    jsr contacts
.export typeKey
typeKey:
    and #$40               ; T
    beq checkType
    lda #$fb
    jsr contacts
.export bootKey
bootKey:
    and #$20               ; F
    bne scanSlots
    jsr waitRelease
    ldx focus
    lda profiles,x
    beq unchanged
    txa
    ora #8
    sta bootUnit+1
    jmp redraw
scanSlots:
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
    stx focus
    jsr waitRelease
    jmp redraw
toggle:
    jsr waitRelease
    ldx focus
    lda profiles,x
    ora disabled,x
    bne noAction
    lda hannesBanks
    beq noAction
    txa
    ora #8
    ldy ramUnit
    beq assign
    cmp ramUnit
    bne noAction
assign:
    sta ramUnit
    inc ramChoice
    lda hannesBanks
    cmp #15
    ldx ramChoice
    bcc small
    cpx #4
    bcc updated
small:
    cpx #2
    bcc updated
    LoadB ramChoice, 0
    sta ramUnit
updated:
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
focus: .byte 0
disabled: .res 4,0
; Return carry set for a physical server with a sensor and available RAM.
eligible:
    lda profiles,x
    beq unavailableSlot
    cmp #PROFILE_SD
    beq unavailableSlot
    lda cacheBanks,x
    bne available
    lda remaining
    beq unavailableSlot
available:
    sec
    rts
unavailableSlot:
    clc
    rts

; One 224-sector LRU per physical drive. A lone 1581 can use the full
; 1 MiB layout. RAM1541 reserves the top three banks, RAM1571 the low six.
remaining: .byte 0
freeBanks: .byte 15,12,9,0
firstBank: .byte $80,$80,$86,$80
cachePlan:
    ldx ramChoice
    lda freeBanks,x
    ldy firstBank,x
    ldx hannesBanks
    cpx #15
    beq :+
    ldy #$8c
    txa
    ldx ramChoice
    beq :+
    lda #0
:   sta remaining
    sty nextBank
    LoadB cacheMode, 0
    ldx #0
plan:
    lda cacheBanks,x
    beq advanceSlot
    lda remaining
    beq clear
    lda profiles,x
    beq clear
    cmp #PROFILE_1581
    bne lru
    lda remaining
    cmp #15
    bne lru
    ; Never drop an already selected LRU to expand a 1581.
    txa
    tay
:   iny
    cpy #4
    beq :+
    lda cacheBanks,y
    bne lru
    beq :-
:   LoadB cacheMode, 15
    LoadB remaining, 0
    lda #$8e
    bne clear
lru:
    LoadB cacheMode, 3
    dec remaining
    lda nextBank
    inc nextBank
clear:
    sta cacheBanks,x
advanceSlot:
    inx
    cpx #4
    bne plan
    rts
nextBank: .byte 0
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
actions: .byte "   A-D  SELECT     F  BOOT DRIVE  A     "
ramOption: .byte "   R    RAM TYPE       RETURN  START    "
    .assert *-title = 160, error, "setup row width"
memoryOption: .byte "            HANNES                      "
cacheOption: .byte "   T    ON/OFF     S  SHADOW (SECTORS)  "
memoryNames: .byte "NONE    ","256 KB  ","1024 KB "
cacheNames: .byte "   -    ","   OFF  ","   224  ","  3200  "
inputOption: .byte "   I    INPUT                           "
inputNames:  .byte "JOYSTICK","1351    ","KOALAPAD","PC JOY  ","LIGHTPEN"
calLabel: .byte "K  CALIBRATE"
models:    .byte "   -    ","  1541  ","  1551  "," TCBM2SD","  1571  ","  1581  "
    .byte " RAM1541"," RAM1571"," RAM1581","   OFF  "
.repeat 26,i
    .charmap $41+i,$41+i
.endrepeat
