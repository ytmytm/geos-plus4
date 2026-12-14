; Optional keyboard setup. The normal TED screen contains the live probe.
; Use an alternate text screen above the two staged drive programs.
.export setup, setupWait, setupKey, calInputKey
screen = $6400
colors = $6000
setup:
    lda #$7f
    jsr contacts
    and #$10                ; SPACE
    beq show
    lda RAM_REQUEST
    cmp #'S'
    beq show
    jmp release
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
    lda #$ef
    jsr contacts
calInputKey:
    and #2
    bne scanDrives
:   lda #$ef
    jsr contacts
    and #2
    beq :-
    inc inputChoice
    lda inputChoice
    cmp #5
    bcc :+
    LoadB inputChoice, 0
:   jmp redraw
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
    lda inputChoice
    cmp #4
    bne release
    jmp calibrate
release:
    lda #$ff
contacts:
    sta $fd30
    lda #$ff
    sta $ff08
    lda $ff08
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
title:     .byte "          GEOS PLUS/4  STARTUP          "
choices:   .byte "   A  #8     B  #9     C  #10    D  #11 "
actions:   .byte "   A-D  SELECT BOOT     RETURN  START   "
ramOption: .byte "   R    NEW RAM1541                     "
    .assert *-title = 160, error, "setup row width"
inputOption: .byte "   I    INPUT                           "
inputNames:  .byte "JOYSTICK","1351    ","KOALAPAD","PC JOY  ","PC CAL  "
models:    .byte "   -    ","  1541  ","  1551  "," TCBM2SD","  1571  ","  1581  "
states:    .byte "N/AOFFON "
.repeat 26,i
    .charmap $41+i,$41+i
.endrepeat
