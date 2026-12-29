; Keyboard setup. The normal TED screen contains the live probe.
; Use an alternate text screen above the two staged drive programs.
.export setup, setupWait, setupKey, calInputKey, timerKey, calibrateKey
screen = $6400
colors = $6000
timerLine = screen+40*21
keyColor = $77              ; yellow
valueColor = $75            ; green
titleColor = $63            ; cyan

.repeat 26,i
    .charmap $41+i,1+i
.endrepeat
timerText:    .byte "AUTO START IN 10 S   ANY KEY TO STOP"
.ifdef HANNES_70
title:        .byte "GEOS 6502PLUS4 512K "
.elseif .defined(HANNES_P6)
title:        .byte "GEOS 6502PLUS4 SETUP"
.else
title:        .byte "GEOS PLUS/4  STARTUP"
.endif
credit:       .byte "ENHANCED BY YTM/ELYSIUM IN 2026!"
creditCol = (40-.sizeof(credit))/2
choices:      .byte "A  #8     B  #9     C  #10    D  #11"
actions:      .byte "A-D  SELECT BOOT DRIVE"
ramOption:    .byte "R    RAM DRIVE"
returnText:   .byte "RETURN  START"
memoryOption: .byte "HANNES"
cacheOption:  .byte "S    CACHE"
sectorsText:  .byte " SECTORS "
inputOption:  .byte "I    INPUT"
calLabel:     .byte "K    CALIBRATE"
ramOff: .byte "OFF       "
memoryNames: .byte "NONE    ","256 KB  ","1024 KB ","512 KB  "
capacities: .byte "3412","2729","2054","220 ","676 ","1588","905 ","230 ","OFF ","N/A "
models:    .byte "   -    ","  1541  ","  1551  "," TCBM2SD","  1571  ","  1581  "
    .byte " RAM1541"," RAM1571"," RAM1581"," SD2/D64"," SD2/D71"," SD2/D81"
    .byte "TCBM D71","TCBM D81"," PI1551 "," PI/D71 "," PI/D81 "
.repeat 26,i
    .charmap $41+i,$41+i
.endrepeat

; ASCII for the graphical summary. The closing parenthesis ends each label.
inputNames:
joystickText: .byte "Joystick 1+2 (ROM)"
mouseText:    .byte "1351 Mouse (SID)"
koalaText:    .byte "KoalaPad (SID)"
pcText:       .byte "PC Joy (SID)"
amigaText:    .byte "Amiga Mouse (NST)"
serialText:   .byte "Serial Mouse (ACIA)"
keyboardText: .byte "Keyboard (ROM)"
inputOffsets:
    .byte joystickText-inputNames, mouseText-inputNames, koalaText-inputNames
    .byte pcText-inputNames, amigaText-inputNames, serialText-inputNames, keyboardText-inputNames
.assert .sizeof(serialText) = inputWidth, error, "input label width"

; clearSetup already blanked every cell. Only dynamic fields need padding.
.macro setupText dest, source
    ldx #.sizeof(source)-1
:   lda source,x
    sta dest,x
    dex
    bpl :-
.endmacro

; Check for changing OSC3 samples with a silent sawtooth. A fixed
; POT reading cannot establish the presence of a SID at $FD40.
.export detectSID, sidPresent
sidPresent: .byte 0
detectSID:
    LoadB $fd52, $28        ; sawtooth, TEST, gate off
    lda #$ff
    sta $fd4e
    sta $fd4f
    LoadB $fd52, $20
    ; Unmapped Plus/4 reads can alternate between $00 and $FF.
    ldy #12
sampleSID:
    ldx #97
:   dex
    bne :-
    lda $fd5b
    beq :+
    cmp #$ff
    beq :+
    cmp sidPresent
    beq :+
    ldx sidPresent
    sta sidPresent
    cpx #0
    bne changedSID
:   dey
    bne sampleSID
    sty sidPresent
changedSID:
    LoadB $fd52, 0
    sta $fd4e
    sta $fd4f
    lda sidPresent
    bne sidReady
    lda inputChoice
    cmp #4
    bcs sidReady
    LoadB inputChoice, 0
sidReady:
    rts
; Only the Microsoft serial mouse uses the 6551. Check two control
; settings at $FD03, then restore the original without touching RX data.
.export aciaPresent
aciaPresent: .byte 0
setup:
    jsr detectSID
    ldx $fd03
    ldy #0
    lda #$38
