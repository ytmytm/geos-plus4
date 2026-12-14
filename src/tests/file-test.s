; Invoke the GEOS file API on a disposable disk selected at $4FFF.
.setcpu "6502"
.include "../include/geos.inc"
.export done
.code
.macro snapshot page
    ldy #0
:   lda curDirHead,y
    sta page,y
    iny
    bne :-
.endmacro
    sei
    lda $4fff
    jsr SetDevice
    stx $5800
    beqx :+
    jmp done
:   jsr OpenDisk
    stx $5801
    beqx :+
    jmp done
:   snapshot $5300
    LoadW $5900, name
    LoadB $5900+O_GHCMDR_TYPE, $80 | USR
    LoadB $5900+O_GHGEOS_TYPE, APPL_DATA
    LoadW $5900+O_GHST_ADDR, $5000
    LoadW $5900+O_GHEND_ADDR, $5000+509
    LoadW r9, $5900
    LoadB r10L, 0
    jsr SaveFile
    stx $5802
    bnex done
    jsr OpenDisk
    stx $5803
    snapshot $5400
    LoadW r6, name
    jsr FindFile
    stx $5804
    bnex done
    MoveW dirEntryBuf+OFF_DE_TR_SC, r1
    LoadW r2, 509
    LoadW r7, $5600
    jsr ReadFile
    stx $5805
    LoadW r0, name
    jsr DeleteFile
    stx $5806
    jsr OpenDisk
    stx $5807
    snapshot $5500
    LoadW r6, name
    jsr FindFile
    stx $5808
done:
    jmp done
name: .byte "P4 FILE TEST",0
