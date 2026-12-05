#ifndef S760_MEDIA_H
#define S760_MEDIA_H
#include <s760/bsp.h>
#ifdef __cplusplus
extern "C" {
#define S760_MEDIA_NX noexcept
#else
#define S760_MEDIA_NX
#endif
typedef uint16_t s760_media;
typedef uint16_t s760_scsi_mount;
/* Configurable browser map. directory is the expected BlueSCSI ImgDir, not
 * evidence of the device configuration. Current contract supports LUN0 only.
 * kind is standard INQUIRY type0 (HDD) or type5 (CD), not filesystem format. */
typedef struct {uint16_t target,kind;char directory[5];} s760_scsi_collection;
extern const s760_scsi_collection s760_scsi_default_collections[6];
/* Validate 1..7 unique targets0..6 and exact HDn0/CDn0 directory names.
 * Applications may supply their own map; no bus IO or device reconfiguration. */
int s760_scsi_collections_map_validate(const s760_scsi_collection *map,unsigned count) S760_MEDIA_NX;
enum s760_media_error { S760_IO=10, S760_NO_DEVICE=11, S760_READ_ONLY=12, S760_SHORT=13 };
/* Exclusive ownership of FDC, SPC, IC4 DMA and wave host cursor. Foreground
 * only. Geometry is explicit: 80 cylinders, two heads, 9 or 18 sectors.
 * wave_words is the installed memory extent (maximum 0x1000000 words). */
int s760_media_open(unsigned sectors_per_track,uint32_t wave_words,s760_media *out) S760_MEDIA_NX;
int s760_media_close(s760_media handle) S760_MEDIA_NX;
int s760_media_reset(s760_media handle) S760_MEDIA_NX;
/* One 512-byte FDD sector or one 512/2048-byte SCSI block. Buffers must fit in
 * one fixed-near data window, be word aligned and remain exclusively owned
 * until return. ticks is 1..32767 per handshake. No implicit retry of writes. */
int s760_floppy_block(s760_media handle,unsigned write,unsigned lba,void *buffer,unsigned ticks) S760_MEDIA_NX;
int s760_scsi_block(s760_media handle,unsigned write,unsigned target,uint32_t lba,void *buffer,unsigned block_bytes,unsigned ticks) S760_MEDIA_NX;
/* Read-only standard INQUIRY (36 bytes), then READ CAPACITY(10) (8 bytes).
 * Raw bytes retain SCSI big-endian fields. Caller owns aligned near buffers.
 * No formatting, media selection, writes or implicit command retries. */
int s760_scsi_info(s760_media handle,unsigned target,void *inquiry36,void *capacity8,unsigned ticks) S760_MEDIA_NX;
/* Read-only BlueSCSI configured-collection contract probe. Does not select an
 * image. S760_OK requires Toolbox API 0, private capability 0x08 and S7CD
 * contract 1.0; stock/unknown responses return UNSUPPORTED. Transport failures
 * retain their ordinary error. Success does not establish configured folders,
 * mounted-image identity or readiness; those require separate operations. */
int s760_scsi_collections_probe(s760_media handle,unsigned target,unsigned ticks) S760_MEDIA_NX;
/* Read-only complete collection snapshot after exact contract negotiation.
 * Caller supplies 1..100 aligned 40-byte rows (up to 4000 near bytes).
 * Row: index byte, file flag (1), 33-byte terminated display name, 5-byte
 * big-endian size. Names may be truncated: do not use them as unique identity.
 * Count is zero on every error; buffer may contain partial/unvalidated bytes.
 * CAPACITY means no listing was fetched. Empty collections succeed with zero.
 * Snapshot indices expire when the device directory changes; this API does not
 * create a mounted-media handle or authorize writes to the selected image. */
int s760_scsi_collections_list(s760_media handle,unsigned target,void *entries,unsigned entry_capacity,unsigned *count,unsigned ticks) S760_MEDIA_NX;
/* Decode one row from a successful listing without bus IO. size_bytes is
 * (size_high * 2^32) + size_low; never truncate large images to 32 bits.
 * name is display-only, may be truncated and is not a path or unique identity.
 * All buffers must be aligned near memory. count is 1..100; position < count.
 * INVALID arguments or IO malformed row leave output unchanged. No mount token
 * is created. Render names as plain text; do not execute/interpret their bytes. */
typedef struct {uint16_t index,size_high;uint32_t size_low;char name[33];} s760_scsi_image_entry;
int s760_scsi_collection_entry(const void *rows,unsigned count,unsigned position,s760_scsi_image_entry *out) S760_MEDIA_NX;
/* Caller-owned browser, no heap. Fields are private implementation state:
 * do not modify them. State, rows and outputs must be disjoint aligned near
 * storage, retained for the browser lifetime. Foreground, exclusive caller use.
 * refresh discards prior browser state even on error. Selection failure clears
 * the snapshot: refresh before retry. Device directory edits require refresh;
 * names do not provide identity. Media reset/close invalidate browser state.
 * collection.kind is expected class; selection verifies actual INQUIRY type.
 * This browses image files, not the Roland filesystem inside them. */
typedef struct {
 s760_scsi_collection collection;
 s760_media media; s760_scsi_mount mount;
 void *rows; unsigned count; uint32_t epoch; unsigned ready;
} s760_scsi_browser;
int s760_scsi_browser_refresh(s760_scsi_browser *browser,s760_media media,const s760_scsi_collection *collection,void *rows,unsigned capacity,unsigned ticks) S760_MEDIA_NX;
int s760_scsi_browser_entry(const s760_scsi_browser *browser,unsigned position,s760_scsi_image_entry *out) S760_MEDIA_NX;
int s760_scsi_browser_select(s760_scsi_browser *browser,unsigned position,unsigned ticks) S760_MEDIA_NX;
int s760_scsi_browser_block(s760_scsi_browser *browser,unsigned write,uint32_t lba,void *buffer,unsigned bytes,unsigned ticks) S760_MEDIA_NX;
/* Read a 512-byte logical sector on the selected HDD/CD. CD sector N maps
 * to transport block N/4, quarter N%4. No cache, writes or implicit retries.
 * Caller owns disjoint aligned near out[512] and scratch[2048], also disjoint
 * from browser state/rows. Output is unchanged on error; scratch may change.
 * Mount bounds and stale-handle checks remain enforced for every read.
 * Sector index is uint32_t (2 TiB logical address range); this is not format
 * detection, filesystem parsing or permission to treat arbitrary bytes as PCM. */
int s760_scsi_browser_sector512(s760_scsi_browser *browser,uint32_t sector,void *out,void *scratch,unsigned ticks) S760_MEDIA_NX;
/* Select a current snapshot index on target0..6, LUN0. kind is INQUIRY type
 * 0 (512-byte HDD) or 5 (2048-byte read-only CD). Owns the bus for negotiation,
 * selection, at most8 TUR/sense pairs and fresh INQUIRY/capacity. ticks bounds
 * each handshake. Output0 on failure. No selection/write retries or rollback:
 * a failed attempt invalidates that target's old token; select again to recover.
 * Reset/close/bus-reset invalidate tokens; exhaustion returns CAPACITY rather
 * than reusing a token. Keep collection contents stable while browsing/selecting.
 * External eject/reconfiguration is not tracked without device notification;
 * reset/reselect before further IO after any such action. */
int s760_scsi_collections_select(s760_media handle,unsigned target,unsigned index,unsigned kind,s760_scsi_mount *out,unsigned ticks) S760_MEDIA_NX;
/* Use this API for catalog-owned blocks. Stale tokens fail before IO; bounds,
 * block size and CD write protection are enforced. Transfer errors invalidate
 * the token, including uncertain writes. Raw s760_scsi_block writes invalidate
 * the target's token and bypass this catalog contract. No implicit retry. */
int s760_scsi_mounted_block(s760_media handle,s760_scsi_mount mount,unsigned write,uint32_t lba,void *buffer,unsigned block_bytes,unsigned ticks) S760_MEDIA_NX;
/* RAM <-> sample RAM, even byte count 2..2048; word-addressed sample memory.
 * Default word PIO owns lazy initialization and restores the host memory gate
 * on every return, including timeout. BUSY during playback/capture. ticks is
 * 1..32767 per word; an error may leave a partial transfer. No implicit retry.
 * Only the small overlay scratch range has physical qualification so far;
 * supplying wave_words does not detect or qualify installed capacity. */
int s760_wave_transfer(s760_media handle,unsigned to_wave,uint32_t word_address,void *buffer,unsigned bytes,unsigned ticks) S760_MEDIA_NX;
/* Explicit experimental override: legacy IC4 BC/A7 DMA, native-model evidence
 * only. Does not supply the qualified PIO initialization/gate contract. */
int s760_wave_transfer_dma_experimental(s760_media handle,unsigned to_wave,uint32_t word_address,void *buffer,unsigned bytes,unsigned ticks) S760_MEDIA_NX;
/* Exclusive stereo slots4/20, 44.1kHz PCM16, planar wave buffers. Playback
 * loops [start,start+frames); capture writes exactly frames samples per side.
 * Wave transfers are BUSY while either operation is active. stop is idempotent.
 * wait stops on timeout and reports the completed frame count. Capture starts
 * must be nonzero (the recording lower boundary names the preceding word).
 * SDK owns initialization, clock/latch, recording controls and transactions;
 * wait/stop/reset/close restore the previous clock and the generic wave profile.
 * Bounds/completion qualified on hardware at256 frames (BND2); analog content
 * and other extents/configurations retain separate qualification gates. */
int s760_audio_play(s760_media handle,uint32_t left,uint32_t right,unsigned frames) S760_MEDIA_NX;
int s760_audio_capture(s760_media handle,uint32_t left,uint32_t right,unsigned frames) S760_MEDIA_NX;
/* Simultaneous profile: playback slots5/21, capture slots4/20, 44.1kHz.
 * All four planar ranges must be disjoint and within the declared wave extent.
 * Owns the complete engine; other audio/wave calls return BUSY while active.
 * wait/stop/reset/close stop BOTH directions and restore prior clock-select bits.
 * Native profile only until separately physically qualified; no direct monitor
 * feedback route, effects or individual-output routing is offered here. */
int s760_audio_duplex(s760_media handle,uint32_t play_left,uint32_t play_right,unsigned play_frames,uint32_t record_left,uint32_t record_right,unsigned record_frames) S760_MEDIA_NX;
int s760_audio_wait(s760_media handle,unsigned ticks,unsigned *captured_frames) S760_MEDIA_NX;
int s760_audio_stop(s760_media handle) S760_MEDIA_NX;
#undef S760_MEDIA_NX
#ifdef __cplusplus
}
#endif
#endif
