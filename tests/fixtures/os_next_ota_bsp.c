#include <stdlib.h>

#include "os_ota.h"

uint16_t os_cd_scratch_words[1024];

int s760_scsi_raw(s760_media media, unsigned write, unsigned target,
                  const uint8_t *cdb, unsigned cdb_size, void *buffer,
                  unsigned bytes, unsigned ticks, unsigned *actual_bytes) {
    (void)media;
    (void)write;
    (void)target;
    (void)cdb;
    (void)cdb_size;
    (void)buffer;
    (void)bytes;
    (void)ticks;
    if (actual_bytes) *actual_bytes = 0U;
    return S760_UNSUPPORTED;
}

void __s760_soft_reboot(void) {
    abort();
}
