/* BlueSCSI DaynaPORT WiFi OTA receiver for S-760FX (UDP port 7600 -> SCSI ID 0 boot disk).
 * Matches OS Next OTA protocol (cmds 1..7) so scripts/s760_wifi_ota.py can push updates
 * or switch between S-760FX and OS Next over WiFi without touching the SD card.
 */
#include <string.h>
#include <s760/media.h>
#include "fx_engine.h"

extern void __s760_soft_reboot(void);
extern int s760_scsi_raw(s760_media handle, unsigned write, unsigned target,
                         const uint8_t *cdb, unsigned cdb_size,
                         void *buffer, unsigned bytes, unsigned ticks,
                         unsigned *actual_bytes);

#define FX_OTA_UDP_PORT       7600U
#define FX_OTA_BOOT_TARGET    0U
#define FX_OTA_SAMPLE_TARGET  1U
#define FX_OTA_NET_TARGET     6U
#define FX_OTA_SCSI_TICKS     12000U
#define FX_OTA_MAX_SECTORS    20480U
#define FX_OTA_SAMPLE_SECTORS 1440U
#define FX_OTA_PAYLOAD_SIZE   522U

__attribute__((aligned(2))) static uint8_t g_ota_rx[1536];
__attribute__((aligned(2))) static uint8_t g_ota_sec[512];

static uint16_t fx_ota_crc16(const uint8_t *hdr4, const uint8_t *sec512) {
 uint16_t crc = 0xFFFFU;
 for (unsigned i = 0U; i < 4U; ++i) {
  crc ^= (uint16_t)hdr4[i];
  for (uint8_t b = 0U; b < 8U; ++b) {
   crc = (crc & 1U) ? (uint16_t)((crc >> 1) ^ 0xA001U) : (uint16_t)(crc >> 1);
  }
 }
 for (unsigned i = 0U; i < 512U; ++i) {
  crc ^= (uint16_t)sec512[i];
  for (uint8_t b = 0U; b < 8U; ++b) {
   crc = (crc & 1U) ? (uint16_t)((crc >> 1) ^ 0xA001U) : (uint16_t)(crc >> 1);
  }
 }
 return crc;
}

static void fx_ota_emit_ack(s760_fx_engine *fx, uint8_t al, uint8_t val) {
 if (!fx) return;
 uint8_t saved = fx->sysex_tx_echo;
 fx->sysex_tx_echo = 1U;
 (void)s760_fx_emit_sysex_param(fx, 0x00U, al, val & 0x7FU);
 fx->sysex_tx_echo = saved;
}

static void fx_ota_emit_read_crc(s760_fx_engine *fx, uint8_t seq, uint16_t crc) {
 if (!fx || !fx->midi_tx) return;
 uint8_t dev = (fx->sysex_device_id >= 1U) ? (uint8_t)((fx->sysex_device_id - 1U) & 0x7FU) : 0x10U;
 uint8_t msg[13] = { 0xF0U, 0x41U, dev, 0x57U, 0x12U, 0U, 0x18U };
 msg[7] = (uint8_t)(seq & 0x3FU);
 msg[8] = (uint8_t)(crc & 0x7FU);
 msg[9] = (uint8_t)((crc >> 7) & 0x7FU);
 msg[10] = (uint8_t)(crc >> 14);
 msg[11] = (uint8_t)((0U - 0x18U - msg[7] - msg[8] - msg[9] - msg[10]) & 0x7FU);
 msg[12] = 0xF7U;
 for (uint8_t i = 0U; i < sizeof(msg); ++i) {
  if (fx->midi_tx(fx->midi_tx_user, msg[i]) != S760_OK) return;
 }
}

