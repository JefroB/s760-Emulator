"""SDK C -> actual patched Toolbox dispatcher, host substitutes for hardware."""
from pathlib import Path
import subprocess
from test_bluescsi_upstream_filename_patch import build_host, ROOT
from test_bluescsi_collections import env_transform
from patch_bluescsi_collections import patch_collections


def test_sdk_dispatcher_integration(tmp_path):
    media=(ROOT/'compiler/bsp/media.c').read_text()
    state=media[media.index('/* Collection mount state:'):media.index('static unsigned spt,')]
    policy=media[media.index('/* Collection browser policy;'):media.index('/* Collection mount state:')]
    header=(ROOT/'compiler/sysroot/include/s760/media.h').read_text()
    typedef=next(line for line in header.splitlines() if line.startswith('typedef struct {uint16_t target,kind;'))
    sdk=media[media.index('int s760_scsi_collections_probe('):media.index('int s760_wave_transfer(')]
    template=(ROOT/'tests/fixtures/bluescsi_collections/sdk.cpp').read_text()
    main=tmp_path/'sdk.cpp'
    main.write_text(template.replace('/* @@STATE@@ */',typedef+'\n'+policy+'\n'+state).replace('/* @@SDK@@ */',sdk))
    exe=build_host(tmp_path/'build',True,patch_collections,env_transform,main)
    card=tmp_path/'card'
    result=subprocess.run([str(exe),str(card)],capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stdout+result.stderr
    assert 'PASS SDK to actual Toolbox' in result.stdout
    # Independent whole-image comparison, not a success flag from the SDK.
    for target in range(1,7):
        folder=('HD' if target==1 else 'CD')+str(target)+'0'
        assert (card/folder/'A.img').read_bytes()==bytes([target])*8192
        assert (card/folder/'B.img').read_bytes()==bytes([target+10])*8192
