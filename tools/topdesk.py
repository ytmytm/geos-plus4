"""Reassemble the complete English DTopDesk VLIR file against GEOS Plus/4."""
from pathlib import Path
import re
import sys
from struct import pack
from subprocess import run

classic = "--desktop22" in sys.argv
root = Path("../desktop22-ref" if classic else "../dtopdesk")
ref = root / "ca65"
out = Path("build/vlir")
out.mkdir(exist_ok=True)
includes = Path("src/topdesk").resolve()


def replace_section(text, first, after, replacement):
    start = text.index(first)
    end = text.index(after, start)
    return text[:start] + replacement + "\n" + text[end:]


def port(i, text):
    # Apply changes at source labels before assembly. Every overlay imports
    # the relocated core symbols, just like the original MegaAssembler build.
    text = re.sub(r'^(\w+) = \$(9f[0-9a-f]{2})$', lambda m:
                  f"{m[1]} = p4State + ${m[2]} - $9f7e", text, flags=re.M)
    for name, value in {
        "DirectColor": "p4Color", "ResetScreen": "p4Screen",
        "GetBackScreen": "p4Screen", "SCPU_Pause": "p4Pause",
        "COLOR_MATRIX": "$9c00", "UpdateMouse": "$fb86",
        "SlowMouse": "$fb83", "InitMouse": "$fb80", "SetMouse": "$fb89",
    }.items():
        text = re.sub(f"^{name} = .+$", f"{name} = {value}", text, flags=re.M)
    if i == 0:
        # Omit MP3 partition/image management and native subdirectories.
        text = text.replace("mnu4_y1 = $77", "mnu4_y1 = $57")
        text = text.replace("mnu4_xw = $0078", "mnu4_xw = $0060")
        text = text.replace("@l_x3c51:\n    .byte 7", "@l_x3c51:\n    .byte 5")
        text = replace_section(text, "    .word MT3CCA\n", ".if LANG = LANG_DE", "")
        text = replace_section(text, 'MT3CCA:\n    .byte "Swap partition/image"', ".endif", "")
        text = text.replace("mnu6_nr = 8\nmnu6_yh = $77", "mnu6_nr = 7\nmnu6_yh = $67")
        text = replace_section(text, "    .word MT56FE\n", "    .word MT3FEE\n", "")
        text = replace_section(text, 'MT56FE:\n    .byte "New subdirectory"', "MT3FEE:", "")
        text = replace_section(text, "x1B31:\n", "x1B3E:\n", "x1B31:\n    rts")
        text = replace_section(text, "MR3A26:\n", "Z3A83:\n", "")
        text = replace_section(text, "MR3A2C:\n", "MR3A29:\n", "")
        text = replace_section(text, "MR39B9:\n", "Z39BC:\n", "")
        for key in ("J", "U", "SHIFT + I"):
            text, count = re.subn(r"^; C= \+ " + re.escape(key) + r"\n    \.(?:word|byte) .*\n",
                                  "", text, flags=re.M)
            assert count == 2, key
        text = text.replace("ENABLE_NEWICOL = FALSE\n; Men", "ENABLE_NEWICOL = TRUE\n; Men")
        text = text.replace('"DT64-R03-EN V1.08"', '"TopDesk P/4 V1.08"')
        text = replace_section(text, "    ldy C0429\n", "Z077F:\n", """    bit p4Embedded
    bpl Z077F
    sta V0422
    ora #$50
    php
    sei
    jsr $cf48
    plp
    clc
    rts""")
        text = replace_section(text, "    jsr OpenRecordFile\n", "Z07B7:\n", '.include "read-record.inc"')
        text = text.replace("C0400:\n    .res 17", 'C0400:\n    .byte "DESK TOP"\n    .res 9,0')
        text = replace_section(text, "    sta C0424\n;Dateiname.", "@linit:\n", "    sta C0424")
        text = replace_section(text, "MAININIT:\n", "@lok:\n", """MAININIT:
    lda $ff19
    sta C_GEOS_FRAME
    lda screencolors
    sta C_GEOS_BACK
    sta C_PullDMenu
    sta C_DBoxBack
    lda #20
    sta millenium
    lda #$80
    sta Flag_TaskAktiv""")
        text = replace_section(text, "Z21B5:\n", ".export S244C", '.include "platform.inc"')
        text = replace_section(text, "S327F:\n", "F324E:\n", "S327F:\n    rts")
        # DTopDesk owns the back of the info block. Keep disk preferences
        # and QuickLinks there, but never restore MP3's REU bank numbers.
        text = replace_section(text, "Z0956:\n", ".if ENABLE_DIFFICOL = FALSE\n", """Z0956:
    bit p4Embedded
    bmi @lexit
    jsr S09C7
    txa
    bne @lexit
    lda BASE_SYSVAR +5
    beq @lexit""")
        text = replace_section(text, "S09DD:\n", "Z09EB:\n", """S09DD:
    bit p4Embedded
    bpl Z09EB
    rts""")
        text = replace_section(text, "Z0A51:\n", ".export V0A71", "    rts")
        text = replace_section(text, "Z37DC:\n", ".export S38DB", "Z37DC:\n    rts")
        text = replace_section(text, "S3186:\n", "Z31FD:\n", """S3186:
    lda #0
    sta V04AF
    lda C0424
    jsr SetDevice
    jsr OpenDisk
    jmp Z3A44""")
        text = replace_section(text, "MR3A3E:\n", "Z3A44:\n", "")
        text = replace_section(text, "DS3F9E:\n", "    ldx C04B5\n", "DS3F9E:\n    lda #32")
        text = text.replace("    .word MR3A3E", "    .word MR3824")
        text = text.replace('"  RAM desktop"', '"Save windows"')
        text = replace_section(text, "Z3B8F:\n", "    jsr GetFile\n", "Z3B8F:\n    jsr $c3b6")
        # TED is visible without the C64 InitForIO/DoneWithIO pair.
        text = replace_section(text, "    jsr InitForIO\n;Rahmenfarbe setzen.\n    lda C_GEOS_FRAME",
                               ";Oberstes Fenster.\n    ldx C042A\n;Prefs./PadCol laden.",
                               "    lda C_GEOS_FRAME\n    sta $ff19")
        text = text.replace("    jsr DoDlgBox", "    jsr p4Dialog")
        # Never exchange the active program with an MP3 REU bank. The
        # original copy loop chunks the file at the high buffer boundary.
        text = replace_section(text, "Z10BC:\n", "Z10C8:\n", "Z10BC:\n    rts")
        text = text.replace("COPYMEM_LOW = $6f00", "COPYMEM_LOW = $7200")
        text = text.replace("    lda #>( COPYMEM_MAX)", "    lda #>( COPYMEM_LOW)")
        text = text.replace("Z378F:\n", """.export p4FormatEntry
p4FormatEntry:
    ldx #VMod01
    lda #VJmp3
    jmp Z378F
Z378F:\n""")
        # No SID, CIA or accelerator registers are mapped over the kernel.
        text = replace_section(text, "S24C0:\n", "Z2515:\n", "S24C0:\n    rts")
        text = replace_section(text, "_slowCPU:\n", "AnimateOpen:\n",
                               "_slowCPU:\n_resetCPU:\n    rts")
        text = replace_section(text, "    jsr DrawSprite\n    jsr InitForIO\n;DnD:",
                               "; Datei |ffnen.", "    jmp DrawSprite")
        text = replace_section(text, "S51CE:\n", "    clc\n", """S51CE:
    lda #$7f
    jsr $f8ad
    and #$20""")
        text = replace_section(text, "Z423B:\n", "; Fortsetzung WindowHandler:", """Z423B:
    jsr S51CE
    ora #$5f
    pha
    lda #$fd
    jsr $f8ad
    and #$80
    sta p4Shift
    pla
    ora p4Shift
    tay
    rts
p4Shift: .byte 0""")
    if i == 1:
        # Keep the original confirmation UI and the geometry-specific BAM
        # builder together. Never change media between confirmation and I/O.
        module = (ref / "record12.s").read_text()
        fmt = module[module.index("N7A06:\n"):module.index(";*** Endadresse testen:")]
        fmt = replace_section(fmt, ";Modus 1571:", "    beq @lok", """    cpx #0
    bne @lerror
    jsr p4Format
@lerror:
    txa""")
        fmt = replace_section(fmt, "z78D0:\n", "d7B3B:\n", 'v79CF: .byte 0\n.include "format.inc"')
        fmt = fmt.replace("completey deleted!", "deleted. The disk ID will stay.")
        text = text.replace("N6EB8:\n", "    jmp N6EB8\n    jmp N7A06\nN6EB8:\n")
        text = text.replace("v7B58:\n", fmt + "v7B58:\n")
        text = text.replace("    jsr ReadLink", "    jsr ReadBlock")
        text = text.replace("    jsr AllocateBlock", "    jsr p4Allocate")
        text = text.replace("    jsr GetDirHead", "    jsr p4Head")
        text = text.replace("    jsr PutDirHead", "    jsr p4Commit")
        text = text.replace("dir3Head = $9c80", "dir3Head = p4Second")
        text = text.replace("v7B58:\n", '.include "bam.inc"\nv7B58:\n')
        for label in ("@lerase", "N7303"):
            text = text.replace(label + ":\n", label + ":\n    jsr p4Head\n    txa\n    beq :+\n    jmp S5CF3\n:\n", 1)
        text = text.replace("    jsr z75BC\n;BAM speichern.", "    jsr z75BC\n    txa\n    bne @lerr")
        text = replace_section(text, "    lda #<( curDirHead +$90)\n", "    ldx #r0\n    ldy #r1\n    lda #16", "    jsr p4DiskName")
    if i in (4, 6):
        text = text.replace('"Input driver (64)"', '"Input driver (Plus/4)"')
    if i == 2:
        text = text.replace('"- Special version"', '"Plus/4 port by "')
        text = text.replace('", requires MP3-64 3.3r6!"', '"Maciej Witkowiak"')
        text = text.replace('"- Resolution: 320x200"', '"GEOS Plus/4"')
        text = text.replace('", color with 8x8 pixel"', '", 320x200, TED colors"')
    if i == 4:
        text = text.replace("    ldy #16 -1\n@l12:\n    lda #$a0",
                            '    jsr p4DiskName\n    ldy #16 -1\n@l12:\n    lda #$a0')
        text = text.replace("    sta curDirHead +$90,y", "    sta (r0),y")
    if i == 8:
        text = replace_section(text, "    stx r11L\n;Zieldisk.", "; DiskCopy beenden.",
                               '.include "copy.inc"')
        text = replace_section(text, "z6F75:\n", "; Block schreiben.\n; Bei BAM-Block", "")
        text = replace_section(text, "@ldisk:\n    ldy #16 -1", "    cmp #$a0\n    bne @l2",
                               """@ldisk:
    jsr p4DiskName
    ldy #16 -1
@l1:
    lda (r0),y""")
        # Preserve the target name in the copied header, also for RAM1581.
        text = replace_section(text, "    ldy #$90\n@l1:\n    lda v6ED8", ";BAM#2 l|schen?", """    jsr p4NameOffset
    ldx #0
@l1:
    lda v6ED8,x
    bne :+
    lda #$a0
:   sta (r4),y
    iny
    inx
    cpx #16
    bcc @l1""")
        # Only a single-drive copy can prompt for a different disk.
        # With two drives, retrying a failed NewDisk here loops forever.
        text = replace_section(text, "@lswap:\n", "@lexit:\n    rts\n; Laufwerk Quelle", """@lswap:
    jsr @linit_drive
    cpx #0
    bne @lexit
    jsr NewDisk
    txa
    beq @lexit
    lda v6EEC
    cmp v6EED
    beq @lrepeat""")
        text = text.replace("    jsr @linit_drive\n@ldisk:", "    jsr @linit_drive\n    cpx #0\n    bne @lexit\n@ldisk:")
    if i == 9:
        # MP3's $50 selector auto-positions the buttons. The Plus/4
        # dispatcher indexes a 19-entry table and needs explicit positions.
        text = replace_section(text, "    .byte DBGETFILES | DBSETDRVICON,0,0\n",
                               "; 7: Neuen Ordner", """    .byte DBGETFILES, 6,4
    .byte OPEN, 17,8
    .byte CANCEL, 17,72
    .byte NULL""")
    if i == 10:
        text = replace_section(text, "N6EB5:\n", "@lfile:\n    lda C0424",
                               "N6EB5:\n    rts\nN70C3:")
    if i == 11:
        # No C64 parallel 64Net transport on the Plus/4 user port.
        text = replace_section(text, "z7A8D:\n", "v7A3D:\n",
                               "z7A8D:\nz7AC4:\nz7A42:\n    ldx #$ff\n    rts")
    if i == 12:
        text = text[:text.index("N7A06:\n")] + "N7A06:\n    jmp p4FormatEntry\n"
        # Keep the GEOS clock, omit the parallel CIA time-of-day update.
        text = replace_section(text, "@l31:\n    jsr InitForIO\n;Eingaben",
                               ";Sekunden l|schen.", "@l31:\n    jsr z7737")
        text = replace_section(text, "    sta hour\n", "    lda V6168 +OFF_MINUTES +0", "    sta hour")
        text = replace_section(text, "    sta minutes\n", "z77BB:\n", "    sta minutes\n    rts")
    if i == 7:
        text = replace_section(text, "z7561:\n", "N6F30:\n", '.include "devices.inc"')
        text = replace_section(text, "    lda r15L\n    sta r6L\n    lda r15H", "z6FB3:\n", """    lda r15H
    pha
    lda r15L
    pha
    jsr Board::install
    pla
    sta r15L
    pla
    sta r15H
    txa
    beq z6FB3
    jmp S5CF3
@lexit:
    rts
z6FB2:
    lda #<( PrntFilename)
    ldx #>( PrntFilename)
    jsr z6FB4
    ldx #r4
    jsr GetPtrCurDkNm
    ldy #0
:   lda (r4),y
    beq @lend
    cmp #$a0
    beq @lend
    sta PrntDiskName,y
    iny
    cpy #16
    bne :-
@lend:
    lda #0
    sta PrntDiskName,y
    jmp Board::cachePrinter""")
        text = replace_section(text, "z702A:\n", "d6FCB:\n", "z702A:\n    rts")
        text = replace_section(text, "    jsr z72FD\n", "z72FD:\n", '.include "drives.inc"')
        text = replace_section(text, "    sta firstBoot\n", "@l12:\n", "    sta firstBoot")
    if i in (1, 8):
        text = text.replace("    lda #DRIVE\n    sta d7B5D", "    lda #DB_USR_ROUT\n    sta d7B5D")
        text = text.replace("    .byte DRIVE    ,$07,$48", "    .byte DB_USR_ROUT\n    .word p4Drives")
    return text


