HANNES_REG = $fd16
; P7=0 switches from $1000. P6=0 keeps TED in home RAM on Hannes512.
HANNES_RESET = $ff          ; reset mapping with $4000 boundary
; Only the experimental ROM changes the eight-bank layout.
.ifdef HANNES_70
HANNES_512_BASE = $70
.else
HANNES_512_BASE = $38
.endif
.ifdef HANNES_70
HANNES_FIRST = $74          ; RAM1541 uses the last three expansion banks
HANNES_HOME = $77
.elseif .defined(HANNES_P6)
HANNES_FIRST = $7c          ; 6502plus4, P6 high on every transfer
HANNES_HOME = $7f
.else
HANNES_FIRST = $3c
HANNES_HOME = HANNES_RESET
.endif
PAGES_PER_BANK = 228        ; $1000-$F3FF, three banks cover 683 D64 sectors
