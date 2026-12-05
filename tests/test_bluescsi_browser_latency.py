"""Firmware acceptance with explicitly synthetic target delays and real UI input."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope='module')
def latency_candidate(tmp_path_factory):
    for source in ('S760224.IMG', 'roms/BOOT/Roland_S-760_v1.11.BIN',
                   'mame-source/mames760.exe'):
        if not (ROOT/source).is_file():
            pytest.skip('Local user firmware/native emulator required')
    pytest.importorskip('pypcode')
    output = tmp_path_factory.mktemp('latency-build')/'candidate'
    result = subprocess.run([sys.executable, str(ROOT/'patches/gb6-scsi/build.py'),
                             '--out-dir', str(output)], cwd=ROOT,
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout+result.stderr
    assert hashlib.sha256((output/'S760224-BS-IM1.IMG').read_bytes()).hexdigest() == (
        'f21ddc2c0e2de16d445b699eb3cc946953ae45e7c56c687b3ce67415f9c41b36')
    return output


@pytest.mark.parametrize('delay,mount', [(0,False), (.05,False), (.15,False),
                                        (3,False), (.15,True)])
def test_browser_target_latency(latency_candidate, tmp_path, delay, mount):
    if mount and not (ROOT/'roms/SCSI/CD1/JMD_S760_Freeware_CD.iso').is_file():
        pytest.skip('User-owned Roland CD required for mount handoff')
    output = tmp_path/'run'
    command = [sys.executable, str(ROOT/'tests/bluescsi_latency_probe.py'),
               str(output), str(latency_candidate/'S760224-BS-IM1.IMG'), str(delay),
               str(latency_candidate/'build-linked.json')]
    if mount:
        command.append('mount')
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                            encoding='utf-8', timeout=120)
    assert result.returncode == 0, result.stdout+result.stderr
    report = json.loads((output/'probe.json').read_text())
    events = report['events']
    assert events and events[0]['opcode'] == 0xda
    failures = [row for row in report['errors'] if row['value']]
    if delay == 3:
        assert failures and failures[-1]['value'] & 0x7f in (3,4)
        assert 0 < failures[-1]['seconds']-events[0]['start'] < 3
        assert len(events) == 1 and 'finished' not in events[0]
    else:
        assert not failures, report
        assert [e['opcode'] for e in events] == ([0xda,0xd7,0xd8] if mount else [0xda,0xd7])
        assert all(e['finished']-e['start'] >= delay-1e-6 for e in events)
        if mount:
            assert report['handoffs'], 'Guest did not hand off to native Disk Load'
        else:
            browser = json.loads((output/'browser.json').read_text())
            assert browser['mode'] == 1 and browser['count'] == 50 and browser['error'] == 0
            assert browser['names'] == [f'{i:03}.iso' for i in range(7)]


@pytest.mark.parametrize('fault,code,word',[('badapi',0x23,'0000'),('badsig',0x22,'6C43')])
def test_diagnostic_discovery_error_and_explicit_retry(latency_candidate, tmp_path,fault,code,word):
    candidate=tmp_path/'diagnostic'
    result=subprocess.run([sys.executable,str(ROOT/'patches/gb6-scsi/build.py'),
                           '--diagnostics','--out-dir',str(candidate)],cwd=ROOT,
                          capture_output=True,text=True,timeout=60)
    assert result.returncode==0,result.stdout+result.stderr
    output=tmp_path/'run'
    result=subprocess.run([sys.executable,str(ROOT/'tests/bluescsi_latency_probe.py'),
                           str(output),str(candidate/'S760224-BS-DIAG.IMG'),'0',
                           str(candidate/'build-linked.json'),fault],cwd=ROOT,
                          capture_output=True,text=True,encoding='utf-8',timeout=120)
    assert result.returncode==0,result.stdout+result.stderr
    first=json.loads((output/'first-error.json').read_text())
    assert first['error']==code and first['message']==f'SCSI E{code:02X} S00 W{word}'
    from PIL import Image
    error_pixels=Image.open(output/'after.png').convert('RGB').crop((48,208,360,224))
    assert sum(p==(255,255,255) for p in error_pixels.getdata())>500
    final=json.loads((output/'browser.json').read_text())
    assert final['mode']==1 and final['count']==50 and final['error']==0


def test_browser_selected_hover_and_restored_colours(latency_candidate,tmp_path):
    output=tmp_path/'colours'
    result=subprocess.run([sys.executable,str(ROOT/'tests/bluescsi_latency_probe.py'),
                           str(output),str(latency_candidate/'S760224-BS-IM1.IMG'),'0',
                           str(latency_candidate/'build-linked.json'),'colours'],cwd=ROOT,
                          capture_output=True,text=True,encoding='utf-8',timeout=120)
    assert result.returncode==0,result.stdout+result.stderr
    from PIL import Image
    for name,box,colour in [('selected',(48,80,250,96),(255,0,0)),
                            ('hover',(48,112,250,128),(255,255,255)),
                            ('restored',(48,112,250,128),(255,255,255))]:
        pixels=Image.open(output/(name+'.png')).convert('RGB').crop(box)
        assert sum(p==colour for p in pixels.getdata())>400,name

    # Inverted white text makes the cell background white; leaving restores it.
    def white_count(name):
        pixels=Image.open(output/(name+'.png')).convert('RGB').crop((48,112,250,128))
        return sum(p==(255,255,255) for p in pixels.getdata())
    assert white_count('hover')>white_count('restored')*3