if classic:
    from desktop22 import port
    includes = Path("src/desktop22").resolve()
start = 0x1956 if classic else 0x400
symbols = {"APP_RAM": 0x400, "DTOP_BASE": start}
records = []
for i in range(6 if classic else 13):
    base = f"record{i:02}"
    source = port(i, (ref / f"{base}.s").read_text())
    (out / f"{base}.s").write_text(source)
    origin = re.search(r"^    \.org (\w+)$", source, re.M)[1]
    addr = symbols[origin]
    run(["ca65", "-I", includes, base+".s", "-o", base+".o", "-l", base+".lst"],
        cwd=out, check=True)
    run(["ld65", "-C", ref.resolve() / "link.cfg", "-S", hex(addr), base+".o", "-o", base+".bin",
         "-Ln", base+".lbl", "-m", base+".map"], cwd=out, check=True)
    if i == 0:
        for line in (out / "record00.lbl").read_text().splitlines():
            _, value, label = line.split()
            symbols[label[1:]] = int(value, 16)
        (out / "main.inc").write_text("".join(
            f"{k} = ${v:04X}\n" for k, v in symbols.items() if k not in ("APP_RAM", "DTOP_BASE")))
    records.append((out / f"{base}.bin").read_bytes())
    if classic:
        assert addr+len(records[-1]) <= 0x6600
    elif i:
        limit = symbols["BASE_MOD_B"] + 0x5d0 if i in (5, 6) else 0x8000
        if i == 2:
            limit = symbols["COPYMEM_LOW"]  # Duplicate File uses the copy buffer.
        assert addr+len(records[-1]) <= limit, (base, "overlay overflow")
    print(base, hex(addr), len(records[-1]))