int fx_ota_run(s760_media media, s760_fx_engine *fx) {
 if (!media) {
  fx_ota_emit_ack(fx, 0x16U, 0x7EU);
  return S760_NOT_READY;
 }

 uint8_t net_id = FX_OTA_NET_TARGET;
 uint8_t found = 0U;

 static const uint8_t cdb_mac[6] = { 0x09U, 0U, 0U, 0U, 18U, 0U };
 for (int8_t tid = (int8_t)FX_OTA_NET_TARGET; tid >= 1; --tid) {
  unsigned got = 0U;
  memset(g_ota_rx, 0, 24U);
  int e = s760_scsi_raw(media, 0U, (unsigned)tid, cdb_mac, 6U, g_ota_rx, 18U, FX_OTA_SCSI_TICKS, &got);
  if ((e == S760_OK || e == S760_SHORT) && got >= 6U) {
   net_id = (uint8_t)tid;
   found = 1U;
   break;
  }
 }
 if (!found) {
  fx_ota_emit_ack(fx, 0x16U, 0x7FU);
  return S760_NO_DEVICE;
 }

 static const uint8_t cdb_en[6] = { 0x0EU, 0U, 0U, 0U, 0U, 0x80U };
 (void)s760_scsi_raw(media, 0U, net_id, cdb_en, 6U, (void *)0, 0U, FX_OTA_SCSI_TICKS, (unsigned *)0);

 fx_ota_emit_ack(fx, 0x16U, net_id);

 static const uint8_t cdb_rx[6] = { 0x08U, 0U, 0U, 0x05U, 0xECU, 0xC0U };
 uint32_t idle_polls = 0U;
 while (idle_polls < 15000UL) {
  idle_polls++;
  unsigned got = 0U;
  g_ota_rx[0] = 0U; g_ota_rx[1] = 0U;
  int e = s760_scsi_raw(media, 0U, net_id, cdb_rx, 6U, g_ota_rx, 1516U, FX_OTA_SCSI_TICKS, &got);
  if (e != S760_OK && e != S760_SHORT) continue;
  uint16_t flen = (uint16_t)(((uint16_t)g_ota_rx[0] << 8) | g_ota_rx[1]);
  if (flen < 14U + 20U + 8U + FX_OTA_PAYLOAD_SIZE || flen > 1510U || got < flen + 6U) continue;
  const uint8_t *eth = g_ota_rx + 6U;
  if (eth[12] != 0x08U || eth[13] != 0x00U) continue;
  const uint8_t *ip = eth + 14U;
  uint8_t ihl = (uint8_t)((ip[0] & 0x0FU) * 4U);
  if ((ip[0] >> 4) != 4U || ihl < 20U || ip[9] != 17U || (ip[6] & 0x3FU) || ip[7]) continue;
  uint16_t ip_len = (uint16_t)(((uint16_t)ip[2] << 8) | ip[3]);
  if (ip_len < ihl + 8U + FX_OTA_PAYLOAD_SIZE || ip_len > flen - 14U) continue;
  const uint8_t *udp = ip + ihl;
  uint16_t dport = (uint16_t)(((uint16_t)udp[2] << 8) | udp[3]);
  uint16_t udp_len = (uint16_t)(((uint16_t)udp[4] << 8) | udp[5]);
  if (dport != FX_OTA_UDP_PORT || udp_len != 8U + FX_OTA_PAYLOAD_SIZE || udp_len != ip_len - ihl) continue;

  const uint8_t *pay = udp + 8U;
  if (pay[0] != 0x53U || pay[1] != 0x37U || pay[2] != 0x36U || pay[3] != 0x30U) continue;

  uint8_t cmd = pay[4];
  uint8_t seq = pay[5];
  uint16_t lba = (uint16_t)((uint16_t)pay[6] | ((uint16_t)pay[7] << 8));
  uint16_t want_crc = (uint16_t)((uint16_t)pay[8] | ((uint16_t)pay[9] << 8));
  const uint8_t *sec = pay + 10U;
  if (fx_ota_crc16(pay + 4U, sec) != want_crc) {
   fx_ota_emit_ack(fx, 0x17U, 0x41U);
   continue;
  }

  if (cmd == 1U || cmd == 4U || cmd == 6U || cmd == 7U) {
   uint8_t sample_cmd = (uint8_t)(cmd >= 5U);
   if (lba >= (sample_cmd ? FX_OTA_SAMPLE_SECTORS : FX_OTA_MAX_SECTORS)) {
    fx_ota_emit_ack(fx, 0x17U, 0x40U);
    continue;
   }
   idle_polls = 0U;
   uint8_t write = (uint8_t)(cmd == 1U || cmd == 6U);
   if (write) memcpy(g_ota_sec, sec, 512U);
   int io = s760_scsi_block(media, write,
                            sample_cmd ? FX_OTA_SAMPLE_TARGET : FX_OTA_BOOT_TARGET, (uint32_t)lba,
                            g_ota_sec, 512U, 30000U);
   if (io != S760_OK) {
    fx_ota_emit_ack(fx, 0x17U, write ? 0x42U : 0x43U);
   } else if (write) {
    fx_ota_emit_ack(fx, 0x17U, (uint8_t)(seq & 0x3FU));
   } else {
    fx_ota_emit_read_crc(fx, seq, fx_ota_crc16(pay + 4U, g_ota_sec));
   }
  } else if (cmd == 2U) {
   fx_ota_emit_ack(fx, 0x17U, 0x7DU);
   break;
  } else if (cmd == 3U) {
   fx_ota_emit_ack(fx, 0x17U, 0x7EU);
   __s760_soft_reboot();
   break;
  }
 }

 static const uint8_t cdb_dis[6] = { 0x0EU, 0U, 0U, 0U, 0U, 0x00U };
 (void)s760_scsi_raw(media, 0U, net_id, cdb_dis, 6U, (void *)0, 0U, FX_OTA_SCSI_TICKS, (unsigned *)0);
 return S760_OK;
}
