// ATmega1284P test wiring. Outputs pull the corresponding input low.
#define CONFIG_LOADER_GEOS
#define CONFIG_HAVE_IEC
#define IEC_INPUT PINA
#define IEC_PIN_DATA 0
#define IEC_PIN_CLOCK 1
#define IEC_PIN_ATN 2
#define IEC_PIN_SRQ 3
#define IEC_OUTPUT PORTB
#define IEC_OPIN_DATA 0
#define IEC_OPIN_CLOCK 1
#define IEC_OPIN_ATN 2
#define IEC_OPIN_SRQ 3
#define IEC_OBIT_DATA 1
#define IEC_OBIT_CLOCK 2
#define IEC_OBIT_ATN 4
#define IEC_OBIT_SRQ 8
#define IEC_BIT_DATA 1
#define IEC_BIT_CLOCK 2
#define IEC_BIT_ATN 4
#define IEC_BIT_SRQ 8