header = bytearray((root / "info.bin").read_bytes())
header[66:69] = bytes([0xc3, 4, 1])
header[75:92] = b"DeskTop P/4 V2.2\0" if classic else b"TopDesk P/4 V1.08"
header[94] = 0
header[132:] = bytes(122)
if classic:
    note = b"DeskTop 64 V2.2\rSource: Area6510\rPort: YTM/Elysium"
    header[158:158+len(note)] = note
header[69:75] = pack("<HHH", start, start+len(records[0]), symbols["MainInit" if classic else "MAININIT"])
cvt = bytearray(254)
cvt[0] = 0xc3
cvt[3:19] = b"DESK TOP".ljust(16, b"\xa0")
cvt[21:28] = bytes([1, 4, 26, 12, 31, 12, 30])
tag = b"PRG formatted GEOS file V1.0"
cvt[30:30+len(tag)] = tag
index = bytearray(254)
payload = bytearray()
for i, record in enumerate(records):
    blocks = (len(record)+253)//254
    index[2*i:2*i+2] = bytes([blocks, (len(record)-1)%254+2])
    payload.extend(record.ljust(blocks*254, b"\0"))
cvt[28:30] = pack("<H", len(payload)//254+2)
payload = payload[:len(payload) - (-len(records[-1]) % 254)]
Path("build/desktop-sparse.cvt").write_bytes(cvt+header+index+payload)

# Magic 128 mirrors the transfer routine below $8500 in every bank.
# Split only the resident record. Each overlay needs one bank switch.
window = 0x3b00
banks = [bytearray(records[0][:window]), bytearray(records[0][window:]),
         bytearray(), bytearray()]
table = {}
with (out / "magic.inc").open("w") as f:
    print(f"residentStart = ${start:04x}", file=f)
    print(f"lastSize = {len(banks[1])}", file=f)
    print(f"deskHeader = ${0x8500+len(banks[1]):04x}", file=f)
    print(f"embeddedFlag = ${symbols['p4Embedded']:04x}", file=f)
    banks[1].extend(b"\0\xff"+header)
    for i in sorted(range(1, len(records)), key=lambda i: -len(records[i])):
        size = len(records[i])
        bank = next(n for n, data in enumerate(banks) if len(data)+size <= window)
        dest = symbols["vlirModBase"] if classic else symbols["BASE_MOD_B" if i in (5, 6) else "BASE_MOD_A"]
        table[i] = pack("<HHHB", 0x8500+len(banks[bank]), dest, size, bank+4)
        banks[bank].extend(records[i])
    print("overlayTable:", file=f)
    for i in range(1, len(records)):
        print("    .byte " + ",".join(map(str, table[i])), file=f)
(out / "magic.assets").write_bytes(b"".join(data.ljust(window, b"\xff") for data in banks))
