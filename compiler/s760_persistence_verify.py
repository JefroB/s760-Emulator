"""Read-only extraction and whole-image preservation check for the focused test."""
import argparse,json
from pathlib import Path
from compiler.s760_diagnostic_disk import extract

def verify(original,image):
    original,image=Path(original),Path(image)
    baseline=extract(original);report=extract(image)
    if not baseline['valid'] or baseline['records']:raise ValueError('original must be pristine focused test disk')
    if not report['valid'] or report['build_id']!=baseline['build_id']:raise ValueError('corrupt or mismatched test disk')
    if report['attempts']!=[dict(run=1,test=250,attempt=1,status='pass')]:raise ValueError('expected exactly one completed persistence test')
    if [r['sector'] for r in report['records']]!=[2053,2054]:raise ValueError('unexpected journal locations')
    if bytes.fromhex(report['records'][1]['payload_hex'])!=b'S760 PERSISTENCE CHECK V1':raise ValueError('unexpected test payload')
    before,after=original.read_bytes(),image.read_bytes()
    changed=[i for i in range(2880) if before[i*512:(i+1)*512]!=after[i*512:(i+1)*512]]
    if changed!=[2053,2054]:raise ValueError('changes escaped the two owned log sectors')
    return dict(scope='PC extraction and exact preservation; physical power-cycle evidence supplied separately',changed_sectors=changed,all_other_sectors_byte_identical=True,journal=report)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--original',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--json',type=Path,required=True);a=p.parse_args()
    result=verify(a.original,a.image)
    with a.json.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2);f.write('\n')
    print('PASS: one completed record pair; only sectors2053 and2054 changed.')

if __name__=='__main__':main()
