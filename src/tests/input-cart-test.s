; Wait for SID sampling, mouse interpolation and the joystick alarm.
.setcpu "6502"
.export done
.code
    sei
    ldy #32
repeat:
    ldx #0
:   lda $fd59
    sta $5000
    lda $fd5a
    sta $5001
    lda $fd80
    sta $5002
    dex
    bne :-
    dey
    bne repeat
done:
    jmp done
