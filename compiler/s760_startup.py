"""Authored ABI-v1 startup and bounded IRQ entry generators.

Tables contain linked near symbols, not firmware annotations. The project linker
still validates load/run placement and physical ownership. No stock OS services.
"""
import re
from dataclasses import replace
from compiler.mcs96_assembler import SymbolDef, SectionData
from compiler.mcs96_expressions import Expr

CALLER_WORDS = [0x20, 0x22, 0x24, 0x26, *range(0x40, 0x60, 2), 0x6c, 0x6e]
IRQ_FRAME = 66  # hardware PC2 + PUSHA4 + GP40 + BP/FP4 + selectors16
IRQ_RESERVE = 256
STACK_FLOOR = 0x1008 + IRQ_RESERVE


def is_rodata(name, kind):
    """Recognize initialized read-only sections from C and assembly units."""
    return kind == 'data' and (name == '.rodata' or name.startswith('.rodata.'))


def initialization_sections(modules, placement=None, *, rodata_in_place=False):
    """Split initialized writable objects into ROM/load bytes and RAM run storage.

    Keep relocation targets at their run symbols; move only relocation sites to
    the load section. Thus initialized pointers contain final linked addresses.
    Each module's own aligned fragment gets a distinct pair of boundary symbols.
    The returned tables are assembled and relocated in the normal linker.
    If ``placement`` is a dict, it receives run symbol -> (run section name,
    load section name or None) so the layout can group the ranges.
    With ``rodata_in_place``, initialized ``.rodata`` and ``.rodata.*`` sections
    keep their bytes and relocations. The layout keeps them mapped at the
    loader's destination so crt0 can omit them from its tables (task #450).
    """
    copies, zeros = [], []
    index = 0
    for module in modules:
        for name, section in list(module.sections.items()):
            size = section.location_counter
            if section.kind == 'code' or not size or name.startswith('.rodata._ZT'): continue
            if rodata_in_place and is_rodata(name, section.kind): continue
            if section.group is not None and name.startswith(('.data.sjlj.','.data.funcptr.')): continue
            run = f's760_run_{index}'
            if run in module.symbols: raise ValueError('reserved startup symbol collision')
            # An exported section-bound definition would change the COMDAT's
            # public exports independently in every translation unit. An alias
            # outside the group instead follows the selected run fragment.
            if section.group is None:
                module.symbols[run] = SymbolDef(run, name)
            else:
                anchor = f's760_private_run_{index}'
                if anchor in module.symbols: raise ValueError('reserved startup symbol collision')
                module.symbols[anchor] = SymbolDef(anchor, name, binding='local')
                module.symbols[run] = SymbolDef(run, None, expression=Expr('symbol',anchor))
            if placement is not None: placement[run] = (name, None if section.kind == 'bss' else f'.load.s760_{index}')
            if section.kind == 'bss': zeros.append((run, size))
            else:
                load = f's760_load_{index}'; load_section = f'.load.s760_{index}'
                if load in module.symbols or load_section in module.sections:
                    raise ValueError('reserved startup load collision')
                module.sections[load_section] = SectionData(load_section, bytearray(section.data),
                    location_counter=size, alignment=section.alignment, kind='data')
                module.symbols[load] = SymbolDef(load, load_section)
                module.relocations = [replace(r, section=load_section) if r.section == name else r for r in module.relocations]
                # Source data records now describe the load representation.
                for row in module.source_map:
                    if row.get('section') == name: row['section'] = load_section
                section.data = bytearray(); section.kind = 'bss'; section.zero_fill_size = size
                copies.append((load, run, size))
            index += 1
    return copies, zeros