:   sta $fd03
    bit $ff06               ; break stale bus echo on a C16
    cmp $fd03
    bne noACIA
    sec
    sbc #1
    cmp #$36
    bne :-
    iny
noACIA:
    stx $fd03
    sty aciaPresent
    tya
    bne :+
    lda inputChoice
    cmp #serialMode
    bne :+
    sty inputChoice
:
    setupText timerLine+1, timerText
    setupText screen+40*23+creditCol, credit
    lda #titleColor
    ldx #.sizeof(credit)-1
:   sta colors+40*23+creditCol,x
    dex
    bpl :-
    LoadB bootSeconds, 10
show:
    setupText screen+40*1+10, title
    setupText screen+40*3+12, memoryOption
    setupText screen+40*5+3, choices
    setupText screen+40*9+3, actions
    setupText screen+40*15+3, inputOption
    setupText screen+40*19+13, returnText
    lda hannesBanks
    beq noMemoryOptions
    setupText screen+40*11+3, cacheOption
    setupText screen+40*13+3, ramOption
noMemoryOptions:
    ldx #.sizeof(title)-1
    lda #titleColor
:   sta colors+40*1+10,x
    dex
    bpl :-
    lda #keyColor
    sta colors+40*11+3
    sta colors+40*13+3
    sta colors+40*15+3
    sta colors+40*17+3
    ldx #2
:   sta colors+40*9+3,x
    sta colors+40*19+13,x
    sta colors+40*19+16,x
    dex
    bpl :-
    lda #valueColor
    sta colors+40*21+15
    sta colors+40*21+16
    ldx #9
:   sta colors+40*3+21,x
    sta colors+40*13+20,x
    dex
    bpl :-
    ldx #3
:   sta colors+40*11+20,x
    dex
    bpl :-
    ldy #0
    lda hannesBanks
    beq :+
    ldy #24
    cmp #7
    beq :+
    ldy #8
    cmp #15
    bne :+
    ldy #16
:   sty summaryMemory
    ldx #0
:   lda memoryNames,y
    sta screen+40*3+21,x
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
    lda profiles,x
    cmp #PROFILE_SD
    bne :+
    ldy piName,x
    beq model
    lda #14
    bne model
:   cmp #PROFILE_T71A
    bcc :+
    lsr
    and #1
    ora #12
    ldy piName,x
    beq model
    clc
    adc #3
    bne model
:   cmp #PROFILE_SD2IEC
    bcc :+
    sbc #PROFILE_SD2IEC-9
    bne model
:   cmp #PROFILE_1571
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
    sta screen+40*7,x
    lda #valueColor
    sta colors+40*7,x
    inx
    iny
    tya
    and #7
    bne :-
    pla
    tax
    ldy column,x
    lda #' '
    sta screen+40*5,y
    lda #keyColor
    sta colors+40*5+2,y
    txa
    ora #8
    cmp bootUnit+1
    bne :+
    lda #$3e
    sta screen+40*5,y
    lda #valueColor
    sta colors+40*5,y
:   dex
    bpl slot
    lda hannesBanks
    beq commonOptions
    ; OFF occupies the full field. Active drives start with the slot letter.
    ldx #0
    lda ramUnit
    bne activeRam
:   lda ramOff,x
    sta screen+40*13+20,x
    inx
    cpx #10
    bne :-
    beq showCache
activeRam:
    sec
    sbc #7
    sta screen+40*13+20
    ldx #1
    lda ramChoice
    asl
    asl
    asl
    tay
copyRamName:
    lda models+5*8,y
    sta screen+40*13+20,x
    iny
    inx
    cpx #9
    bne copyRamName
    lda #32
    sta screen+40*13+29
showCache:
    ldx #3
:   lda cacheSize,x
    sta screen+40*11+20,x
    dex
    bpl :-
    ; The fourth cell already separates a three-digit count from SECTORS.
    ldy #7
    lda cacheSize+3
    cmp #' '
    bne :+
    iny
:   ldx #7
copySuffix:
    lda cacheMode
    beq :+
    lda sectorsText,y
    bne :++
:   lda #' '
:   sta screen+40*11+24,x
    dey
    dex
    bpl copySuffix
