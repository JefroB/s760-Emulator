from pathlib import Path
import pytest

_decompile = pytest.importorskip("decompiler.decompile_firmware_routines")
decompile_routine = _decompile.decompile_routine
generate_pseudocode_c = _decompile.generate_pseudocode_c
annotate_operand = _decompile.annotate_operand
hardware_context = _decompile.hardware_context
format_routine_asm = pytest.importorskip("decompiler.export_firmware_source").format_routine_asm


def listing(tmp_path,context=None):
    p=tmp_path/'amplitude.asm'
    header='' if context is None else '; MMIO Context: '+context+'\n'
    p.write_text('; Page: 0x02D, Logical Start: 0x85BA\n; File Offset: 0x0101BA\n'+header+'''
fn_amplitude:
 ST RW5E, 0xD018, TABLE[ZR] ; [0101BA: C3 01 18 D0 5E]
 RET ; [0101BF: F0]
''')
    return p


def test_fetch_page_does_not_prove_data_mapping(tmp_path):
    view=decompile_routine(listing(tmp_path))
    assert 'MMIO_D018_UNRESOLVED' in view['hardware_symbols']
    assert 'VDP_VRAM_DATA' not in view['hardware_symbols']
    assert view['mmio_context'] is None


@pytest.mark.parametrize('context,symbol',[('audio-aperture','TVF_COMMAND'),('resident-vdp','VDP_VRAM_DATA')])
def test_same_bytes_follow_explicit_context_with_visible_condition(tmp_path,context,symbol):
    view=decompile_routine(listing(tmp_path,context))
    assert symbol in view['hardware_symbols']
    code=generate_pseudocode_c(view)
    assert 'Required condition:' in code and 'C30118D05E' in code
    assert view['control_flow_graph'][0]['expressions'][0]['file_offset']=='0x0101BA'


def test_unknown_context_is_not_silently_accepted(tmp_path):
    with pytest.raises(ValueError,match='unknown explicit'):decompile_routine(listing(tmp_path,'guessed'))


def test_immediate_is_not_an_address_alias():
    equates,_=hardware_context('audio-aperture')
    assert annotate_operand('#0xD018',equates)=='#0xD018'
    assert annotate_operand('0xD018',equates)=='TVF_COMMAND'


def test_export_preserves_context_for_regenerated_view(tmp_path):
    region=dict(name='amplitude',page=0x2d,start=0x85ba,end=0x85bf,mmio_context='audio-aperture',
        evidence='Synthetic context propagation',instructions=[dict(pc=0x85ba,file_offset=0x101ba,
            mnemonic='ST',operands='RW5E, 0xd018, TABLE[ZR]',bytes='c30118d05e')])
    p=tmp_path/'export.asm';p.write_text(format_routine_asm(region))
    assert decompile_routine(p)['mmio_context']['name']=='audio-aperture'
