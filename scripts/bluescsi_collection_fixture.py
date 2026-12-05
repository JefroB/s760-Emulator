"""Prepare or verify an isolated Task26.1.1 fixture; never migrates a card."""
import argparse
import hashlib
import json
from pathlib import Path

SIZE=1024*1024

def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def create(root):
    root=Path(root)
    root.mkdir(parents=True,exist_ok=False)
    files={}
    ini=['; Isolated six-collection test card only; do not merge automatically.',
         '[SCSI]','ToolBoxUseImgDir = Yes','']
    for target in range(1,7):
        folder='HD10' if target==1 else f'CD{target}0'
        (root/folder).mkdir()
        ini += [f'[SCSI{target}]',f'Type = {0 if target==1 else 2}',
                f'BlockSize = {512 if target==1 else 2048}',f'ImgDir = {folder}',
                'Img0 = A.img','']
        for index,name in enumerate(['A.img','B.img']):
            block=bytes((target*19+index*71+i)&255 for i in range(512))
            path=root/folder/name
            with path.open('xb') as stream:
                for _ in range(SIZE//512):stream.write(block)
            files[f'{folder}/{name}']={'bytes':SIZE,'sha256':sha(path),
                                      'first_byte':block[0]}
    (root/'bluescsi.ini').write_text('\n'.join(ini),encoding='ascii')
    manifest={'schema':1,'purpose':'26.1.1 raw collection transport; not Roland/ISO filesystem fixtures',
              'self_id':7,'files':files,'config_sha256':sha(root/'bluescsi.ini')}
    (root/'fixture.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest

def verify(root):
    root=Path(root);m=json.loads((root/'fixture.json').read_text())
    expected={f'{"HD10" if t==1 else f"CD{t}0"}/{n}' for t in range(1,7) for n in ['A.img','B.img']}
    if m.get('schema')!=1 or set(m['files'])!=expected:raise ValueError('invalid fixture manifest')
    for name,entry in m['files'].items():
        p=root/name
        if p.stat().st_size!=entry['bytes'] or sha(p)!=entry['sha256']:
            raise ValueError('image changed: '+name)
    if sha(root/'bluescsi.ini')!=m['config_sha256']:raise ValueError('configuration changed')
    return {'images_verified':12,'image_bytes':sum(e['bytes'] for e in m['files'].values())}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['create','verify']);p.add_argument('directory',type=Path)
    a=p.parse_args();print(json.dumps(create(a.directory) if a.action=='create' else verify(a.directory),indent=2))

if __name__=='__main__':main()
