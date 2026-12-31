"""Pointer paths for the English classic desktop in the shared VLIR harness."""


def exercise(case, press, idle, settle, snapshot, address, work, symbols):
    def move(x, y):
        return [f"> 003a {x & 255:02x} {x >> 8:02x} {y:02x}", *idle(250)]

    def click(x, y):
        return [*move(x, y), *press(x, y, 5), *settle]

    def menu(x, y):
        return [*click(x, 6), *click(x+10, y)]

    def keys(chars):
        return [cmd for c in chars for cmd in
                (f"> 87d7 00 01 00 {c:02x}", "> 0039 80", *idle(4))] + settle

    if case.startswith("colors"):
        def screen(name):
            # Park the software pointer outside the saved area for every dump.
            return move(280, 180) + settle + snapshot(name) + [
                f'bsave "{work}/{name}.ted" 0 $9800 $bf3f']
        # Keep the minute rollover out of the bitmap comparison.
        return ([f"> {symbols['flagUpdClock']:04x} ff"] + screen("pad") + menu(14, 20) + snapshot("geos") + click(160, 95) +
                screen("first") + menu(14, 34) + snapshot("about") + click(160, 95) +
                screen("second"))
    if case.startswith("validate"):
        return menu(90, 75)
    if case.startswith("format"):
        return menu(90, 103) + snapshot("format") + keys(b"P4 FORMAT\r")
    if case.startswith("rename"):
        return menu(90, 47) + snapshot("rename") + keys(b"Q\r")
    if case.startswith("diskcopy"):
        return menu(90, 61) + click(77, 114) + snapshot("replace") + click(77, 114)
    if case == "erase":
        return menu(90, 89) + click(78, 113)
    if case == "undelete":
        return (click(164, 58) + menu(38, 89) + click(78, 113) +
                snapshot("deleted") + menu(38, 103))
    if case == "file-name":
        return click(164, 58) + menu(38, 47) + keys(b"X\r")
    if case == "apps":
        return (click(108, 58) + menu(38, 20) + snapshot("geowrite") +
                ["m 849b 849c"] + click(174, 112) + ["m 849b 849c"])
    if case == "copy":
        return click(291, 72) + click(108, 58) + click(108, 58) + click(291, 36)
    if case == "duplicate":
        return click(108, 58) + menu(38, 34) + keys(b"X\r")
    if case == "devices":
        return (keys([0xc2]) + ["m 848e 8491"] + snapshot("c") +
                keys([0xc2]) + ["m 848e 8491"] + snapshot("d"))
    if case == "selector":
        return (menu(14, 62) + click(128, 119) + snapshot("list") +
                click(100, 107) + click(208, 114) + ["m 88cb 88dd", "m fb89 fb89"])
    if case == "ram":
        return click(289, 113) + click(290, 73) + ["m 848e 8491", "m 8204 8213"]
    if case == "clock":
        return menu(181, 20) + ["m 84a3 84a4"] + keys(b"\r") + ["m 84a3 84a4", "m 8516 851b"]
    if case in ("geos", "about", "bootD"):
        return menu(14, 20 if case == "geos" else 34) + [
            f'bsave "{work}/credit.bin" 0 ${address("enhanced", 5)} ${int(address("enhanced", 5),16)+35:04x}']
    if case == "accessory":
        return menu(14, 118) + [f'bsave "{work}/rechner.bin" 0 $5240 $524f'] + click(198, 101)
    raise ValueError(case)
