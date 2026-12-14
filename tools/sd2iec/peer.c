// Compile the stock loader dispatcher, GEOS block routines and AVR timing
// with a disposable sector in place of FAT/SD and a mailbox for DOS calls.
#include <avr/io.h>
#include <avr/pgmspace.h>
#include <util/atomic.h>
#include <util/crc16.h>
#include <util/delay.h>
#include <stdbool.h>
#include <string.h>
#include "asmconfig.h"
#include "fastloader.h"
typedef struct iec_bus iec_bus_t;
#include "fastloader-ll.h"

#define IEC_CLOCK (PINA & 2)
#define IEC_ATN 1
#define key_pressed(mask) (box.keys & (mask))
#define reset_key(mask) (box.keys &= ~(mask))
#define set_dirty_led(x)
#define set_data(x) do { if (x) PORTB &= ~1; else PORTB |= 1; } while (0)
#define set_clock(x) do { if (x) PORTB &= ~2; else PORTB |= 2; } while (0)
#define delay_ms _delay_ms
#define delay_us _delay_us
#define uart_puts_P(x)
#define uart_flush()
#define uart_putcrlf()
#define uart_puthex(x)
#define uart_putc(x)
#define uart_trace(...)
#define display_address(x)
#define set_busy_led(x)
#define stick_buffer(x)
#define mark_buffer_dirty(x)
#define mark_buffer_clean(x)
#define capture_fl_data(a,b)
#define crc16_update _crc16_update
#define ERROR_WRITE_PROTECT 26
#define ERROR_UNKNOWN_DRIVECODE 98
#define set_error_ts(e,t,s) (current_error = (e))
#define BUFFER_SYS_CAPTURE1 1

typedef struct { uint8_t data[256], secondary, position, lastused; } buffer_t;
static buffer_t buffers[2], *capture_buffer;
static uint8_t allocated, capture_offset, current_error;
static uint16_t capture_address, capture_remain, datacrc = 0xffff;
static fastloaderid_t previous_loader;
fastloaderid_t detected_loader;
uint8_t (*fast_get_byte)(void);
uint8_t (*fast_send_byte)(uint8_t);
static buffer_t *alloc_system_buffer(void) { return &buffers[allocated++]; }
void load_geos_s1(uint8_t n) { __builtin_trap(); }

// Keep the mailbox in a separate SRAM section, outside the two buffers.
struct mailbox {
    uint8_t length, command[8], unit, error, sector[256], track, sec, request, keys;
};
volatile struct mailbox box __attribute__((section(".mailbox")));
#define command_buffer box.command
#define command_length box.length
#define device_address box.unit
static void transfer_sector(uint8_t t, uint8_t s, uint8_t request) {
    box.track = t;
    box.sec = s;
    box.request = request;
    while (box.request) {}
    current_error = box.error;
}
#define read_sector(buf,part,t,s) do { transfer_sector(t,s,1); \
    memcpy((buf)->data, (void *)box.sector, 256); } while (0)
#define write_sector(buf,part,t,s) do { memcpy((void *)box.sector, (buf)->data, 256); \
    transfer_sector(t,s,2); } while (0)

// Single mounted image. Pass the current image type through the mailbox.
// The DOS parser also asks for FAT metadata and a volume label.
#define ERRORBUFFER_IDX 0
#define error_buffer buffers[0].data
#define set_error(e) __builtin_trap()
#define D64_TYPE_MASK 0x7f
static const uint8_t system_partition_info[31] PROGMEM = {0};
static const uint8_t max_part = 1, current_part = 0, d64ops = 0;
static uint8_t ops_scratch[17];
static uint8_t disk_label(uint8_t part, uint8_t *label) { return 0; }
static struct {
    const uint8_t *fop;
    uint8_t imagetype;
    struct { uint32_t fatbase, max_clust, csize; } fatfs;
    struct { uint32_t fsize; } imagehandle;
} partition[1];

// The simulated image layer implements change_disk, the firmware polls keys.
static void change_disk(void) {
    box.request = 3;
    while (box.request) {}
    box.keys = 0;
}

#include "handlers.inc"

int main(void) {
    DDRB = 3;
    device_address = 8;
    for (unsigned i=0; i<256; ++i) box.sector[i] = i;
    for (;;) {
        while (!command_length) {}
        allocated = 0;
        current_error = 0;
        if (command_buffer[0] == 'G') {
            partition[0].fop = &d64ops;
            partition[0].imagetype = box.track;
            partition[0].imagehandle.fsize = (box.track == 4 ? 3200UL :
                                             box.track == 3 ? 1366UL : 683UL) * 256;
            parse_getpartition();
            memcpy((void *)box.sector, error_buffer, 31);
        } else if (command_buffer[2] == 'W') handle_memwrite();
        else handle_memexec();
        box.error = current_error;
        command_length = 0;
    }
}
