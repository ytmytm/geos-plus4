// The virtual drive transports DOS commands. The turbo link runs on the AVR.
#include <stdint.h>
#include <stdlib.h>
#include "vdrive.h"
#include "bus.c"

static int active;
static uint64_t origin;
static int lines_at(uint64_t clk, int out) {
    int value = bus(20000 + (clk-origin)*8000000/1773447, out);
    if (!mailbox(0, -1)) active = 0;
    return value;
}

const char *__real_cbmdos_errortext(unsigned);
const char *__wrap_cbmdos_errortext(unsigned code) {
    return code == 73 ? "SD2IEC V1.0" : __real_cbmdos_errortext(code);
}

extern uint64_t maincpu_clk;
int __real_vdrive_command_execute(void *, const uint8_t *, unsigned);
int vdrive_command_set_error(void *, int, unsigned, unsigned);
int __wrap_vdrive_command_execute(void *d, const uint8_t *cmd, unsigned n) {
    int query = n == 3 && !memcmp(cmd, "G-P", 3);
    if (query || (n >= 3 && (!memcmp(cmd, "M-W", 3) || !memcmp(cmd, "M-E", 3)))) {
        if (!avr) {
            geometry = atoi(getenv("SD_IMAGE_TYPE"));
            assert(geometry >= 2 && geometry <= 4);
            unsigned char code[8192];
            FILE *fp = fopen("build/sd2iec/peer.bin", "rb");
            assert(fp);
            init(code, fread(code, 1, sizeof code, fp));
            fclose(fp);
            fp = fopen(getenv("SD_DISK"), "rb");
            assert(fp);
            size_t len = fread(disk, 1, sizeof disk, fp);
            assert(len == blocks[geometry]*256);
            fclose(fp);
            bus(20000, 0);
            origin = maincpu_clk;
        }
        lines_at(maincpu_clk, 0);
        assert(n <= 8 && !mailbox(0,-1));
        for (int i=0; i<n; i++) mailbox(i+1, cmd[i]);
        if (query) mailbox(267, geometry);
        mailbox(0, n);
        if (query) {
            bus(avr->cycle+10000, 0);
            assert(!mailbox(0, -1));
            vdrive_command_set_error(d, 0, 0, 0);
            bufferinfo_t *p = &((vdrive_t *)d)->buffers[15];
            for (int i=0; i<31; i++) p->buffer[i] = mailbox(11+i, -1);
            p->length = 30;
            return 0;
        }
        active = cmd[2]=='E';
        fprintf(stderr, "AVR M-%c length %u\n", cmd[2], n);
        return vdrive_command_set_error(d, 0, 0, 0);
    }
    return __real_vdrive_command_execute(d,cmd,n);
}

extern uint8_t mem_read(uint16_t);
extern void mem_store(uint16_t, uint8_t);
void sd_write(uint64_t clk, int data) {
    if (!active) return;
    if (mem_read(0x52ff) == 0x4b && (mem_read(0x52fe) == 1 || mem_read(0x52fe) == 2)) {
        mailbox(270, mem_read(0x52fe));
        mem_store(0x52ff, 0);
    }
    lines_at(clk, data & 3);
}
int sd_read(uint64_t clk, int input) {
    if (!active) return input;
    int v = lines_at(clk, -1);
    return ((v&1)<<7) | ((v&2)<<5);
}
