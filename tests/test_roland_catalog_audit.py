import hashlib
import io
import struct
import pytest
from scripts.audit_roland_catalog import Reader, chain_digest, audit_jmd, header_facts


def fixture():
    data = bytearray(64)
    struct.pack_into("<H", data, 4, 4)
    struct.pack_into("<H", data, 8, 0xffff)
    data[16:20] = b"ABCD"
    data[24:28] = b"EFGH"
    return data


def digest(data, count=2):
    return chain_digest(Reader(io.BytesIO(data), len(data)), 2, count,
                        fat_offset=0, data_offset=16, cluster_bytes=4)


def test_noncontiguous_chain():
    assert digest(fixture()) == hashlib.sha256(b"ABCDEFGH").hexdigest()


@pytest.mark.parametrize("next_cluster,count", [(2,2),(0,2),(1,2),(0xffff,2),(4,1),(30,2)])
def test_reject_bad_chains(next_cluster,count):
    data=fixture();struct.pack_into("<H",data,4,next_cluster)
    with pytest.raises(ValueError):digest(data,count)


def test_short_reads():
    with pytest.raises(ValueError,match="short"):
        Reader(io.BytesIO(b"x"),512).read(0,512)
    with pytest.raises(ValueError):Reader(io.BytesIO(b"x"),1).read(-1,1)
    with pytest.raises(ValueError):Reader(io.BytesIO(b"x"),1).read(0,9217)


def test_banner_does_not_authorize_profile(tmp_path):
    p=tmp_path/"fake.img";b=bytearray(512);b[4:14]=b"S770 MR25A";p.write_bytes(b)
    assert header_facts(p)["signature_at_4"]
    with pytest.raises(ValueError,match="pinned identity"):audit_jmd(p,{})
    assert p.read_bytes()==b
