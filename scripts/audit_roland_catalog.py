"""Read-only Task 26 format audit. Explicit pinned CD profile, not autodetection."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

JMD_SHA = "1e3e25be27366d9499927417cf9a8194cc66269bca263466ce576e26b8291618"

class Reader:
    """Bound every read; never materialize the whole disk or sample allocation."""
    def __init__(self, stream, size):
        self.stream, self.size = stream, size
    def read(self, offset, count):
        if offset < 0 or count < 0 or count > 9216 or offset > self.size - count:
            raise ValueError("read outside bounded image")
        self.stream.seek(offset)
        data = self.stream.read(count)
        if len(data) != count:
            raise ValueError("short image read")
        return data

def chain_digest(reader, first, count, *, fat_offset, data_offset, cluster_bytes=9216):
    if not 1 <= count <= 0xfff4 or not 1 <= cluster_bytes <= 9216:
        raise ValueError("invalid allocation extent")
    cluster, seen, digest = first, set(), hashlib.sha256()
    for _ in range(count):
        if not 2 <= cluster < 0xfff6 or cluster in seen:
            raise ValueError("invalid or cyclic allocation chain")
        seen.add(cluster)
        digest.update(reader.read(data_offset + (cluster - 2) * cluster_bytes, cluster_bytes))
        cluster = struct.unpack("<H", reader.read(fat_offset + cluster * 2, 2))[0]
    if cluster < 0xfff6:
        raise ValueError("chain exceeds declared allocation")
    return digest.hexdigest()

def header_facts(path):
    with path.open("rb") as stream:
        b = Reader(stream, path.stat().st_size).read(0, 512)
    return {"bytes": path.stat().st_size,
            "signature_at_4": b[4:14] == b"S770 MR25A",
            "signature_at_0": b[:10] == b"S770 MR25A",
            "header_100_12f_hex": b[0x100:0x130].hex(),
            "classification": "unqualified; signature alone does not select a layout"}

def audit_jmd(path, reference):
    with path.open("rb") as stream:
        identity = hashlib.file_digest(stream, "sha256").hexdigest()
        if identity != JMD_SHA:
            raise ValueError("unknown image: explicit JMD profile requires pinned identity")
        r = Reader(stream, path.stat().st_size)
        header = r.read(0, 512)
        if header[4:14] != b"S770 MR25A":
            raise ValueError("unexpected header")
        count = struct.unpack_from("<H", header, 0x11c)[0]
        if count > 8192:
            raise ValueError("sample directory exceeds profile bound")
        rows = []
        for index in range(count):
            e = r.read(1644 * 512 + index * 32, 32)
            if not e[:16].startswith(b"K4 :"):
                continue
            if e[16] != 0x44:
                raise ValueError("unexpected sample directory type")
            first, length = struct.unpack_from("<HH", e, 28)
            rows.append({"index": index, "name": e[:16].decode("ascii").rstrip(),
                         "bytes": length * 9216,
                         "sha256": chain_digest(r, first, length, fat_offset=1028*512, data_offset=5548*512)})
    expected = [{k: row[k] for k in ("index", "name", "bytes", "sha256")}
                for row in reference["native_result"]["samples"]]
    if rows != expected or len(rows) != 79:
        raise ValueError("catalog/payload differs from original-OS allocation evidence")
    return {"profile": "pinned JMD K4 allocation subset", "source_sha256": identity,
            "samples": len(rows), "allocation_bytes": sum(row["bytes"] for row in rows),
            "original_os_allocation_hashes_match": True,
            "limits": "No general detection, object graph, sample metadata, writes or target SDK parser"}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jmd", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--compare-header", type=Path, action="append", default=[])
    args = p.parse_args()
    report = audit_jmd(args.jmd, json.loads(args.reference.read_text(encoding="utf-8")))
    report["headers"] = {str(path): header_facts(path) for path in [args.jmd] + args.compare_header}
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
