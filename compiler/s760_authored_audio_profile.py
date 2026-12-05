"""Emit authored mixer upload, relocated controls and the packaged BSP default.

No original OS input. The default target policy has bounded AUT3 physical
evidence; this is not exhaustive DSP precision or unused-mode qualification.
"""
import json
import shutil
import hashlib
import tempfile
from pathlib import Path
from compiler.s760_authored_mixer import generate
from compiler.s760_mixer_voice_order import S760_CONSUMER_VOICE_ORDER


def emit_default_bsp(destination):
    """Materialize the qualified target policy as a self-contained C include.

    Used for the reviewed SDK source asset, never for importing firmware data.
    Explicit audio_board_profile.h overrides still take precedence in media.c.
    """
    destination=Path(destination)
    with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
        source=Path(directory)/'audio_profile.c'
        meta=emit(source,bit7=[True]*192,control8=0x58bd,control10=0x9f)
        profile=source.read_text()
        scalar=(Path(__file__).parent/'bsp/audio_global.c').read_text()
        for name in ('filter_reset','output_reset','filter_release'):
            old='__s760_board_'+name;new='__s760_default_'+name
            scalar=scalar.replace(old,new);profile=profile.replace(old,new)
        scalar=scalar.replace('void __s760_default_','static void __s760_default_')
        text=('/* Generated project-authored 44.1 kHz default; no firmware resources.\n'
              ' * Shared profile/consumer binding qualified by physical S760AUT3.\n'
              ' * Regenerate with s760_authored_audio_profile.emit_default_bsp. */\n'
              '#define S760_AUTHORED_MIXER 1\n'+scalar+'\n'+profile)
        destination.write_text(text)
        meta['source_sha256']=hashlib.sha256(destination.read_bytes()).hexdigest()
        meta['physical_evidence']='docs/hardware/authored-shared-physical-2026-10-31.md'
        destination.with_suffix('.json').write_text(json.dumps(meta,indent=2)+'\n')
        return meta


def audit_upload(rows,image,meta):
    """Decode actual native bus stores before enable; verify all authored commits."""
    commits=[];pending={}
    for row in rows:
        write,address,value,mask=row[:4]
        if write and address==0xc002 and value==0x30:break
        if not write or address not in (0xdc00,0xdc02,0xdc06):continue
        if mask!=65535:raise ValueError('partial mixer store')
        if address!=0xdc06:pending[address]=value;continue
        if set(pending)!={0xdc00,0xdc02}:raise ValueError('incomplete staging')
        commits.append((value,pending[0xdc00]|pending[0xdc02]<<16));pending={}
    expected=[(0x400+i,0) for i in range(128)]
    expected += list(enumerate(image.program))
    expected += [(0x200+i,c) for i,c in enumerate(image.coefficients)]
    for ch,l,r in [(1,0x7ff,0),(13,0,0x7ff)]:
        expected += [(0x200|meta['voices'][ch]['left_gain'],l),
                     (0x200|meta['voices'][ch]['right_gain'],r)]
    if commits!=expected:raise ValueError('compiled upload/runtime commits differ')
    return dict(commits=len(commits),program_slots=200,coefficient_slots=200,
                physical_qualified=False)


