#include <string.h>
#include <s760/media.h>
#include "os_ota.h"

extern void __s760_soft_reboot(void);
extern uint16_t os_cd_scratch_words[1024]; /* Shared 2048-byte aligned near buffer */
extern int s760_scsi_raw(s760_media handle, unsigned write, unsigned target,
                         const uint8_t *cdb, unsigned cdb_size,
                         void *buffer, unsigned bytes, unsigned ticks,
                         unsigned *actual_bytes);

#define OTA_UDP_PORT      7600U
#define OTA_BOOT_TARGET   0U     /* SCSI ID 0: dedicated S760NEXT_BOOT.img */
#define OTA_SAMPLE_TARGET 1U     /* SCSI ID 1: bounded sample test image */
#define OTA_NET_TARGET    6U     /* SCSI ID 6: BlueSCSI DaynaPORT NE6.hda */
#define OTA_SCSI_TICKS    12000U
#define OTA_MAX_SECTORS   20480U /* 10 MB Roland SCSI HD boot image (supports LBA 4 and 0x15AC) */
#define OTA_SAMPLE_SECTORS 1440U /* 720 KB Roland sample fixture, LBAs 0..1439 */
#define OTA_PAYLOAD_SIZE  522U

static uint16_t ota_crc16(const uint8_t *hdr4, const uint8_t *sec512) {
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

static void ota_emit_ack(os_engine_ctx *eng, uint8_t al, uint8_t val) {
    if (!eng) return;
    uint8_t saved = eng->sysex_tx_echo;
    eng->sysex_tx_echo = 1U;
    (void)os_engine_emit_sysex_param(eng, 0x00U, al, val & 0x7FU);
    eng->sysex_tx_echo = saved;
}

/* DT1 00 18 carries the sequence and all 16 CRC bits in three 7-bit bytes. */
static void ota_emit_read_crc(os_engine_ctx *eng, uint8_t seq, uint16_t crc) {
    if (!eng || !eng->midi_tx) return;
    uint8_t msg[13] = { 0xF0U, 0x41U, 0U, 0x57U, 0x12U, 0U, 0x18U };
    msg[2] = (uint8_t)(eng->sysex_device_id & 0x7FU);
    msg[7] = (uint8_t)(seq & 0x3FU);
    msg[8] = (uint8_t)(crc & 0x7FU);
    msg[9] = (uint8_t)((crc >> 7) & 0x7FU);
    msg[10] = (uint8_t)(crc >> 14);
    msg[11] = (uint8_t)((0U - 0x18U - msg[7] - msg[8] - msg[9] - msg[10]) & 0x7FU);
    msg[12] = 0xF7U;
    for (uint8_t i = 0U; i < sizeof(msg); ++i) {
        if (eng->midi_tx(eng->midi_tx_user, msg[i]) != S760_OK) return;
    }
    eng->sysex_tx_count++;
}

/* DT1 00 1A: sequence, CRC16, then 512 disk bytes in groups of seven MIDI
 * data bytes. The first byte of each group carries their high bits. */
static void ota_emit_sector(os_engine_ctx *eng, uint8_t seq, uint16_t crc,
                            const uint8_t *sector) {
    if (!eng || !eng->midi_tx) return;
    uint8_t head[11] = { 0xF0U, 0x41U, 0U, 0x57U, 0x12U, 0U, 0x1AU,
                         0U, 0U, 0U, 0U };
    head[2] = (uint8_t)(eng->sysex_device_id & 0x7FU);
    head[7] = (uint8_t)(seq & 0x3FU);
    head[8] = (uint8_t)(crc & 0x7FU);
    head[9] = (uint8_t)((crc >> 7) & 0x7FU);
    head[10] = (uint8_t)(crc >> 14);
    uint8_t sum = 0U;
    for (unsigned i = 0U; i < sizeof(head); ++i) {
        if (i >= 5U) sum = (uint8_t)(sum + head[i]);
        if (eng->midi_tx(eng->midi_tx_user, head[i]) != S760_OK) return;
    }
    for (unsigned i = 0U; i < 512U; i += 7U) {
        uint8_t high = 0U;
        for (unsigned j = 0U; j < 7U && i + j < 512U; ++j)
            high |= (uint8_t)(((sector[i + j] >> 7) & 1U) << j);
        sum = (uint8_t)(sum + high);
        if (eng->midi_tx(eng->midi_tx_user, high) != S760_OK) return;
        for (unsigned j = 0U; j < 7U; ++j) {
            uint8_t low = (i + j < 512U) ? (uint8_t)(sector[i + j] & 0x7FU) : 0U;
            sum = (uint8_t)(sum + low);
            if (eng->midi_tx(eng->midi_tx_user, low) != S760_OK) return;
        }
    }
    if (eng->midi_tx(eng->midi_tx_user, (uint8_t)((0U - sum) & 0x7FU)) != S760_OK) return;
    if (eng->midi_tx(eng->midi_tx_user, 0xF7U) == S760_OK) eng->sysex_tx_count++;
}

void os_ota_soft_reboot(void) {
    __s760_soft_reboot();
}

int os_ota_run(os_storage_ctx *st, os_engine_ctx *eng) {
    if (!st || !st->media_open) {
        ota_emit_ack(eng, 0x16U, 0x7EU);
        return S760_NOT_READY;
    }

    uint8_t *rx = (uint8_t *)os_cd_scratch_words;
    uint8_t net_id = OTA_NET_TARGET;
    uint8_t found = 0U;

    /* Probe DaynaPORT on SCSI ID 6 (fallback scan 6..1) via 0x09 Get MAC / Stats */
    static const uint8_t cdb_mac[6] = { 0x09U, 0U, 0U, 0U, 18U, 0U };
    for (int8_t tid = (int8_t)OTA_NET_TARGET; tid >= 1; --tid) {
        unsigned got = 0U;
        memset(rx, 0, 24U);
        int e = s760_scsi_raw(st->media, 0U, (unsigned)tid, cdb_mac, 6U, rx, 18U, OTA_SCSI_TICKS, &got);
        if ((e == S760_OK || e == S760_SHORT) && got >= 6U) {
            net_id = (uint8_t)tid;
            found = 1U;
            break;
        }
    }
    if (!found) {
        ota_emit_ack(eng, 0x16U, 0x7FU);
        return S760_NO_DEVICE;
    }

    /* Enable DaynaPORT network interface: CDB 0x0E 00 00 00 00 80 */
    static const uint8_t cdb_en[6] = { 0x0EU, 0U, 0U, 0U, 0U, 0x80U };
    (void)s760_scsi_raw(st->media, 0U, net_id, cdb_en, 6U, (void *)0, 0U, OTA_SCSI_TICKS, (unsigned *)0);

    /* Signal PC that DaynaPORT OTA is ready (0x01..0x06 = detected DaynaPORT SCSI ID) */
    ota_emit_ack(eng, 0x16U, net_id);

    /* Poll DaynaPORT RX frames (CDB 0x08 00 00 05 EC C0 -> up to 1516 bytes).
     * Bounded idle budget so a broken transfer never wedges the sampler. */
    static const uint8_t cdb_rx[6] = { 0x08U, 0U, 0U, 0x05U, 0xECU, 0xC0U };
    uint32_t idle_polls = 0U;
    while (idle_polls < 15000UL) {
        idle_polls++;
        unsigned got = 0U;
        rx[0] = 0U; rx[1] = 0U;
        int e = s760_scsi_raw(st->media, 0U, net_id, cdb_rx, 6U, rx, 1516U, OTA_SCSI_TICKS, &got);
        if (e != S760_OK && e != S760_SHORT) continue;
        /* DaynaPORT RX header: [len_hi, len_lo, flags0..3] followed by raw Ethernet frame */
        uint16_t flen = (uint16_t)(((uint16_t)rx[0] << 8) | rx[1]);
        if (flen < 14U + 20U + 8U + OTA_PAYLOAD_SIZE || flen > 1510U || got < flen + 6U) continue;
        const uint8_t *eth = rx + 6U;
        if (eth[12] != 0x08U || eth[13] != 0x00U) continue;
        const uint8_t *ip = eth + 14U;
        uint8_t ihl = (uint8_t)((ip[0] & 0x0FU) * 4U);
        if ((ip[0] >> 4) != 4U || ihl < 20U || ip[9] != 17U || (ip[6] & 0x3FU) || ip[7]) continue;
        uint16_t ip_len = (uint16_t)(((uint16_t)ip[2] << 8) | ip[3]);
        if (ip_len < ihl + 8U + OTA_PAYLOAD_SIZE || ip_len > flen - 14U) continue;
        const uint8_t *udp = ip + ihl;
        uint16_t dport = (uint16_t)(((uint16_t)udp[2] << 8) | udp[3]);
        uint16_t udp_len = (uint16_t)(((uint16_t)udp[4] << 8) | udp[5]);
        if (dport != OTA_UDP_PORT || udp_len != 8U + OTA_PAYLOAD_SIZE || udp_len != ip_len - ihl) continue;

        const uint8_t *pay = udp + 8U;
        if (pay[0] != 0x53U || pay[1] != 0x37U || pay[2] != 0x36U || pay[3] != 0x30U) continue; /* "S760" */

        uint8_t cmd = pay[4];
        uint8_t seq = pay[5];
        uint16_t lba = (uint16_t)((uint16_t)pay[6] | ((uint16_t)pay[7] << 8));
        uint16_t want_crc = (uint16_t)((uint16_t)pay[8] | ((uint16_t)pay[9] << 8));
        const uint8_t *sec = pay + 10U;
        if (ota_crc16(pay + 4U, sec) != want_crc) {
            ota_emit_ack(eng, 0x17U, 0x41U);
            continue;
        }

        if (cmd == 1U || cmd == 4U || cmd == 5U || cmd == 6U || cmd == 7U) {
            uint8_t sample_cmd = (uint8_t)(cmd >= 5U);
            if (lba >= (sample_cmd ? OTA_SAMPLE_SECTORS : OTA_MAX_SECTORS)) {
                ota_emit_ack(eng, 0x17U, 0x40U);
                continue;
            }
            idle_polls = 0U;
            uint8_t write = (uint8_t)(cmd == 1U || cmd == 6U);
            if (write) memcpy(st->sector512_words, sec, 512U);
            int io = s760_scsi_block(st->media, write,
                                     sample_cmd ? OTA_SAMPLE_TARGET : OTA_BOOT_TARGET, (uint32_t)lba,
                                     st->sector512_words, 512U, 30000U);
            if (io != S760_OK) {
                ota_emit_ack(eng, 0x17U, write ? 0x42U : 0x43U);
            } else if (write) {
                ota_emit_ack(eng, 0x17U, (uint8_t)(seq & 0x3FU));
            } else if (cmd == 5U) {
                ota_emit_sector(eng, seq, ota_crc16(pay + 4U, (const uint8_t *)st->sector512_words),
                                (const uint8_t *)st->sector512_words);
            } else {
                ota_emit_read_crc(eng, seq, ota_crc16(pay + 4U, (const uint8_t *)st->sector512_words));
            }
        } else if (cmd == 2U) {
            /* Clean exit back to OS Next */
            ota_emit_ack(eng, 0x17U, 0x7DU);
            break;
        } else if (cmd == 3U) {
            /* Soft-reboot into IC15 Boot EPROM (boots updated SCSI ID 0!) */
            ota_emit_ack(eng, 0x17U, 0x7EU);
            __s760_soft_reboot();
            break;
        }
    }

    /* Disable DaynaPORT interface on exit */
    static const uint8_t cdb_dis[6] = { 0x0EU, 0U, 0U, 0U, 0U, 0x00U };
    (void)s760_scsi_raw(st->media, 0U, net_id, cdb_dis, 6U, (void *)0, 0U, OTA_SCSI_TICKS, (unsigned *)0);
    return S760_OK;
}
