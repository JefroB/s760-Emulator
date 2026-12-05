"""Independent corrected-endpoint physical audit; no compiler imports."""
import hashlib,json,runpy,struct,zlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
    audit=runpy.run_path(str(Path(__file__).with_name('audit-capture-bounds1-return.py')))['audit']
    package=ROOT/'compiler/dist/s760-capture-bounds2-20261028'
    fresh=(package/'build/S760BND2.IMG').read_bytes();returned=(ROOT/'temp/work/capture-bounds2-return-20261028/S760BND2-returned.IMG').read_bytes()
    assert sha(fresh)=='05a04e9b014800dfbe207fd297079fbb82589e012bfc286f487220a27450cc90'
    assert sha(returned)=='c6c8caf807449e517163728111bf8cfd8e030e36db356d90b7326904fba6cb91'
    result=audit(fresh,returned,corrected=True);faults=[]
    for name,offset in [('descriptor',2052*512+20),('program',0x4800),('crc',2054*512+508),('identity',2054*512+26),('verdict',2054*512+21),('summary',2054*512+44),('raw',2056*512+50),('guard',2064*512+52),('chunk',2064*512+46)]:
        bad=bytearray(returned);bad[offset]^=1
        if offset>=2053*512 and name!='crc':
            first=offset//512*512;struct.pack_into('<I',bad,first+508,zlib.crc32(bad[first:first+508]))
        try:audit(fresh,bytes(bad),corrected=True)
        except AssertionError:faults.append(name)
        else:raise AssertionError(name)
    checks=json.loads((package/'SHA256SUMS.json').read_text())
    for name,expected in checks.items():assert sha((package/name).read_bytes())==expected,name
    result.update(fresh_sha256=sha(fresh),returned_sha256=sha(returned),frozen_hashes_verified=len(checks),corruption_controls_rejected=faults,scope='256-word disconnected-input capture bounds on the declared hardware; shared production integration/native model/analog waveform gates remain open')
    (ROOT/'docs/condensed/validation/s760-capture-bounds2-return-2026-10-28.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('summary','records','changed_sectors')}))
if __name__=='__main__':main()
