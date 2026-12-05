"""Compile a locally captured, complete audio baseline into bankable C code.

The generated source contains private firmware resources. It is deliberately
not an SDK resource and must remain in a private build directory. This module
contains no mixer program. It does not establish an authored replacement or
generalize the captured channel-zero routing to other channels.
"""
from __future__ import annotations

from pathlib import Path
import hashlib


def emit(events: dict, destination: Path) -> dict:
    """Validate the entire stream before publishing any generated source."""
    streams = {}
    for name in ("initial", "note"):
        rows = events[name]
        if not rows or len(rows) > 4096:
            raise ValueError("missing or oversized " + name)
        output = []
        have_read = False
        for row in rows:
            address = int(row["physical"], 16) - 0x100000 + 0xc000
            value = int(row["data"], 16)
            if address & 1 or not 0xd000 <= address <= 0xdc0a or not 0 <= value <= 65535:
                raise ValueError("invalid downstream transaction")
            if row["kind"] == "R":
                if address != 0xdc02:
                    raise ValueError("unsupported hardware read")
                output.append("previous=__s760_bsp_read16(0xdc02);")
                have_read = True
            elif row["kind"] == "W":
                expression = str(value)
                if row["fetch"] == "002D" and row["pc"] in ("AFBE", "AFDF", "B000"):
                    if address != 0xdc02 or not have_read:
                        raise ValueError("routing update without live read")
                    expression = (f"(previous&0xff00)|{value & 255}" if row["pc"] == "AFDF"
                                  else f"(previous&255)|{value & 0xff00}")
                    have_read = False
                output.append(f"__s760_bsp_write16({address},{expression});")
            else:
                raise ValueError("unsupported transaction kind")
        streams[name] = output
    # Small functions fit the existing banked compiler. State is shared across
    # chunk boundaries so a read/update pair can straddle a bank safely.
    source = ["/* PRIVATE generated original-firmware baseline: do not distribute. */",
              "unsigned __s760_bsp_read16(unsigned);",
              "void __s760_bsp_write16(unsigned,unsigned);", "static unsigned previous;"]
    for name, statements in streams.items():
        chunks = [statements[i:i+96] for i in range(0, len(statements), 96)]
        for index, chunk in enumerate(chunks):
            source.append(f"__attribute__((noinline)) static void profile_{name}_{index}(void){{\n" + "\n".join(chunk) + "\n}")
        source.append(f"void __s760_private_audio_{name}(void){{\n" +
                      "\n".join(f"profile_{name}_{i}();" for i in range(len(chunks))) + "\n}")
    destination.write_text("\n".join(source)+"\n", encoding="utf-8")
    return {name: len(rows) for name, rows in streams.items()}


def emit_board(events: dict, original_os: Path, destination: Path) -> dict:
    """Provision the pinned local compatibility profile for SDK-owned calls.

    OS002D:AF69..B013 selects pairs from data page02BE:B45C. The
    two coefficient tables B4BC/B4D4 independently identify each channel's
    left/right entries; verify their agreement before deriving the routing.
    """
    raw=original_os.read_bytes()
    if hashlib.sha256(raw).hexdigest()!='3827ed4c46fd48abbec3095266164853033141d7bd15afe8dda0050d00e073cd':
        raise ValueError('unsupported original OS identity')
    def table(address,size):
        offset=0x4800+0x2be*1024+(address&0x3fff)
        return raw[offset:offset+size]
    tags=table(0xb45c,96);left=table(0xb4bc,24);right=table(0xb4d4,24)
    if any(tags[c*4]!=left[c] or tags[c*4+2]!=right[c] for c in range(24)):
        raise ValueError('routing/coefficient tables disagree')
    # Scalar startup is authored configuration code. Only the still-opaque
    # mixer/resource stage and note baseline remain privately provisioned.
    from compiler.s760_audio_profile_contract import analyze
    analyze(events)
    split=next(i for i,r in enumerate(events['initial']) if int(r['physical'],16)>=0x101c00)
    if split!=732:raise ValueError('unexpected scalar/mixer boundary')
    counts=dict(initial=len(events['initial']),note=len(events['note']))
    emit(dict(initial=events['initial'][split:],note=events['note']),destination)
    text=destination.read_text()
    start=text.index('__attribute__((noinline)) static void profile_note_0')
    prefix,note=text[:start],text[start:]
    note=note.replace('profile_note_0(void)','profile_note_0(unsigned channel)')
    note=note.replace('__s760_private_audio_note(void)','__s760_board_audio_note(unsigned channel)')
    note=note.replace('profile_note_0();','profile_note_0(channel);')
    note=note.replace('__s760_bsp_write16(53312,0);','__s760_bsp_write16(53312,channel);')
    for address in (0xdc04,0xdc06):
        for index,value in enumerate((0x25,0x27,0x26,0x28)):
            note=note.replace(f'__s760_bsp_write16({address},{value});',f'__s760_bsp_write16({address},board_tags[channel*4+{index}]);')
    # Pan values are applied by the SDK after both channels are prepared.
    note=note.replace('__s760_bsp_write16(56326,549);','__s760_bsp_write16(56326,0x200|board_tags[channel*4]);')
    note=note.replace('__s760_bsp_write16(56326,550);','__s760_bsp_write16(56326,0x200|board_tags[channel*4+2]);')
    prefix=prefix.replace('__s760_private_audio_initial','__s760_private_mixer_initial')
    prefix+='''
void __s760_board_filter_reset(void);
void __s760_board_output_reset(void);
void __s760_board_filter_release(void);
void __s760_board_audio_initial(void){
 __s760_board_filter_reset();
 __s760_board_output_reset();
 __s760_board_filter_release();
 __s760_private_mixer_initial();
}
'''
    destination.write_text('static const unsigned char board_tags[]={'+','.join(map(str,tags))+'};\n'+prefix+note)
    import shutil
    shutil.copyfile(Path(__file__).parent/'bsp/audio_global.c',destination.with_name('audio_global.c'))
    destination.with_name('audio_board_profile.h').write_text('/* Private locally provisioned board profile. */\nvoid __s760_board_audio_initial(void);\nvoid __s760_board_audio_note(unsigned);\n')
    return dict(counts,channels=24)
