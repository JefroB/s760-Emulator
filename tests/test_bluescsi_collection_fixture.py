import pytest
from scripts.bluescsi_collection_fixture import create,verify

def test_fixture_and_preservation(tmp_path):
    root=tmp_path/'fixture';m=create(root)
    assert verify(root)=={'images_verified':12,'image_bytes':12582912}
    assert len(m['files'])==12
    assert (root/'HD10/A.img').read_bytes()[:4]==bytes([19,20,21,22])
    assert (root/'CD60/B.img').read_bytes()[:4]==bytes([185,186,187,188])
    with pytest.raises(FileExistsError):create(root)
    p=root/'CD20/B.img'
    with p.open('r+b') as f:f.seek(4096);f.write(b'BAD')
    with pytest.raises(ValueError,match='image changed'):verify(root)

def test_config_tampering(tmp_path):
    root=tmp_path/'fixture';create(root)
    (root/'bluescsi.ini').write_text('[SCSI]')
    with pytest.raises(ValueError,match='configuration changed'):verify(root)