def coalesce_rows(copies, zeros, address):
    """Merge crt0 rows whose linked ranges are exactly contiguous.

    ``address`` maps each row symbol to its linked logical address. A copy row
    joins its predecessor only when both its load and run start exactly where
    the predecessor's end; a zero row only when its run does. Gaps are never
    bridged, because a gap byte may belong to another owner. Overlapping rows
    (COMDAT duplicates) stay separate, in their original order. No merged
    size exceeds crt0's 16-bit counter. A merged row keeps its first row's
    symbols, so the second link resolves it like any other row.
    """
    for row in copies:
        if row[0] not in address or row[1] not in address: raise ValueError('unlinked startup copy symbol')
    for row in zeros:
        if row[0] not in address: raise ValueError('unlinked startup zero symbol')
    ordered = sorted(enumerate(copies), key=lambda item: (address[item[1][1]], item[0]))
    start = end = None
    for _, (_, run, size) in ordered:
        if start is not None and address[run] != start and address[run] < end:
            raise ValueError('partially overlapping startup copy rows')
        if start is None or address[run] != start: start, end = address[run], address[run] + size
        else: end = max(end, address[run] + size)
    merged_copies = []
    for index, (load, run, size) in ordered:
        if merged_copies:
            first_load, first_run, total = merged_copies[-1]
            if (address[first_run] + total == address[run] and address[first_load] + total == address[load]
                    and total + size <= 0xFFFF):
                merged_copies[-1] = (first_load, first_run, total + size); continue
        merged_copies.append((load, run, size))
    merged_zeros = []
    for index, (run, size) in sorted(enumerate(zeros), key=lambda item: (address[item[1][0]], item[0])):
        if merged_zeros:
            first_run, total = merged_zeros[-1]
            if address[first_run] + total == address[run] and total + size <= 0xFFFF:
                merged_zeros[-1] = (first_run, total + size); continue
        merged_zeros.append((run, size))
    return merged_copies, merged_zeros


