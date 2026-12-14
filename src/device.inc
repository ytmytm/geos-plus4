; Private interface between the compressed high kernel and the GEOS cartridge.
ROM_SWITCH = $800a
BANK_SAVE  = $cedb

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
