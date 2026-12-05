"""Review a final diagnostic return against its frozen delivered package."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from compiler.s760_compile import digest
from compiler.s760_final_probe import decode


def review(image,package):
    image=Path(image);package=Path(package)
    meta=json.loads((package/'package.json').read_text());baseline=package/meta['image_name']
    if digest(baseline)!=meta['image_sha256']:raise ValueError('delivered baseline changed')
    result=decode(image,meta['build_id'],meta['overlay_hex'])
    before=baseline.read_bytes();after=image.read_bytes()
    changed=[i for i in range(2880) if before[i*512:(i+1)*512]!=after[i*512:(i+1)*512]]
    if changed!=list(range(2053,2053+len(result['journal']['records']))):raise ValueError('returned image changed outside used journal')
    result.update(delivered_sha256=meta['image_sha256'],returned_sha256=digest(image),changed_sectors=changed,origin='not inferred from image bytes')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('image',type=Path);p.add_argument('--package',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();result=review(a.image,a.package)
    with a.output.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2);f.write('\n')
    print('Latest complete attempt passes:',result['latest_passed'])
    print('All attempts pass:',result['all_attempts_passed'])
    print('Retained attempts:',len(result['attempts']))
    return 0 if result['latest_passed'] else 1


if __name__=='__main__':raise SystemExit(main())