def symbol(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', value):
        raise ValueError('invalid startup symbol')
    return value


def startup_source(*, fetch, data, copies=(), zeros=(), application='s760_main',
                   runtime_init='s760_runtime_init', stack_top=0x2000, vectors=None):
    """Emit post-mapping crt0; entry shim must establish a resident fetch window.

    copies=(load_symbol,run_symbol,size), zeros=(run_symbol,size). Load symbols
    must be readable in the established operand mapping. Empty tables are legal.
    Runtime initialization and application are ordinary C ABI functions.
    """
    for words in (fetch, data):
        if len(words) != 4 or any(type(x) is not int or not 0 <= x <= 65535 for x in words):
            raise ValueError('four selector words required')
    if data[0] != 0 or not STACK_FLOOR + 512 <= stack_top <= 0x2000 or stack_top & 1:
        raise ValueError('startup requires fixed near stack/control RAM and bounded stack top')
    for row in copies:
        symbol(row[0]); symbol(row[1])
        if type(row[2]) is not int or not 0 < row[2] <= 65535: raise ValueError('invalid copy size')
    for name, size in zeros:
        symbol(name)
        if type(size) is not int or not 0 < size <= 65535: raise ValueError('invalid BSS size')
    vectors = vectors or {}
    if any(type(k) is not int or k not in range(15) for k in vectors):
        raise ValueError('invalid vector level')
    lines=['.section .text.s760_crt0,align=2', '.global s760_start', 's760_start: DI']
    # The entry shim is already in the final resident fetch window: writing any
    # other fetch selector cannot switch away this code.
    for i, value in enumerate(fetch): lines += [f'LD #{value},0x40', f'ST 0x40,{0x100+2*i}[0]']
    for i, value in enumerate(data): lines += [f'LD #{value},0x40', f'ST 0x40,{0x108+2*i}[0]']
    lines += [f'LD #{stack_top},0x18', 'CLR 0x6c', 'CLR 0x6e',
              'LDB #0,8', 'LDB #0,0x13', 'LDB #0,9', 'LDB #0,0x12', 'LDB #0,0x14',
              'LD #s760_copy_table,0x42', f'LD #{len(copies)},0x48',
              'CMP #0,0x48', 'JE s760_zero_begin',
              's760_copy_next: LD [0x42]+,0x44', 'LD [0x42]+,0x46', 'LD [0x42]+,0x4a',
              's760_copy_byte: LDB [0x44]+,0x40', 'STB 0x40,[0x46]+',
              'DEC 0x4a', 'JNE s760_copy_byte', 'DEC 0x48', 'JNE s760_copy_next',
              's760_zero_begin: LD #s760_zero_table,0x42', f'LD #{len(zeros)},0x48',
              'CMP #0,0x48', 'JE s760_vectors_begin',
              's760_zero_next: LD [0x42]+,0x46', 'LD [0x42]+,0x4a', 'CLRB 0x40',
              's760_zero_byte: STB 0x40,[0x46]+', 'DEC 0x4a', 'JNE s760_zero_byte',
              'DEC 0x48', 'JNE s760_zero_next', 's760_vectors_begin:']
    for level in range(15):
        address = 0x2000 + level*2 if level < 8 else 0x2030 + (level-8)*2
        lines += [f'LD s760_vector_table+{level*2}[0],0x40', f'ST 0x40,{address}[0]']
    lines += [f'LCALL {symbol(runtime_init)}', f'LCALL {symbol(application)}',
              'PUSH 0x20', 'LCALL s760_exit',
              '.section .rodata.s760_startup,kind=data,align=2',
              '.global s760_copy_table,s760_zero_table', 's760_copy_table:']
    for load, run, size in copies: lines += [f'.word {load},{run},{size}']
    lines += ['s760_zero_table:']
    for run, size in zeros: lines += [f'.word {run},{size}']
    lines += ['s760_vector_table:']
    for level in range(15):lines += [f'.funcaddr {symbol(vectors.get(level,"s760_unhandled_irq"))}']
    return '\n'.join(lines)+'\n'


def irq_source(level, callback, *, nested_mask=0, callback_budget=256,
               fetch=(0,16,32,0), data=(0,16,32,0x400)):
    """Resident mask0 ISR. Only higher-priority mask0 sources may nest.

    Incoming flags/masks/WSR and all ABI caller-save registers/FP/BP/selectors
    live on this invocation's stack. No singleton save slot. At most two levels.
    The declared callback budget is a caller obligation, not an observed bound.
    """
    if level not in (1, 3, 5): raise ValueError('only qualified ADC/HSO/software timer sources supported')
    if type(nested_mask) is not int or not 0 <= nested_mask <= 255 or nested_mask & ((1 << (level+1))-1):
        raise ValueError('nesting may only enable higher-priority mask0 sources')
    if type(callback_budget) is not int or not 32 <= callback_budget <= 1024 or callback_budget & 1:
        raise ValueError('even bounded callback stack budget required')
    if len(fetch)!=4 or len(data)!=4 or data[0]!=0 or any(type(x) is not int or not 0<=x<=65535 for x in (*fetch,*data)):
        raise ValueError('IRQ requires fixed stack and explicit callback context')
    name=f's760_irq_{level}'
    lines=[f'.section .text.{name},align=2', f'.global {name}', f'.type {name},function', f'{name}: PUSHA', 'PUSH 0x20',
           f'CMP #{0x1000+IRQ_FRAME+8},0x18', f'JC {name}_space',
           'LD #2,0x20', 'LJMP s760_lifecycle_fault', f'{name}_space:']
    lines += [f'PUSH 0x{x:x}' for x in CALLER_WORDS[1:]]
    lines += [f'PUSH {0x100+2*i}[0]' for i in range(8)]
    # Acknowledge only this source: CPU entry already consumes its pending bit.
    # Clear any reassertion before opt-in nesting; preserve other pending sources.
    lines += [f'ANDB #{255^(1<<level)},9', 'LDB #0,0x14',
              'LD s760_irq_depth[0],0x20', 'INC 0x20', 'CMP #2,0x20', f'JNH {name}_depth_ok',
              'LD #9,0x20', 'LJMP s760_lifecycle_fault', f'{name}_depth_ok:',
              'ST 0x20,s760_irq_depth[0]', f'{name}_saved:',
              f'CMP #{STACK_FLOOR+callback_budget+(IRQ_FRAME+256 if nested_mask else 0)},0x18',
              f'JC {name}_budget_ok', 'LD #2,0x20', 'LJMP s760_lifecycle_fault', f'{name}_budget_ok:']
    for base,words in [(0x100,fetch),(0x108,data)]:
        for i,value in enumerate(words):lines += [f'LD #{value},0x20',f'ST 0x20,{base+2*i}[0]']
    if nested_mask: lines += [f'LDB #{nested_mask},8', 'EI', 'NOP']
    lines += [f'LCALL {symbol(callback)}', 'DI', 'LD s760_irq_depth[0],0x20', 'DEC 0x20', 'ST 0x20,s760_irq_depth[0]']
    # Restore in resident code, with fixed data0/stack mapping still owned.
    lines += [f'POP {0x100+2*i}[0]' for i in reversed(range(8))]
    lines += [f'POP 0x{x:x}' for x in reversed(CALLER_WORDS)]
    lines += ['POPA', 'RET']
    return '\n'.join(lines)+'\n'
