"""Adapt Area6510 DeskTop 64 v2.2 at source labels before linking."""
import re


def port(i, text):
    def section(start, end, body, after=""):
        nonlocal text
        a = text.index(start, text.index(after))
        b = text.index(end, a + len(start))
        text = text[:a] + body + "\n" + text[b:]

    def replace(old, new):
        nonlocal text
        assert old in text, old
        text = text.replace(old, new)

    replace('COLOR_MATRIX = $8c00', 'COLOR_MATRIX = $9c00')
    if i == 0:
        replace('"deskTopEN   V2.2"', '"DeskTop P/4 V2.2"')
        replace('"C64 Input Driver"', '"P/4 Input Driver"')
        # The C64 workspace overlaps both the Plus/4 kernel and TED attributes.
        replace('PADCOLDATA = $8fe8', 'PADCOLDATA = $0af2')
        replace('DESKPADCOL = $8ff0', 'DESKPADCOL = PADCOLDATA+8')
        section('setNewDevice:', '; src.DTop.DCopy', '''    jmp setNewDevice
.include "../desktop/board.inc"
setNewDevice:
    jmp SetDevice
setDevOpenDisk:
    jsr SetDevice
    cpx #0
    beq :+
    rts
:   jmp OpenDisk''')
        section('    lda #RAM_64K\n    sta CPU_DATA\n    jsr getFreeNextBlock', '    lda countBlocks',
                '    jsr getFreeNextBlock')
        # Native allocation scans upward without wrapping. Start at track 1
        # on all formats, keeping the previous tail for VLIR continuation.
        section('    lda flagTgtDrv1581', 'fcopyJobWrSEQ:', '    rts', 'fcopyJobWrGEOS:')
        section('    lda #$00', '    sta searchTrSe +0', '    lda #1', 'fcopyInitSearch:')
        replace('    ldy #$90\n    ldx #20 -1', '    jsr volumeName\n    tay\n    ldx #16 -1')
        replace('dcopyRdSrcData:\n', 'dcopyRdSrcData:\n    jsr GetDirHead\n    jsr exitOnDiskErr\n')
        # Keep the resident desktop intact during single-drive swaps.
        # The C64 code can reclaim it and reload record 0 from disk.
        section('    sta flagBootDT', '@l1:', '', 'prepFileCopy:')
        section('    bne @lis1581', '@lcont:', '''    bne @lcont
    ldy #0
:   sta dir2Head,y
    iny
    bne :-''', 'initNewBAM:')
        for name, end, first, last in (
                ('copyDirHead2Buf:', 'setSourceDiskDrv:', 'Board::NATIVE_STATE', 'buf_diskSek3'),
                ('copyBuf2DirHead:', 'exit0:', 'buf_diskSek3', 'Board::NATIVE_STATE')):
            section('    ldy a2L', end, f'''    ldy a2L
    lda driveType-8,y
    and #2
    beq :+
    ldx #Board::NATIVE_SIZE-1
@state:
    lda {first},x
    sta {last},x
    dex
    bpl @state
    inx
:''', name)
        # CBM boot protection only touches track 1.
        section('    lda dvTypSource', '@lalloc_1541:', '''    jsr testCurDrv1581
    beq @lalloc_1541
    jsr FindBAMBit
    beq @lerr
    lda r8H
    eor dir2Head,x
    sta dir2Head,x
    ldx r7H
    dec dir2Head,x
    ldx #0
    rts''', 'allocCurBlock:')
        section('testLoadInputDev:', 'copyDevName:', 'testLoadInputDev:\n    rts')
        section('updateRBootData:', 'setVecDrvTitle:', '''updateRBootData:
    lda Board::PRINTER_BANK
    bne :+
    rts
:   jsr Board::cachePrinter
    jmp loadDirectory
.export setNewInputDev
setNewInputDev:
    lda #<inputDevName
    sta r15L
    lda #>inputDevName
    sta r15H
    jmp Board::install''')
        section('    lda ramExpSize', '@lfail:', '''    ldy numDrives
    dey
    bne @lok''', 'checkForOtherDrv:')
        replace('@ltest_ramdisk:\n', '''@ltest_ramdisk:
    lda r7L
    cmp #SYSTEM
    bne :+
    jsr otherPair
    bcc :+
    jmp @lfound
:''')
        section('loadDiskDriver:', '.export vlirModBase', '')
        section('    lda ramExpSize', '@l2:', '', 'initDriveConfig:')
        section('    lda ramExpSize', '    beq @l9', '    lda rotateView', 'initDriveConfig:')
        replace('MainInit:\n', 'MainInit:\n    jsr prepareView\n')
        section('keybSwapDrvAC:', '; src.DTop.LoadMod', '.include "drives.inc"')
        section('    lda keyData', '    ldx diskOpenFlg', '''    lda keyData
    cmp #$c1
    bcc :+
    cmp #$c5
    bcs :+
    jmp driveKey
:''', 'u_keyVector:')
        section('    and #%00000011', 'saveVecIconNm_r0:', '''    jsr iconIndex
    clc
    adc #ICON_DRVA
    rts
convIconNumDrv:
    eor curDrive
    and #1
    eor curDrive
    rts''', 'getIconNumDrive:')
        section('    cmp #8', '@ldrive_c:', '''    jsr iconIndex
    beq @ldrive_a
    cmp #1
    beq @ldrive_b''', 'setVecDkNmBuf_A:')
        section('    cmp #ICON_DRVA', '@l4:', '''    sec
    sbc #ICON_DRVA
    tay
    lda p4LetterY,y
    sta r1H
    lda #1
    sta r11H
    lda #$19
    sta r11L
    tya
    clc
    adc #'A'
    jsr PutChar''', 'updDriveIcons:')
        replace('    .byte "DRIVE C",NULL', '    .byte "DRIVE C",NULL\ntextDriveD: .byte "DRIVE D",NULL')
        for op in (">", "<"):
            item = f"    .byte {op}( textDriveC)"
            replace(item, item + f"\n    .byte {op}( textDriveD)")
        replace('tabIconDriveA:', 'p4LetterY: .byte $28,$4c,$78\ntabIconDriveA:')
        replace('    ldx #>( curDirHead +$90)\n    lda #<( curDirHead +$90)', '    jsr volumeName')
        for reg in ('r0', 'r2'):
            section('    lda #>( curDirHead +$90)', f'    sta {reg}L',
                    f'    jsr volumeName\n    stx {reg}H')
        replace('@lfindDTop:\n', '''    bit p4Embedded
    bpl @lfindDTop
    lda a9L
    ora #$50
    php
    sei
    jsr Board::CALL_SERVICE
    plp
    jmp @lok
@lfindDTop:
''')
        # The ROM has no VIC or CIA mapped under RAM.
        section('    lda diskBlkBuf +5', '    ldy #63 -1', '', 'applyPrefData:')
        section('    lda #IO_IN', '    lda #$01', '', 'enableDnDSpr:')
        section('chkMseCBMkey:', '.export chkErrRestartDT', '''chkMseCBMkey:
    lda #$7f
    jsr $f8ad
    and #$20
    rts
.export chkStopKey
chkStopKey:
    lda #$7f
    jsr $f8ad
    and #$80
    rts''')
        section('cardUsrColRec:', 'div_zpageX_8:', '.include "color.inc"')
        replace('    lda COLOR_MATRIX +39', '    lda #$01')
        replace('    jsr prepareView', '''    jsr prepareView
    jsr $c3b6
    ldx #8
    lda #1
:   sta PADCOLDATA,x
    dex
    bpl :-''')
        section('    lda screencolors', '    pla\n    beq @ldone', '    jsr $c3b6', '    jsr LdDeskAcc')
        section('    sta r0L', 'exit2:', '''    pha
    tya
    and #3
    tax
    lda padX,x
    sta r3L
    clc
    adc #2
    sta r4L
    lda #6
    cpy #4
    bcc :+
    lda #11
:   sta r2L
    clc
    adc #2
    sta r2H
    pla
    sta r6L
    jmp cardUsrColRec
padX: .byte 5,12,19,26''', 'setIconColor:')
        # Use the software clock in the English AM/PM view.
        section('procRoutClock:', 'updDateTime:', '.include "clock.inc"', '; src.DTop.Clock12')
        section('    php', '    lda year', '''    lda #77
    sta stringCurTime+7
    lda #58
    sta stringCurTime+2
    lda minutes
    jsr convDez2ASCII
    sta stringCurTime+4
    stx stringCurTime+3
    jsr readHour
    stx stringCurTime+6
    jsr convDez2ASCII
    sta stringCurTime+1
    stx stringCurTime''', '.include "clock.inc"')
    elif i == 1:
        section('    ldy curDrive', 'dbox_EnterDkNm:', '''    jmp p4Format
@lexit:
    ldx #CANCEL_ERR
    rts''', '@lexec:\n    ldy curDrive')
        section('com_FrmtDisk:', '.if LANG = LANG_DE', '.include "volume.inc"')
        section('    lda dvTypSource', '@ltest_err:', '    jsr ReadBlock', 'vjobFileSEQ:')
        replace('    jsr allocCurBlock', '    jsr markCurrent')
        replace('    jsr GetDirHead', '    jsr p4Head')
        replace('    jsr PutDirHead', '    jsr p4Commit')
        replace('    jsr clearCurBAM', '    jsr emptyMap')
        section("    jsr jobValidateFile", "    lda r10L", """    jsr p4Head
    jsr chkErrRestartDT
    jsr jobValidateFile
    jsr chkErrRestartDT
    jsr p4Commit
    jsr chkErrRestartDT""", "    jsr doCopyDirEntry")
    elif i == 3:
        # The Plus/4 dialog origin puts the original labels behind the list.
        replace("STR ,$84,", "STR ,$98,")
    elif i == 4:
        section('doExitBASIC:', 'doDiskRename:', """doRunBASIC:
    jmp doErrNotAllowed
doExitBASIC:
    jmp ToBasic""")
        section('    lda #>( curDirHead +$90)', '    sta r7L', '''    jsr volumeName
    stx r7H
    stx r9H''')
    elif i == 5:
        section("doInfoGEOS:", "dbtx_Kernal:", '.include "credits.inc"')
        section("dbtx_MP3:", "dbtx_Author1:", "")
        replace("Gia Ferry und", "Gia Ferry and")
        section('exitSetClock:', '    ldy #$00', '''exitSetClock:
    php
    sei
    jsr convertTimeBCD
    lda r1L
    jsr convBCD2Dez
    cmp #12
    bne :+
    lda #0
:   ldx stringCurTime+6
    cpx #'P'
    bne :+
    clc
    adc #12
:   sta hour
    lda r1H
    jsr convBCD2Dez
    sta minutes
    lda #0
    sta seconds''')
    if i in (0, 5):
        text = re.sub(r"    lda CPU_DATA\n    pha\n    lda #RAM_64K\n    sta CPU_DATA\n", "", text)
        text = text.replace("    pla\n    sta CPU_DATA\n    plp", "    plp")
    return text
