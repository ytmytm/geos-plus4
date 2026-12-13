; ACME fixture entered after DeskTop reaches MainLoop.
* = $2000
    sei
    jmp start
nameA: !text "CD:A.D64"
nameB: !text "CD:B.D64"
start:

!macro readfile .unit, .page, .name {
    lda #.unit
    jsr $c2b0
    stx .page+$fe
    cpx #0
    beq +
    jmp done
+
    !if .name <> 0 {
        lda #<.name
        sta $8b
        lda #>.name
        sta $8c
        ldy #8
        jsr $904d           ; TCBM_SendDOSCommand
    }
    lda #1
    sta $04
    lda #0
    sta $05
    sta $07
    sta $10
    lda #254
    sta $06
    lda #>.page
    sta $11
    jsr $c1ff
    stx .page+$ff
}
!ifdef REVERSE {
    +readfile 8, $5000, 0
} else {
    +readfile 8, $5000, nameA
}
!ifdef MIXED {
    +readfile 9, $5100, 0
} else {
    +readfile 9, $5100, nameB
}
    +readfile 8, $5200, 0
done:
    jmp done
