#include <stdlib.h>
#include <string.h>

/* Override only the second browser's device number. */
char *drive9_getenv(const char *name)
{
    return strcmp(name, "P1551_DEVICE_NUMBER") == 0 ? "9" : getenv(name);
}
