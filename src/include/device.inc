; Private interface between the compressed high kernel and the GEOS cartridge.
ROM_SWITCH = $800a
BANK_SAVE  = $cedb
SELECT_ROM_AT_BORDER = $97e4

; Overlay identifiers are independent of GEOS driveType values.
PROFILE_1541 = 1
PROFILE_1551 = 2
PROFILE_SD   = 3
PROFILE_RAM  = 4

; Once a TCBM drive changes logical slot, retain its original TPI.
PROFILE_1551_A = 5
PROFILE_1551_B = 6
PROFILE_SD_A   = 7
PROFILE_SD_B   = 8
PROFILE_1571 = 9
PROFILE_1581 = 10
PROFILE_RAM71 = 11
PROFILE_RAM81 = 12
PROFILE_SD2IEC = 13
PROFILE_SD71 = 14
PROFILE_SD81 = 15
; Native U0 media retain their physical TPI even after a DeskTop swap.
PROFILE_T71A = 16
PROFILE_T71B = 17
PROFILE_T81A = 18
PROFILE_T81B = 19
CACHE_OWNER = $88bf            ; indexed by GEOS unit, swapped by DeskTop
ACTIVE_KIND = BANK_SAVE+5
CALL_SERVICE = $cf48
LOAD_DIALOG = $40
ROM_INPUT = $40             ; add 1..5 for the Magic Cart input drivers
ROM_DESKTOP = $50           ; add 0..5 for Magic128 DeskTop records
ROM_DESKTOP_LOAD = $c071    ; Magic128 kernel entry for boot and restart
IEC_PAIRS = $c010
IEC_WINDOW = $c040
; The two sprite backgrounds at $FF40 and $FF94 extend through $FFE7.
IEC_STATE = $ffe8
BOOT_PREFS = $ffed
IEC_START = $10             ; add low ROM selector, bit 5 selects SD2IEC
IEC_START_SD = $30
SD2IEC_EXEC = $03dc

; Private cartridge services, called with the interrupt mask set.
SHADOW_CALL = $cf6c
SHADOW_MODE = $fb55
SHADOW_HIT = $fb56
SHADOW_RESET = $80
SHADOW_LOOKUP = $90
SHADOW_IMAGE = $94          ; no sensor, verify D81 BAM pages too
SHADOW_DROP = $98           ; discard one original owner and T/S
SHADOW_FILL = $a0
.ifdef HANNES_70
SHADOW_CONTROL = $76
.elseif .defined(HANNES_P6)
SHADOW_CONTROL = $7e
.else
SHADOW_CONTROL = $3e
.endif
SHADOW_ENTRY = $f400

; DeskTop saves these four bytes with the destination BAM during VLIR copy.
NATIVE_STATE = $96ce
NATIVE_SIZE = 4

; Printer selection arms the GetFile vector after a complete transfer.
DISK_GET_FILE = $d419
PRINTER_GET_FILE = $ce9f
PRINTER_BANK = $ceb0
FETCH_PRINTER = $3c
STORE_PRINTER = $3d
CLEAR_KERNEL = $3e
