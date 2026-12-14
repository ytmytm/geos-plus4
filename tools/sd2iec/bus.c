// One AVR instance and one wired-AND IEC bus per test process.
#include <simavr/sim_avr.h>
#include <simavr/avr_ioport.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>

static unsigned char disk[3200*256];
static unsigned geometry = 2;
static const unsigned blocks[] = {0, 0, 683, 1366, 3200};

static unsigned sectors(unsigned track) {
    if (geometry == 4) return 40;
    track = (track-1)%35+1;
    return track <= 17 ? 21 : track <= 24 ? 19 : track <= 30 ? 18 : 17;
}

static void sector(unsigned char *box) {
    if (box[269] == 3) {
        // Two same-ID images differ in T1 S0 and just one metadata byte.
        // On D81 even the header is identical. Only BAM page 2 changes.
        static unsigned selected;
        assert(box[270] == 1 + selected);
        selected ^= 1;
        disk[2] ^= 0xff;
        disk[256*(geometry == 4 ? 1562 : 357)+255] ^= 1;
        box[269] = 0;
        return;
    }
    const unsigned track = box[267], sector = box[268];
    unsigned block = sector;
    for (unsigned t = 1; t < track; ++t)
        block += sectors(t);
    assert(track && sector < sectors(track) && block < blocks[geometry]);
    if (box[269] == 1) {
        memcpy(box+11, disk+256*block, 256);
        box[10] = 0;
    } else if (!box[10]) {
        memcpy(disk+256*block, box+11, 256);
    }
    box[269] = 0;
}

static avr_t *avr;
static avr_irq_t *pins[2];
static unsigned host, lines;

static void update(void) {
    unsigned next = ~(host | avr->data[0x25]) & 3;  // PORTB on ATmega1284P
    for (int i = 0; i < 2; ++i)
        if ((next ^ lines) & (1 << i))
            avr_raise_irq(pins[i], (next >> i) & 1);
    lines = next;
}

void init(unsigned char *flash, int size) {
    avr = avr_make_mcu_by_name("atmega1284p");
    assert(avr);
    avr_init(avr);
    avr->frequency = 8000000;
    avr_loadcode(avr, flash, size, 0);
    for (int i = 0; i < 2; ++i)
        pins[i] = avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('A'), i);
    update();
    for (int i=0; i<256; ++i) disk[i] = i;
}

int bus(unsigned cycles, int output) {
    while (avr->cycle < cycles) {
        int state = avr_run(avr);
        assert(state == cpu_Running);
        update();
        if (avr->data[0x800+269]) sector(avr->data+0x800);
    }
    if (output >= 0) {
        host = output;
        update();
    }
    return lines;
}

int mailbox(int offset, int data) {
    if (data >= 0) avr->data[0x800 + offset] = data;
    return avr->data[0x800 + offset];
}
