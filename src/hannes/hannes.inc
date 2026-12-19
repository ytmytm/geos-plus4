HANNES_REG = $fd16
; P7=0 switches from $1000. P6=0 keeps TED in home RAM on Hannes512.
HANNES_FIRST = $3c          ; first RAM1541 bank on all supported layouts
HANNES_HOME = $ff           ; reset mapping with $4000 boundary
PAGES_PER_BANK = 228        ; $1000-$F3FF, three banks cover 683 D64 sectors
