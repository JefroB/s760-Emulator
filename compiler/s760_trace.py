"""Decode identified native PC samples without guessing a bank or caller."""
import json
from compiler.s760_artifacts import current
from compiler.mcs96_board import physical, canonical


def resolve(mapping, pc, fetch):
    address = canonical(physical(pc, fetch))
    candidates = [s for s in mapping['sections']
                  if s['kind'] == 'code' and s['logical'] <= pc < s['logical'] + s['initialized']
                  and canonical(s['physical'] + pc - s['logical']) == address]
    if len(candidates) != 1:
        raise ValueError(f'PC 0x{pc:04x}, physical 0x{address:x}: no unique code section')
    section = candidates[0]
    symbols = [s for s in mapping['symbols'] if s['section'] == section['name'] and s['logical'] <= pc]
    symbols.sort(key=lambda s: (s['logical'], s['kind'] == 'function'), reverse=True)
    locations = [s for s in mapping['sources'] if s['section'] == section['name'] and s['logical'] <= pc]
    locations.sort(key=lambda s: s['logical'], reverse=True)
    source = locations[0] if locations else (symbols[0]['source'] if symbols else None)
    frames = [f for f in mapping['unwind'] if f['section'] == section['name'] and f['logical_start'] <= pc < f['logical_end']]
    cfa = None
    saved = {}
    if len(frames) > 1:
        raise ValueError('overlapping unwind frames')
    attribution = 'line' if locations else 'assembly-symbol'
    if not locations and frames:
        following = sorted((s for s in mapping['sources'] if s['section'] == section['name'] and
                            pc < s['logical'] < frames[0]['logical_end']), key=lambda s: s['logical'])
        if following:
            source = following[0]
            attribution = 'function-prologue-before-first-line'
    if frames:
        for op in frames[0]['operations']:
            if section['logical'] + op['offset'] > pc:
                continue
            values = op['values']
            if op['operation'] == '.cfi_def_cfa':
                cfa = dict(register=values[0], offset=values[1])
            elif op['operation'] == '.cfi_offset':
                saved[str(values[0])] = values[1]
            elif op['operation'] == '.cfi_restore':
                saved.pop(str(values[0]), None)
    return dict(pc=pc, physical=address, section=section['name'], context=section['context'],
                symbol=symbols[0]['name'] if symbols else None, source=source, attribution=attribution,
                frame=dict(cfa=cfa, saved_register_offsets=saved) if frames else None)


def decode(output, trace):
    directory, manifest = current(output)
    if trace.get('generation') != directory.name:
        raise ValueError('trace/build generation mismatch')
    images = [name for name in ('image.img', 'image.bin') if name in manifest['files']]
    if len(images) != 1:
        raise ValueError('trace requires exactly one executable image')
    image_name = images[0]
    if trace.get('image_sha256') != manifest['files'].get(image_name):
        raise ValueError('trace/image identity mismatch')
    mapping = json.loads((directory / 'build.map.json').read_bytes())
    result = []
    for sample in trace['samples']:
        decoded = resolve(mapping, sample['pc'], sample['fetch'])
        decoded['event'] = sample.get('event', 'pc')
        registers = sample.get('registers', {})
        if decoded['frame'] and decoded['frame']['cfa']:
            rule = decoded['frame']['cfa']
            value = registers.get(str(rule['register']))
            if value is not None:
                if type(value) is not int or not 0 <= value <= 65535:
                    raise ValueError('invalid frame register')
                decoded['frame']['cfa_address'] = (value + rule['offset']) & 65535
        result.append(decoded)
    return result
