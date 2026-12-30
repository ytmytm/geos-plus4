"""Reassemble the complete English DTopDesk VLIR file against GEOS Plus/4."""
from pathlib import Path
import re
from struct import pack
from subprocess import run

root = Path("../dtopdesk")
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
        text = text.replace("C0400:\n    .res 17", 'C0400:\n    .byte "DESK TOP"\n    .res 9,0')
        text = replace_section(text, "    sta C0424\n;Dateiname.", "@linit:\n", "    sta C0424")
        text = replace_section(text, "MAININIT:\n", "@lok:\n", """MAININIT:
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
        text = text.replace("    jsr Z0956", "    ; Start with the compiled preferences.")
        text = text.replace("    jsr S09DD", "    ; Keep the executable read-only.")
        text = text.replace("    sta $d020", "    sta $ff19")
        text = text.replace("    jsr DoDlgBox", "    jsr p4Dialog")
        # Never exchange the active program with an MP3 REU bank. The
        # original copy loop chunks the file at the high buffer boundary.
        text = replace_section(text, "Z10BC:\n", "Z10C8:\n", "Z10BC:\n    rts")
        text = text.replace("    lda #>( COPYMEM_MAX)", "    lda #>( COPYMEM_LOW)")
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
    if i == 11:
        # No C64 parallel 64Net transport on the Plus/4 user port.
        text = replace_section(text, "z7A8D:\n", "v7A3D:\n",
                               "z7A8D:\nz7AC4:\nz7A42:\n    ldx #$ff\n    rts")
    if i == 12:
        # Keep the GEOS clock, omit the parallel CIA time-of-day update.
        text = replace_section(text, "@l31:\n    jsr InitForIO\n;Eingaben",
                               ";Sekunden l|schen.", "@l31:\n    jsr z7737")
        text = replace_section(text, "    sta hour\n", "    lda V6168 +OFF_MINUTES +0", "    sta hour")
        text = replace_section(text, "    sta minutes\n", "z77BB:\n", "    sta minutes\n    rts")
    if i == 7:
        text = replace_section(text, "    jsr z72FD\n", "z72FD:\n", '.include "drives.inc"')
        text = replace_section(text, "    sta firstBoot\n", "@l12:\n", "    sta firstBoot")
    return text


symbols = {"APP_RAM": 0x400}
records = []
for i in range(13):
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
            f"{k} = ${v:04X}\n" for k, v in symbols.items() if k != "APP_RAM"))
    records.append((out / f"{base}.bin").read_bytes())
    print(base, hex(addr), len(records[-1]))

header = bytearray((root / "info.bin").read_bytes())
header[66:69] = bytes([0xc3, 4, 1])
header[75:92] = b"TopDesk P/4 V1.08"
header[94] = 0
header[158:] = b"DTopDesk64-EN 1.08a for GEOS Plus/4.\rGEOSDev. Plus/4 port by YTM/Elysium.".ljust(96, b"\0")
header[69:75] = pack("<HHH", 0x400, 0x400+len(records[0]), symbols["MAININIT"])
cvt = bytearray(254)
cvt[0] = 0xc3
cvt[3:19] = b"DESK TOP".ljust(16, b"\xa0")
cvt[21:28] = bytes([1, 4, 26, 12, 27, 19, 1])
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
    print(f"lastSize = {len(banks[1])}", file=f)
    print(f"deskHeader = ${0x8500+len(banks[1]):04x}", file=f)
    print(f"embeddedFlag = ${symbols['p4Embedded']:04x}", file=f)
    banks[1].extend(b"\0\xff"+header)
    for i in sorted(range(1, 13), key=lambda i: -len(records[i])):
        size = len(records[i])
        bank = next(n for n, data in enumerate(banks) if len(data)+size <= window)
        dest = symbols["BASE_MOD_B" if i in (5, 6) else "BASE_MOD_A"]
        table[i] = pack("<HHHB", 0x8500+len(banks[bank]), dest, size, bank+4)
        banks[bank].extend(records[i])
    print("overlayTable:", file=f)
    for i in range(1, 13):
        print("    .byte " + ",".join(map(str, table[i])), file=f)
(out / "magic.assets").write_bytes(b"".join(data.ljust(window, b"\xff") for data in banks))
