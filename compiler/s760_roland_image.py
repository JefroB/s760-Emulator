"""Packaged host Roland S-760/S-770 image inspector, masterer, and editor (Task 26.4.2).

Uses Python standard library only so it runs inside an isolated installed SDK.
Distinguishes host image mastering (writing to a new output file) from read-only
optical targets, and preserves untouched objects, unknown fields, and source bytes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import wave

SECTOR_BYTES = 512
CLUSTER_SECTORS = 18
CLUSTER_BYTES = SECTOR_BYTES * CLUSTER_SECTORS  # 9216

ROLAND_MAGIC = b"S770 MR25A\x00"
RATE_TABLE = (48000, 44100, 24000, 22050, 30000, 15000, 32000, 16000)

# SCSI HDD / CD-ROM region sectors (512-byte logical sectors)
SCSI_FAT_SEC = 0x0404
SCSI_VOL_DIR_SEC = 0x0504
SCSI_PERF_DIR_SEC = 0x050C
SCSI_PATCH_DIR_SEC = 0x052C
SCSI_PARTIAL_DIR_SEC = 0x056C
SCSI_SAMPLE_DIR_SEC = 0x066C
SCSI_SAMPLE_PARAM_SEC = 0x12AC
SCSI_PCM_POOL_SEC = 0x15AC

# Floppy region sectors
FLOPPY_SAMPLE_CAT_SEC = 23
FLOPPY_SAMPLE_PARAM_SEC = 199
FLOPPY_PCM_POOL_SEC = 252


class RolandFormatError(ValueError):
    """Raised on invalid, unsupported, or corrupt Roland media."""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def _detect_header(sec0: bytes, file_size: int) -> dict:
    if len(sec0) < SECTOR_BYTES:
        raise RolandFormatError("truncated sector 0")
    if sec0[0:10] == b"S770 MR25A":
        raise RolandFormatError("synthetic offset-0 header rejected (genuine Roland header is at offset 4)")
    if sec0[4:15] != ROLAND_MAGIC:
        raise RolandFormatError("missing genuine 'S770 MR25A\\0' signature at offset 4")

    media_code = sec0[15]
    if media_code == ord("P"):
        raise RolandFormatError("S-760 System Disk ('P') is not a sample library volume")

    total_file_sectors = file_size // SECTOR_BYTES
    if media_code in (ord("2"), ord("3")):
        media_kind = "floppy_hd" if media_code == ord("2") else "floppy_dd"
        expected_secs = 2880 if media_code == ord("2") else 1440
        if total_file_sectors < expected_secs:
            raise RolandFormatError(f"truncated floppy image: {total_file_sectors} < {expected_secs} sectors")
        vols, perfs, patches, partials, samples, used_clusters = struct.unpack_from("<6H", sec0, 0x106)
        label = sec0[0x100:0x106].decode("ascii", errors="replace").rstrip(" \x00")
        return {
            "media_kind": media_kind,
            "media_code": media_code,
            "label": label,
            "total_sectors": expected_secs,
            "volumes": vols,
            "performances": perfs,
            "patches": patches,
            "partials": partials,
            "samples": samples,
            "used_clusters": used_clusters,
        }
    if media_code == 0x00:
        label = sec0[0x100:0x110].decode("ascii", errors="replace").rstrip(" \x00")
        declared_secs = struct.unpack_from("<I", sec0, 0x110)[0]
        if declared_secs < SCSI_PCM_POOL_SEC or declared_secs > total_file_sectors:
            raise RolandFormatError(
                f"invalid SCSI sector count {declared_secs} (file has {total_file_sectors} sectors)"
            )
        vols, perfs, patches, partials, samples = struct.unpack_from("<5H", sec0, 0x114)
        if vols > 128 or perfs > 512 or patches > 1024 or partials > 4096 or samples > 8192:
            raise RolandFormatError("header object counts exceed Roland S-760 limits")
        return {
            "media_kind": "scsi",
            "media_code": 0,
            "label": label,
            "total_sectors": declared_secs,
            "volumes": vols,
            "performances": perfs,
            "patches": patches,
            "partials": partials,
            "samples": samples,
        }
    raise RolandFormatError(f"unsupported Roland media class byte 0x{media_code:02X}")


def _parse_sample_param(rec: bytes, index: int, first_cluster: int, cluster_count: int) -> dict:
    name = rec[0:16].decode("ascii", errors="replace").rstrip(" \x00")
    pts = struct.unpack_from("<5I", rec, 0x10)
    loop_mode = rec[0x24]
    rate_code = rec[0x2C]
    root_key = rec[0x2D]
    return {
        "index": index,
        "name": name,
        "start_frame": pts[0] >> 8,
        "loop_start_frame": pts[1] >> 8,
        "loop_end_frame": pts[2] >> 8,
        "release_start_frame": pts[3] >> 8,
        "release_end_frame": pts[4] >> 8,
        "loop_mode": loop_mode,
        "first_cluster": first_cluster,
        "cluster_count": cluster_count,
        "rate_code": rate_code,
        "sample_rate_hz": RATE_TABLE[rate_code] if rate_code < len(RATE_TABLE) else 0,
        "root_key": root_key,
    }


def _read_scsi_chain(f, first_cluster: int, cluster_count: int, max_clusters: int) -> list[int]:
    if cluster_count == 0:
        return []
    chain: list[int] = []
    seen: set[int] = set()
    cur = first_cluster
    for _ in range(cluster_count):
        if cur < 2 or cur >= 0xFFF6 or (cur - 2) >= max_clusters:
            raise RolandFormatError(f"FAT cluster {cur} out of bounds (max {max_clusters + 1})")
        if cur in seen:
            raise RolandFormatError(f"FAT cycle detected at cluster {cur}")
        seen.add(cur)
        chain.append(cur)
        f.seek(SCSI_FAT_SEC * SECTOR_BYTES + cur * 2)
        cur = struct.unpack("<H", f.read(2))[0]
    if cur < 0xFFF6:
        raise RolandFormatError(f"FAT chain not terminated after {cluster_count} clusters (next=0x{cur:04X})")
    return chain


def inspect_image(path: Path) -> dict:
    """Read-only inspection of a genuine Roland floppy, HDD, or CD-ROM ISO image."""
    path = Path(path)
    size = path.stat().st_size
    with path.open("rb") as f:
        sec0 = f.read(SECTOR_BYTES)
        hdr = _detect_header(sec0, size)
        samples = []
        if hdr["media_kind"] == "scsi":
            max_clusters = (hdr["total_sectors"] - SCSI_PCM_POOL_SEC) // CLUSTER_SECTORS
            for idx in range(hdr["samples"]):
                f.seek(SCSI_SAMPLE_DIR_SEC * SECTOR_BYTES + idx * 32)
                dent = f.read(32)
                if len(dent) < 32:
                    raise RolandFormatError("truncated sample directory")
                first_c, count_c = struct.unpack_from("<HH", dent, 28)
                _read_scsi_chain(f, first_c, count_c, max_clusters)
                psec = SCSI_SAMPLE_PARAM_SEC + (idx // 10)
                poff = (idx % 10) * 48
                f.seek(psec * SECTOR_BYTES + poff)
                rec = f.read(48)
                samples.append(_parse_sample_param(rec, idx, first_c, count_c))
        else:
            for idx in range(hdr["samples"]):
                psec = FLOPPY_SAMPLE_PARAM_SEC + (idx // 10)
                poff = (idx % 10) * 48
                f.seek(psec * SECTOR_BYTES + poff)
                rec = f.read(48)
                first_c, count_c = struct.unpack_from("<HH", rec, 0x28)
                samples.append(_parse_sample_param(rec, idx, first_c, count_c))
    hdr["sample_list"] = samples
    return hdr


def read_sample_pcm(path: Path, index: int) -> bytes:
    """Validate allocation chain and return exact allocated PCM bytes for sample index."""
    path = Path(path)
    size = path.stat().st_size
    with path.open("rb") as f:
        hdr = _detect_header(f.read(SECTOR_BYTES), size)
        if index < 0 or index >= hdr["samples"]:
            raise RolandFormatError(f"sample index {index} out of range (0..{hdr['samples'] - 1})")
        if hdr["media_kind"] == "scsi":
            max_clusters = (hdr["total_sectors"] - SCSI_PCM_POOL_SEC) // CLUSTER_SECTORS
            f.seek(SCSI_SAMPLE_DIR_SEC * SECTOR_BYTES + index * 32)
            first_c, count_c = struct.unpack_from("<HH", f.read(32), 28)
            chain = _read_scsi_chain(f, first_c, count_c, max_clusters)
            chunks = []
            for c in chain:
                f.seek((SCSI_PCM_POOL_SEC + (c - 2) * CLUSTER_SECTORS) * SECTOR_BYTES)
                chunks.append(f.read(CLUSTER_BYTES))
            return b"".join(chunks)
        psec = FLOPPY_SAMPLE_PARAM_SEC + (index // 10)
        poff = (index % 10) * 48
        f.seek(psec * SECTOR_BYTES + poff)
        first_c, count_c = struct.unpack_from("<HH", f.read(48), 0x28)
        f.seek((FLOPPY_PCM_POOL_SEC + first_c * CLUSTER_SECTORS) * SECTOR_BYTES)
        return f.read(count_c * CLUSTER_BYTES)


def create_scsi_image(output: Path, label: str = "S760 LIB", total_sectors: int = 8192, force: bool = False) -> dict:
    """Create a blank, genuine Roland S-760/S-770 SCSI HDD/ISO sample library image."""
    output = Path(output)
    if output.exists() and not force:
        raise FileExistsError(output)
    if total_sectors < SCSI_PCM_POOL_SEC + CLUSTER_SECTORS:
        raise RolandFormatError("total_sectors too small for Roland SCSI pool")

    buf = bytearray(total_sectors * SECTOR_BYTES)
    buf[4:15] = ROLAND_MAGIC
    buf[15] = 0x00
    lbl = label.encode("ascii", errors="replace")[:16].ljust(16, b" ")
    buf[0x100:0x110] = lbl
    struct.pack_into("<I", buf, 0x110, total_sectors)
    # Volumes=0, Performances=0, Patches=0, Partials=0, Samples=0
    struct.pack_into("<5H", buf, 0x114, 0, 0, 0, 0, 0)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(buf)
    return inspect_image(output)


def edit_image_add_sample(
    source: Path,
    output: Path,
    name: str,
    pcm_bytes: bytes,
    *,
    index: int | None = None,
    rate_code: int = 1,
    root_key: int = 60,
    loop_mode: int = 2,
    start_frame: int = 0,
    loop_start: int = 0,
    loop_end: int | None = None,
    read_only_target: bool = False,
    force: bool = False,
) -> dict:
    """Master a new Roland image copy with an added or replaced sample.

    Explicitly rejects read-only optical targets without mutating any file, and
    never modifies `source` in-place (source != output required).
    """
    if read_only_target:
        raise PermissionError("read-only optical target cannot be written")
    source = Path(source).resolve()
    output = Path(output).resolve()
    if source == output:
        raise ValueError("output must be a distinct copy; original source media is never mutated in-place")
    if output.exists() and not force:
        raise FileExistsError(output)
    if not pcm_bytes or (len(pcm_bytes) % 2) != 0:
        raise RolandFormatError("PCM payload must be non-empty 16-bit little-endian frames")
    if rate_code < 0 or rate_code >= len(RATE_TABLE) or not (0 <= root_key <= 127):
        raise RolandFormatError("invalid rate_code or root_key")

    hdr = inspect_image(source)
    frame_count = len(pcm_bytes) // 2
    if loop_end is None:
        loop_end = frame_count - 1
    clusters_needed = (len(pcm_bytes) + CLUSTER_BYTES - 1) // CLUSTER_BYTES
    padded_pcm = pcm_bytes.ljust(clusters_needed * CLUSTER_BYTES, b"\x00")
    name16 = name.encode("ascii", errors="replace")[:16].ljust(16, b" ")

    data = bytearray(source.read_bytes())

    if hdr["media_kind"] == "scsi":
        sample_count = hdr["samples"]
        target_idx = sample_count if index is None else index
        if target_idx < 0 or target_idx > sample_count or target_idx >= 8192:
            raise RolandFormatError(f"invalid target sample index {target_idx}")
        max_clusters = (hdr["total_sectors"] - SCSI_PCM_POOL_SEC) // CLUSTER_SECTORS

        # Collect old clusters if replacing an existing sample
        old_clusters: list[int] = []
        if target_idx < sample_count:
            with source.open("rb") as f:
                f.seek(SCSI_SAMPLE_DIR_SEC * SECTOR_BYTES + target_idx * 32)
                oc, on = struct.unpack_from("<HH", f.read(32), 28)
                old_clusters = _read_scsi_chain(f, oc, on, max_clusters)

        # Find free clusters in FAT (0x0000 = free, cluster >= 2)
        fat_base = SCSI_FAT_SEC * SECTOR_BYTES
        free_clusters: list[int] = []
        for c in range(2, min(max_clusters + 2, 0xFFF6)):
            val = struct.unpack_from("<H", data, fat_base + c * 2)[0]
            if val == 0:
                free_clusters.append(c)
                if len(free_clusters) == clusters_needed:
                    break
        if len(free_clusters) < clusters_needed:
            raise RolandFormatError("disk full: insufficient free clusters in Roland SCSI FAT")

        # 1. Write PCM clusters
        for i, c in enumerate(free_clusters):
            off = (SCSI_PCM_POOL_SEC + (c - 2) * CLUSTER_SECTORS) * SECTOR_BYTES
            data[off : off + CLUSTER_BYTES] = padded_pcm[i * CLUSTER_BYTES : (i + 1) * CLUSTER_BYTES]

        # 2. Write new FAT chain
        for i, c in enumerate(free_clusters):
            nxt = free_clusters[i + 1] if (i + 1) < len(free_clusters) else 0xFFFF
            struct.pack_into("<H", data, fat_base + c * 2, nxt)

        # 3. Write 48-byte sample parameter record (preserving untouched bytes when replacing)
        poff = (SCSI_SAMPLE_PARAM_SEC + (target_idx // 10)) * SECTOR_BYTES + (target_idx % 10) * 48
        rec = bytearray(data[poff : poff + 48]) if target_idx < sample_count else bytearray(48)
        rec[0:16] = name16
        struct.pack_into(
            "<5I", rec, 0x10,
            start_frame << 8, loop_start << 8, loop_end << 8, loop_end << 8, loop_end << 8,
        )
        rec[0x24] = loop_mode
        struct.pack_into("<HH", rec, 0x28, 0, clusters_needed)
        rec[0x2C] = rate_code
        rec[0x2D] = root_key
        data[poff : poff + 48] = rec

        # 4. Write 32-byte sample directory entry
        doff = SCSI_SAMPLE_DIR_SEC * SECTOR_BYTES + target_idx * 32
        dent = bytearray(data[doff : doff + 32]) if target_idx < sample_count else bytearray(32)
        dent[0:16] = name16
        dent[16] = 0x44
        struct.pack_into("<HH", dent, 28, free_clusters[0], clusters_needed)
        data[doff : doff + 32] = dent

        # 5. Update header count and reclaim old clusters
        if target_idx == sample_count:
            struct.pack_into("<H", data, 0x11C, sample_count + 1)
        for c in old_clusters:
            struct.pack_into("<H", data, fat_base + c * 2, 0)
    else:
        # Floppy in-place sample replace preserving all other samples and unknown bytes
        if index is None or index < 0 or index >= hdr["samples"]:
            raise RolandFormatError("floppy edit requires an existing sample index to replace in-place")
        poff = (FLOPPY_SAMPLE_PARAM_SEC + (index // 10)) * SECTOR_BYTES + (index % 10) * 48
        rec = bytearray(data[poff : poff + 48])
        first_c, avail_c = struct.unpack_from("<HH", rec, 0x28)
        if clusters_needed > avail_c:
            raise RolandFormatError(f"floppy replace exceeds allocated clusters ({clusters_needed} > {avail_c})")
        pcm_off = (FLOPPY_PCM_POOL_SEC + first_c * CLUSTER_SECTORS) * SECTOR_BYTES
        data[pcm_off : pcm_off + clusters_needed * CLUSTER_BYTES] = padded_pcm
        rec[0:16] = name16
        struct.pack_into(
            "<5I", rec, 0x10,
            start_frame << 8, loop_start << 8, loop_end << 8, loop_end << 8, loop_end << 8,
        )
        rec[0x24] = loop_mode
        rec[0x2C] = rate_code
        rec[0x2D] = root_key
        data[poff : poff + 48] = rec
        # Update 16-byte sample catalog name
        coff = FLOPPY_SAMPLE_CAT_SEC * SECTOR_BYTES + index * 16
        data[coff : coff + 16] = name16

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    return inspect_image(output)


def edit_image_delete_sample(
    source: Path,
    output: Path,
    index: int,
    *,
    read_only_target: bool = False,
    force: bool = False,
) -> dict:
    """Delete a sample from a Roland SCSI HDD/ISO image copy and reclaim its FAT clusters."""
    if read_only_target:
        raise PermissionError("read-only optical target cannot be written")
    source = Path(source).resolve()
    output = Path(output).resolve()
    if source == output:
        raise ValueError("output must be a distinct copy; original source media is never mutated in-place")
    if output.exists() and not force:
        raise FileExistsError(output)

    hdr = inspect_image(source)
    if hdr["media_kind"] != "scsi":
        raise RolandFormatError("sample deletion with FAT reclamation applies to SCSI HDD/ISO images")
    sample_count = hdr["samples"]
    if index < 0 or index >= sample_count:
        raise RolandFormatError(f"sample index {index} out of range")

    max_clusters = (hdr["total_sectors"] - SCSI_PCM_POOL_SEC) // CLUSTER_SECTORS
    with source.open("rb") as f:
        f.seek(SCSI_SAMPLE_DIR_SEC * SECTOR_BYTES + index * 32)
        first_c, count_c = struct.unpack_from("<HH", f.read(32), 28)
        old_clusters = _read_scsi_chain(f, first_c, count_c, max_clusters)

    data = bytearray(source.read_bytes())
    fat_base = SCSI_FAT_SEC * SECTOR_BYTES
    for c in old_clusters:
        struct.pack_into("<H", data, fat_base + c * 2, 0)

    # Zero deleted directory entry's cluster link & name (preserving all other indices)
    doff = SCSI_SAMPLE_DIR_SEC * SECTOR_BYTES + index * 32
    data[doff : doff + 32] = b"\x00" * 32
    if index == sample_count - 1:
        struct.pack_into("<H", data, 0x11C, sample_count - 1)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    return inspect_image(output)


def _load_wav_mono16(wav_path: Path) -> tuple[bytes, int]:
    with wave.open(str(wav_path), "rb") as w:
        if w.getsampwidth() != 2 or w.getnchannels() != 1:
            raise RolandFormatError("WAV input must be 16-bit mono PCM")
        sr = w.getframerate()
        pcm = w.readframes(w.getnframes())
    rate_code = RATE_TABLE.index(sr) if sr in RATE_TABLE else 1
    return pcm, rate_code


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_insp = sub.add_parser("inspect", help="Inspect a Roland floppy, HDD, or CD-ROM ISO image")
    p_insp.add_argument("image", type=Path)

    p_new = sub.add_parser("create", help="Create a new blank Roland SCSI HDD/ISO library image")
    p_new.add_argument("output", type=Path)
    p_new.add_argument("--label", default="S760 LIB")
    p_new.add_argument("--sectors", type=int, default=8192)
    p_new.add_argument("--force", action="store_true")

    p_add = sub.add_parser("add-sample", help="Master a copy with an added/replaced sample")
    p_add.add_argument("source", type=Path)
    p_add.add_argument("output", type=Path)
    p_add.add_argument("--name", required=True)
    p_add.add_argument("--wav", type=Path)
    p_add.add_argument("--raw-pcm", type=Path)
    p_add.add_argument("--index", type=int, default=None)
    p_add.add_argument("--rate-code", type=int, default=None)
    p_add.add_argument("--root-key", type=int, default=60)
    p_add.add_argument("--loop-mode", type=int, default=2)
    p_add.add_argument("--read-only-target", action="store_true")
    p_add.add_argument("--force", action="store_true")

    p_del = sub.add_parser("delete-sample", help="Delete a sample and reclaim FAT clusters in a copy")
    p_del.add_argument("source", type=Path)
    p_del.add_argument("output", type=Path)
    p_del.add_argument("--index", type=int, required=True)
    p_del.add_argument("--read-only-target", action="store_true")
    p_del.add_argument("--force", action="store_true")

    args = parser.parse_args(argv)
    if args.cmd == "inspect":
        print(json.dumps(inspect_image(args.image), indent=2))
    elif args.cmd == "create":
        print(json.dumps(create_scsi_image(args.output, args.label, args.sectors, args.force), indent=2))
    elif args.cmd == "add-sample":
        if bool(args.wav) == bool(args.raw_pcm):
            parser.error("specify exactly one of --wav or --raw-pcm")
        if args.wav:
            pcm, rc = _load_wav_mono16(args.wav)
            rate_code = rc if args.rate_code is None else args.rate_code
        else:
            pcm = args.raw_pcm.read_bytes()
            rate_code = 1 if args.rate_code is None else args.rate_code
        res = edit_image_add_sample(
            args.source, args.output, args.name, pcm,
            index=args.index, rate_code=rate_code, root_key=args.root_key,
            loop_mode=args.loop_mode, read_only_target=args.read_only_target, force=args.force,
        )
        print(json.dumps(res, indent=2))
    elif args.cmd == "delete-sample":
        res = edit_image_delete_sample(
            args.source, args.output, args.index,
            read_only_target=args.read_only_target, force=args.force,
        )
        print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
