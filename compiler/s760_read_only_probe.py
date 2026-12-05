"""Native execution and independent observed-protocol qualification of read probe."""
from pathlib import Path
import json
from compiler.s760_compile import ROOT,digest
from compiler.s760_read_only_build import build,LBAS
from compiler.s760_startup_probe import run_fixture,assert_initialization
from compiler.s760_floppy_completion import check_trace

_GLYPHS=[
 (14,17,17,31,17,17,17),(30,17,17,30,17,17,30),(14,17,16,16,16,17,14),
 (30,17,17,17,17,17,30),(31,16,16,30,16,16,31),(31,16,16,30,16,16,16),
 (14,17,16,23,17,17,15),(17,17,17,31,17,17,17),(14,4,4,4,4,4,14),
 (7,2,2,2,18,18,12),(17,18,20,24,20,18,17),(16,16,16,16,16,16,31),
 (17,27,21,21,17,17,17),(17,25,21,19,17,17,17),(14,17,17,17,17,17,14),
 (30,17,17,30,16,16,16),(14,17,17,17,21,18,13),(30,17,17,30,20,18,17),
 (15,16,16,14,1,1,30),(31,4,4,4,4,4,4),(17,17,17,17,17,17,14),
 (17,17,17,17,17,10,4),(17,17,17,21,21,27,17),(17,17,10,4,10,17,17),
 (17,17,10,4,4,4,4),(31,1,2,4,8,16,31),
 (14,17,19,21,25,17,14),(4,12,4,4,4,4,14),(14,17,1,2,4,8,31),
 (30,1,1,14,1,1,30),(2,6,10,18,31,2,2),(31,16,16,30,1,1,30),
 (14,16,16,30,17,17,14),(31,1,2,4,8,8,8),(14,17,17,14,17,17,14),
 (14,17,17,15,1,1,14)
]
_CHARS="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
_GLYPH_MAP={g:_CHARS[i] for i,g in enumerate(_GLYPHS)}
_GLYPH_MAP[(0,0,0,0,0,0,0)]=" "

def decode_lcd_bgra(path):
    b=Path(path).read_bytes()
    assert len(b)==160*64*4,f"unexpected LCD BGRA size {len(b)}"
    rows=[]
    for row in range(8):
        line=[]
        for c in range(26):
            pat=[]
            for y in range(7):
                bits=0
                for dx in range(5):
                    px=c*6+dx
                    off=((row*8+y)*160+px)*4
                    lit=1 if (b[off] or b[off+1] or b[off+2]) else 0
                    bits=(bits<<1)|lit
                pat.append(bits)
            ch=_GLYPH_MAP.get(tuple(pat))
            assert ch is not None,f"torn or unrecognized glyph at row {row} col {c}: {pat}"
            line.append(ch)
        rows.append("".join(line).rstrip())
    return rows

def execute(work,runtime,mutation=None,selector=0x400):
    work=Path(work);image,m=build(work,runtime,mutation=mutation,selector=selector)
    native=work/'native'
    o=run_fixture(image,m['symbols'],native,arrays={'read_probe_results':48,'read_probe_done':1,'read_probe_state_errors':1,'read_probe_active':1,'read_probe_view':1},observer_extension=ROOT/'compiler/targets/s760/floppy-completion-observer.lua',max_frames=3600)
    assert_initialization(o,image,native)
    assert o['read_probe_done']==[1] and o['read_probe_state_errors']==[0] and o['read_probe_view']==[0],o
    rows=[o['read_probe_results'][i*8:(i+1)*8] for i in range(6)]
    assert [r[0] for r in rows]==([7]*6 if mutation=='dma-stall' else [0]*6),rows
    if mutation!='dma-stall':assert [r[1]|r[2]<<16 for r in rows]==m['crcs'],rows
    else:assert all(r[7]==0 for r in rows),rows
    detail_lines=decode_lcd_bgra(native/'read-probe-detail.bgra')
    summary_lines=decode_lcd_bgra(native/'read-probe-lcd.bgra')
    assert len(detail_lines)==8 and detail_lines[0]=='LBA 0000 CASE 0001' and detail_lines[7].startswith('R2 ') and detail_lines[7].endswith('STATE 0000'),detail_lines
    expected_header='READ FAILURES SEE DETAILS' if mutation=='dma-stall' else 'ALL READS AND CRCS PASS'
    assert len(summary_lines)==8 and summary_lines[0]==expected_header and summary_lines[7]=='F1 DETAILS F2 SUMMARY',summary_lines
    assert (native/'floppy-export.img').read_bytes()==image.read_bytes(),'read-only image changed'
    transfers=json.loads((native/'completion-trace.json').read_text())
    if mutation:
        try:check_trace(transfers,6)
        except AssertionError as e:qualification=dict(rejected=str(e),functional_read_passed=mutation!='dma-stall',bounded_timeouts=mutation=='dma-stall')
        else:raise AssertionError('independent oracle accepted omitted/wrong completion')
    else:qualification=dict(transfers=check_trace(transfers,6),functional_read_passed=True)
    result=dict(image_sha256=digest(image),protocol=qualification,rows=rows,lcd_detail=detail_lines,lcd_summary=summary_lines,selector=selector,mutation=mutation,trace_sha256=digest(native/'completion-trace.json'),native_sha256=o['native_sha256'],rom_sha256=o['rom_sha256'])
    (work/'qualification.json').write_text(json.dumps(result,indent=2));return result
