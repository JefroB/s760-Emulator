"""Preserve failed audio/readback as measurements while validating provenance."""
import argparse
import hashlib
import json
import struct
import sys
import zlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from compiler.s760_mixer_isolation_probe import decode,compare_readback


def sha(raw):return hashlib.sha256(raw).hexdigest()


def audit(image,package):
    meta=json.loads((package/'build/package.json').read_text())
    baseline=(package/'build'/meta['image_name']).read_bytes();raw=image.read_bytes()
    assert len(raw)==len(baseline)==1474560 and sha(baseline)==meta['image_sha256']
    result=decode(image,meta['build_id'])
    assert len(result['cases'])==2 and len(result['journal']['records'])==28
    changed=[i for i in range(2880) if raw[i*512:(i+1)*512]!=baseline[i*512:(i+1)*512]]
    assert changed==list(range(2053,2081))
    for n in range(28):
        block=raw[(2053+n)*512:(2054+n)*512]
        assert block[:8]==b'S76LOG1\0' and struct.unpack_from('<I',block,8)[0]==n+1
        assert zlib.crc32(block[:508])==struct.unpack_from('<I',block,508)[0]
        assert block[26:42].hex()==meta['build_id']
    comparisons=compare_readback(result,json.loads((package/'build/expected-readback.json').read_text()))
    cases=[]
    for c,comparison in zip(result['cases'],comparisons):
        a=c['audio'];s=a['summary']
        cases.append(dict(case=c['case'],audio_passed=a['passed'],capture_error=s[1],
            frames=s[2],restored=bool(s[3]),guard_error=s[53],channels=a['channels'],readback=comparison))
    return dict(build_id=meta['build_id'],return_sha256=sha(raw),baseline_sha256=sha(baseline),
        records=28,changed_sectors=changed,cases=cases,
        scope='physical only with returned-image provenance; native ADC bypass is not analog evidence')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path);p.add_argument('--package',type=Path,required=True)
    a=p.parse_args()
    frozen=json.loads((a.package/'SHA256SUMS.json').read_text())
    assert all(sha((a.package/path).read_bytes())==digest for path,digest in frozen.items())
    report=audit(a.image,a.package);report['frozen_files']=len(frozen)
    output=a.image.with_suffix('.audit.json')
    output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
