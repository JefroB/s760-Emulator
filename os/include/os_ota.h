#ifndef OS_OTA_H
#define OS_OTA_H

#include <stdint.h>
#include "os_storage.h"
#include "os_engine.h"

/* BlueSCSI DaynaPORT WiFi OTA receiver (UDP port 7600 -> SCSI ID 0 boot disk).
 * Triggered via SysEx DT1 40 07 0B; soft-reboot via DT1 40 07 0C or OTA cmd 3. */
int os_ota_run(os_storage_ctx *st, os_engine_ctx *eng);
void os_ota_soft_reboot(void);

#endif
