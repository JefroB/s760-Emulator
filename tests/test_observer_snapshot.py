import pytest
from tests import observer_snapshot as snapshot


def test_snapshot_retries_truncated_frames_without_changing_values(tmp_path, monkeypatch):
    source=tmp_path/'live.json';destination=tmp_path/'captured.json'
    source.write_bytes(b'')
    frames=iter([b'{"error":', b'{ "error": 35, "message": "SCSI E23" }'])
    monkeypatch.setattr(snapshot.time,'sleep',lambda _:source.write_bytes(next(frames)))
    snapshot.capture_json(source,destination)
    assert destination.read_bytes()==b'{ "error": 35, "message": "SCSI E23" }'


def test_snapshot_timeout_cannot_publish_an_empty_frame(tmp_path):
    source=tmp_path/'live.json';destination=tmp_path/'captured.json'
    source.write_bytes(b'')
    with pytest.raises(TimeoutError):snapshot.capture_json(source,destination,timeout=0)
    assert not destination.exists()


def test_snapshot_preserves_previous_capture(tmp_path):
    source=tmp_path/'live.json';destination=tmp_path/'captured.json'
    source.write_bytes(b'{"error":99}');destination.write_bytes(b'previous capture')
    with pytest.raises(FileExistsError):snapshot.capture_json(source,destination)
    assert destination.read_bytes()==b'previous capture'