def emit(destination, *, bit7, control8, control10, note_policy='scalar-lifecycle',voice_order=None):
    if note_policy not in ('minimal','scalar-lifecycle'):
        raise ValueError('unknown note policy')
    if any(type(v) is not int or not 0 <= v <= 65535 for v in (control8,control10)):
        raise ValueError('explicit 16-bit mixer control policy required')
    # Ordinary authored callers inherit the physically exercised binding.
    # Synthetic identity remains available only as an explicit override.
    order=S760_CONSUMER_VOICE_ORDER if voice_order is None else voice_order
    image,meta=generate(bit7=bit7,routing="main",voice_order=order)
    meta['input_order_policy']='s760-consumer-windows' if voice_order is None else 'explicit-candidate'
    meta['physical_input_binding_scope']=dict(channels=[1,13],sample_rate=44100,
        evidence='s760-mixer-isolation2-return-2026-10-31',
        applies=tuple(order)==S760_CONSUMER_VOICE_ORDER)
    meta['note_policy']=note_policy
    destination=Path(destination)
    lines=['#include <s760/runtime.h>',
           'void __s760_bsp_write16(unsigned,unsigned);',
           '__attribute__((noinline)) static void put(unsigned s,unsigned lo,unsigned hi){',
           ' uint32_t irq=__s760_irq_save();',
           ' __s760_bsp_write16(0xdc00,lo);__s760_bsp_write16(0xdc02,hi);',
           ' __s760_bsp_write16(0xdc06,s);__s760_irq_restore(irq);}',
           'void __s760_board_filter_reset(void);void __s760_board_output_reset(void);',
           'void __s760_board_filter_release(void);']
    # Keep each banked function small; each staging transaction is atomic.
    writes=[(0x400+i,0,0) for i in range(128)]
    writes += [(i,w&65535,w>>16) for i,w in enumerate(image.program)]
    writes += [(0x200+i,c,0) for i,c in enumerate(image.coefficients)]
    for n in range(0,len(writes),24):
        lines.append(f'__attribute__((noinline)) static void upload_{n}(void){{')
        lines += [f'put({s},{lo},{hi});' for s,lo,hi in writes[n:n+24]]
        lines.append('}')
    lines += ['void __s760_board_audio_initial(void){',
              '__s760_board_filter_reset();__s760_board_output_reset();__s760_board_filter_release();',
              '__s760_bsp_write16(0xdc08,0);__s760_bsp_write16(0xdc0a,0);']
    lines += [f'upload_{n}();' for n in range(0,len(writes),24)]
    lines += [f'__s760_bsp_write16(0xdc08,{control8});__s760_bsp_write16(0xdc0a,{control10});','}']
    for side in ('left','right'):
        lines.append('static const unsigned '+side+'[]={'+','.join(str(v[side+'_gain']) for v in meta['voices'])+'};')
    lines += ['void __s760_board_audio_gains(unsigned ch,unsigned l,unsigned r){',
              'if(ch>=24)return;put(0x200|left[ch],l,0);put(0x200|right[ch],r,0);}',
              'void __s760_board_audio_note(unsigned ch){',
              'if(ch>=24)return;__s760_bsp_write16(0xd040,ch);']
    # Same authored filter-Off/amplitude sequence as the unprofiled BSP.
    minimal=[(0xd032,0),(0xd030,0x8000),(0xd00a,0),(0xd008,0xfff),
                (0xd026,0),(0xd024,0),(0xd036,0),(0xd034,0xfc7a),
                (0xd026,0),(0xd024,0x7c7a),(0xd00a,0),(0xd008,0xfff),
                (0xd032,0),(0xd030,0xbfff),(0xd036,0),(0xd034,0x7c7a)]
    if note_policy=='scalar-lifecycle':
        # Observed scalar protocol, not a mixer resource or inferred DSP law.
        # Activity masks remain owned by media.c after both voices are ready.
        # Each banked MMIO helper supplies settling; audit actual bus intervals.
        lines[-1]='if(ch>=24)return;'
        sequence=[(0xd018,0xa),(0xd040,'ch')]+minimal[:6]+[
            (0xd018,0x4e00),(0xd040,'ch'),(0xd032,0),(0xd030,0x3ff9),
            (0xd018,0x1b),(0xd018,0x4e00),(0xd040,'ch'),
            (0xd036,0),(0xd034,0),(0xd018,0x1b),(0xd018,0x1c),
            (0xd040,'ch'),(0xd040,'ch'),(0xd036,0),(0xd034,0xfc7a),
            (0xd026,0),(0xd024,0x7c7a),(0xd018,0xe),(0xd040,'ch'),
            (0xd036,0),(0xd034,0x7c7a),(0xd018,0x1b),
            (0xd00e,0),(0xd00c,0),(0xd002,0),(0xd000,0),
            (0xd002,0),(0xd000,0),(0xd00a,0),(0xd008,0xfff),
            (0xd032,0),(0xd030,0xbfff)]
    else:sequence=minimal
    for a,v in sequence:
        lines.append(f'__s760_bsp_write16({a},{v});')
    lines.append('}')
    destination.write_text('\n'.join(lines)+'\n')
    destination.with_name('audio_board_profile.h').write_text(
        '#define S760_AUTHORED_MIXER 1\nvoid __s760_board_audio_initial(void);\n'
        'void __s760_board_audio_note(unsigned);\nvoid __s760_board_audio_gains(unsigned,unsigned,unsigned);\n')
    shutil.copyfile(Path(__file__).parent/'bsp/audio_global.c',destination.with_name('audio_global.c'))
    destination.with_name('authored-mixer-map.json').write_text(json.dumps(meta,indent=2)+'\n')
    return meta
