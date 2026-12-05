"""Preserve and review a S760TWO1 return against its exact delivered build."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from compiler.s760_compile import digest
from compiler.s760_failures_probe import decode


def review(image,package):
    image=Path(image);package=Path(package);meta=json.loads((package/'package.json').read_text())
    baseline=package/meta['image_name']
    if digest(baseline)!=meta['image_sha256']:raise ValueError('delivered baseline changed')
    report=decode(image,meta['build_id'])
    before=baseline.read_bytes();after=image.read_bytes()
    if len(before)!=1474560 or len(after)!=len(before):raise ValueError('wrong floppy geometry')
    changed=[i for i in range(2880) if before[i*512:(i+1)*512]!=after[i*512:(i+1)*512]]
    if changed!=list(range(2053,2053+len(report['journal']['records']))):raise ValueError('changes outside occupied journal')
    report.update(delivered_sha256=meta['image_sha256'],returned_sha256=digest(image),changed_sectors=changed,
                  provenance='physical origin must be supplied by operator; not inferred from bytes')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('image',type=Path);p.add_argument('--package',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();report=review(a.image,a.package)
    with a.output.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2);f.write('\n')
    print('Duplex:',[(x['run'],x['passed']) for x in report['captures']])
    print('DMA:',[(x['run'],x['passed']) for x in report['dma']])
    print('Last progress:',report['progress'][-1:] or 'none')
