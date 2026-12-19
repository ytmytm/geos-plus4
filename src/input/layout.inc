; Disk driver ABI shared with the startup loader.
inputBase = $fb80
inputLength = $0170
joystickLength = $017d       ; original code and tables through $FCFC
inputId = inputBase+9
inputState = inputId+1
inputCode = inputState+14
limits = inputState+4
keyboardMode = 6
inputCount = keyboardMode+1
serialMode = 5
.scope Pointer
potX = $fd59
potY = $fd5a
buttons = $fd80
.endscope
