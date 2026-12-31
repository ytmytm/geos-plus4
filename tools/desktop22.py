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
        # Keep BASIC but omit the redundant desktop reload action.
        replace('dm_options:\n    .byte $0c\n    .byte $57',
                'dm_options:\n    .byte $0c\n    .byte $48')
        replace('    .byte 5  |  VERTICAL\n    .word dmtx_optclock',
                '    .byte 4  |  VERTICAL\n    .word dmtx_optclock')
        section('    .word dmtx_ExitDT', 'nameGEOSBOOT:', '')
        replace('dmtx_ExitDT:\n    .byte "=> Exit",NULL\n', '')
        replace('    .byte 20,$0c, 9 +1,$4c', '    .byte 20,$0c, 9 +1,$3d')
        # Pad Color Manager shares the kernel's 18-byte Plus/4 table.
        replace('PADCOLDATA = $8fe8', 'PADCOLDATA = $fb6e')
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
        section('    lda diskBlkBuf +5', '    ldy #63 -1', '''    lda diskBlkBuf+5
    sta screencolors
    lda diskBlkBuf+6
    sta $ff15
    lda diskBlkBuf+7
    sta $ff19''', 'applyPrefData:')
        replace('@lpadcol:', '    jsr $c3b6\n@lpadcol:')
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
        # The German desktop saves a 27-card wide rectangle at $4ED1.
        replace('    .byte $08,$20,$19,$68', '    .byte $06,$20,$1b,$68')
        section('    lda $8e88', '    pla\n    sta r7L', '    jsr dialogColors')
        section('cardUsrColRec:', 'div_zpageX_8:', '.include "color.inc"')
        replace('    lda COLOR_MATRIX +39', '    lda screencolors')
        replace('    jsr prepareView', '    jsr prepareView\n    jsr $c3b6')
        section('    lda screencolors', '    pla\n    beq @ldone', '    jsr $c3b6', '    jsr LdDeskAcc')
        section('    ldx #$08', '@l4:', '    ldx #17', '@lpadcol:')
        section('drawDeskPadCol:', '    lda #AREA_FULLPAD_Y0', '''drawDeskPadCol:
    lda PADCOLDATA
    ldy PADCOLDATA+1
    jmp drawUserPadCol
.export drawScrnPadCol
drawScrnPadCol:
    lda screencolors
    ldy $ff15
drawUserPadCol:
    sta r6L
    sty r6H''')
        section('    sty r6L', ';*** GEOS-Klasse DeskTop-Systemdatei', '    jmp paintCards', 'drawUserPadCol:')
        section('    jsr getFIconColor', '    lda tabIconPosXH,y', '''    tay
    cpy #16
    bcc :+
    ldy #0
:   lda PADCOLDATA+2,y
    pha
    and #$0f
    sta r6L
    lda PADCOLDATA
    and #$f0
    ora r6L
    sta r6L
    pla
    and #$f0
    sta r6H
    lda PADCOLDATA+1
    and #$0f
    ora r6H
    sta r6H
    ldy r0L
    jmp setIconColor
drawIconNoColor:
    tay
    lda PADCOLDATA
    sta r6L
    lda PADCOLDATA+1
    sta r6H
setIconColor:
    jsr testCurViewMode
    bcc exit2''')
        section('    lda r0L', '    iny', '@l2:\n    jsr paintCell', 'setIconColor:')
        section('getFIconColor:', 'keybPageDown:', '')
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
