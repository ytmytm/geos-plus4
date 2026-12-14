/* Test binary only. Inject host events, leaving SID conversion and port
   selection to VICE. The monitor supplies a one-shot command at $5FF0. */
/* Compile the patched GTK code in this test translation unit to exercise
   its private motion functions without moving the user's desktop pointer. */
#include "../build/input-vice/src/arch/gtk3/uimachinewindow.c"
#include "joyport.h"
#include "joystick.h"
#include "mouse.h"
#include "mouse_1351.h"
#include "mouse_paddle.h"
#include "lightpen.h"

extern uint8_t mem_ram[];
uint8_t __real_read_joyport_potx(void);
uint8_t __wrap_read_joyport_potx(void);

uint8_t __wrap_read_joyport_potx(void)
{
    uint8_t *input = mem_ram + 0x5ff0;
    joystick_device_t stick = {0};
    joystick_axis_t axis = {0};

    switch (input[0]) {
        case 1:
            if (!enable_capture) {
                mouse_host_capture(320, 200);
            }
            mouse_host_moved(input[1], input[2]);
            mouse_1351_button_left(input[3]);
            break;
        case 2:
            mouse_move((int8_t)input[1], (int8_t)input[2]);
            paddles_button_left(input[3]);
            break;
        case 3:
            stick.joyport = JOYPORT_PLUS4_SIDCART;
            axis.maximum = 255;
            axis.mapping.pot = 1;
            joy_set_axis_value(&stick, &axis, input[1]);
            axis.mapping.pot = 2;
            joy_set_axis_value(&stick, &axis, input[2]);
            joystick_set_value_absolute(stick.joyport, (input[3] & 3) << 4);
            break;
        case 4:
            lightpen_update(0, input[1], input[2], input[3]);
            break;
        default:
            return __real_read_joyport_potx();
    }
    input[0] = 0;
    return __real_read_joyport_potx();
}

void __real_mouse_poll(void);
void __wrap_mouse_poll(void);

void __wrap_mouse_poll(void)
{
    uint8_t *input = mem_ram + 0x5ff0;
    if (input[0] == 5) {
        input[0] = 0;
        if (!enable_capture) {
            mouse_host_capture(320, 200);
        }
        mouse_host_moved(input[1], input[2]);
        mouse_button(0, input[3]);
    }
    __real_mouse_poll();
}