commonOptions:
    ldx #.sizeof(calLabel)-1
:   lda #' '
    ldy inputChoice
    cpy #3
    bne :+
    lda calLabel,x
:   sta screen+40*17+3,x
    dex
    bpl :--
    ldx inputOffsets,y
    ldy #0
copyInput:
    lda inputNames,x
    sta summaryInput,y
    cmp #$40
    bcc :+
    and #$1f                ; upper and lower case use the same TED screen codes
:   sta screen+40*15+20,y
    inx
    iny
    cmp #')'
    bne copyInput
    lda #' '
:   cpy #inputWidth
    beq inputColor
    sta screen+40*15+20,y
    sta summaryInput,y
    iny
    bne :-
inputColor:
    lda #titleColor         ; built-in joystick
.ifndef MAGIC
    ldx inputChoice
    cpx #keyboardMode
    beq :+
    cpx #0
    beq :+
    lda #valueColor         ; disk drivers
.endif
:   dey
    sta colors+40*15+20,y
    bne :-
    lda $ff06
    ora #$10
    sta $ff06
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
    lda cacheLayout
    cmp #9
    beq :+
    lda cacheRequest
    eor #1
    sta cacheRequest
:   jmp redraw
checkInput:
    lda #$ef
    jsr contacts
calInputKey:
    and #2
    bne checkCal
    jsr waitRelease
    ldx inputChoice
cycleInput:
    lda nextInput,x
    tax
    cmp #serialMode
    bne :+
    ldy aciaPresent
    beq cycleInput
:   cmp #1
    bne :+
    ldy sidPresent
    bne :+
    ldx #4                  ; skip all three SID devices
:   stx inputChoice
    jmp redraw

; Index by persistent driver ID. Offer both built-in drivers first.
nextInput:
    .byte keyboardMode, 2, 3, 4, serialMode, 0, 1
.assert *-nextInput = inputCount, error, "input cycle size"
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
    beq released
    txa
    ora #8
    sta bootUnit+1
released:
    jsr waitRelease
    jmp redraw
toggle:
    jsr waitRelease
    lda hannesBanks
    beq noAction
    jsr freeSlot
    bcs noAction
    stx ramUnit
    inc ramChoice
    ldy ramChoice
    cpy #4
    beq wrap
    lda hannesBanks
    cmp requiredBanks-1,y
    bcs updated
wrap:
    LoadB ramChoice, 0
    sta ramUnit
updated:
    jmp redraw
startBoot:
    lda $ff06
    and #$ef
    sta $ff06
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
freeSlot:
    ldx #9
:   lda profiles-8,x
    beq foundSlot
    inx
    cpx #12
    bne :-
    rts                     ; carry set
foundSlot:
    clc
    rts
cacheRequest: .byte 0
; Layout 0..3 follows the RAM disk selection on 1 MiB. Layout 4
; covers 256 KiB. Layouts 5..7 cover 512 KiB with no disk, D64 or D71.
cachePlan:
    ldx ramChoice
    lda hannesBanks
    beq unavailableSlot
    cmp #15
    beq checkServers
    cmp #7
    bne :+
    txa
    adc #4                  ; carry set
    tax
    bne checkServers
:   cpx #0
    beq :+
    LoadB cacheLayout, 8
    bne noShadow
:   ldx #4
checkServers:
    stx cacheLayout          ; SWAP FILE also needs the pool with shadow off
    ldy #3
:   lda profiles,y
    beq nextServer
    cmp #PROFILE_T71A
    bcs nextServer
    cmp #PROFILE_SD
    bne supportedCache
nextServer:
    dey
    bpl :-
    bmi noShadow
unavailableSlot:
    LoadB cacheLayout, 9
noShadow:
    ldx #9
    bne plan
supportedCache:
    ldy cacheRequest
    bne plan
    ldx #8
plan:
    lda #0
    cpx #8
    bcs :+
    lda #1
:   sta cacheMode
    txa
    asl
    asl
    tay
    ldx #0
:   lda capacities,y
    sta cacheSize,x
    iny
    inx
    cpx #4
    bne :-
    rts
rows:  .byte $fd,$f7,$fb,$fb,$fb,$fe
masks: .byte 4,16,16,4,2,2  ; A B C D R RETURN
column:
    .repeat 4,i
        .byte 1+10*i
    .endrepeat
