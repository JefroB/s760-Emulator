"""Versioned mixed-language S-760 project driver (explicit placement layout)."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

from compiler import mcs96_objects as objects
from compiler import mcs96_archives as archives
from compiler.s760_artifacts import canonical, publish, current, sha
from compiler.s760_compile import compile_source
from compiler.mcs96_assembler import Assembler
from compiler.mcs96_preprocessor import Expander
from compiler.mcs96_linker import Linker, LinkError, build_map_text, build_map_json
from compiler.s760_os_build import parse_layout, Emitter, BuildError, EmitError, LayoutValidationError


def load_project(path):
    path = Path(path).resolve()
    data = json.loads(path.read_text(encoding='utf-8'))
    allowed = {'schema_version', 'target_id', 'abi_id', 'sources', 'includes',
               'defines', 'optimization', 'libraries', 'layout', 'memory_budgets', 'qualification'}
    if set(data) - allowed:
        raise ValueError('unknown project fields: ' + str(sorted(set(data) - allowed)))
    if data.get('schema_version') != 2:
        raise ValueError('project requires schema_version 2; migrate legacy projects explicitly')
    if (data.get('target_id'), data.get('abi_id')) != objects.identity():
        raise ValueError('project target/ABI mismatch')
    if data.get('optimization', 'O0') not in ('O0', 'O1', 'O2', 'Os'):
        raise ValueError('unsupported optimization')
    for name in ('includes', 'defines', 'libraries'):
        values = data.get(name, [])
        if not isinstance(values, list) or any(not isinstance(v, str) or not v for v in values):
            raise ValueError(name + ' must be an array of strings')
    sources = data.get('sources')
    if not isinstance(sources, list) or not sources:
        raise ValueError('sources must be a nonempty array')
    for source in sources:
        if not isinstance(source, dict) or set(source) != {'language', 'path'}:
            raise ValueError('source requires language and path')
        if source['language'] not in ('c', 'c++', 'assembly', 'object'):
            raise ValueError('unsupported source language')
        if not isinstance(source['path'], str) or not source['path']:
            raise ValueError('invalid source path')
    layout = data['layout']
    if 'profile' not in layout or 'entry' not in layout:
        raise ValueError('layout requires explicit profile and entry')
    parse_layout(layout, project_dir=path.parent)
    for name, value in data.get('memory_budgets', {}).items():
        if name not in ('initialized', 'zero_fill') or type(value) is not int or value < 0:
            raise ValueError('invalid memory budget: ' + name)
    qualification = data.get('qualification', {})
    if not isinstance(qualification, dict) or set(qualification) - {'gates', 'capabilities', 'level'}:
        raise ValueError('invalid qualification profile')
    if qualification.get('level', 'native') not in ('buildable', 'native', 'hardware'):
        raise ValueError('invalid qualification level')
    for key in ('gates', 'capabilities'):
        if not isinstance(qualification.get(key, []), list) or any(not isinstance(s, str) for s in qualification.get(key, [])):
            raise ValueError('invalid qualification selection')
    return path, data


def build(project, output, *, command='build', work=None):
    if command not in ('preprocess', 'compile', 'assemble', 'archive', 'link', 'build'):
        raise ValueError('unsupported build command')
    project, data = load_project(project)
    base = project.parent
    inputs = [project] + [(base / s['path']).resolve() for s in data['sources']]
    inputs += [(base / p).resolve() for p in data.get('libraries', [])]
    for directory in data.get('includes', []):
        folder = (base / directory).resolve()
        if not folder.is_dir():
            raise ValueError('missing include directory: ' + str(folder))
    # Validate input existence before creating staging or publishing anything.
    identities = {str(p): sha(p.read_bytes()) for p in inputs}
    parent = Path(work).resolve() if work else Path(output).resolve().parent
    parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='s760-project-', dir=parent))
    modules = []
    artifacts = {}
    tool_records = {}
    class TrackedExpansion(Expander):
        def file(self, path, *args, **kwargs):
            path = Path(path).resolve()
            identities[str(path)] = sha(path.read_bytes())
            return super().file(path, *args, **kwargs)
    def dependencies(directory):
        # Clang's Make depfile uses native backslashes on Windows and escapes
        # whitespace with a backslash. Do not use shell parsing on Windows paths.
        import re
        text = (directory / 'module.d').read_text(encoding='utf-8').replace('\\\n', '')
        names = re.split(r'(?<!\\)\s+', text.split(':', 1)[1].strip())
        for name in names:
            path = Path(name.replace('\\ ', ' ').replace('\\#', '#').replace('$$', '$')).resolve()
            if path == directory / 'abi-check.h':
                continue
            identities[str(path)] = sha(path.read_bytes())
    for index, source in enumerate(data['sources']):
        path = (base / source['path']).resolve()
        language = source['language']
        name = f'{index:04d}'
        if language in ('c', 'c++'):
            result = compile_source(path, staging / name, language=language,
                optimization=data.get('optimization', 'O0'),
                includes=[base / p for p in data.get('includes', [])],
                defines=data.get('defines', []), preprocess=command == 'preprocess')
            dependencies(staging / name)
            if command == 'preprocess':
                artifacts['preprocessed/' + name + '.i'] = result.read_bytes()
                continue
            record = json.loads(result.record.read_bytes())
            tool_records[name] = {k: record[k] for k in ('tools', 'sysroot_manifest_sha256', 'sysroot_files', 'abi_contract_sha256', 'abi_layout_sha256', 'language', 'optimization')}
            module = result.module
            artifacts['assembly/' + name + '.asm'] = result.assembly.read_bytes()
            # Generated assembly diagnostics use a stable artifact-relative name.
            # C/C++ .file/.loc entries retain their original source paths.
            document = objects.document(module)
            def stable(value):
                if isinstance(value, str):
                    return value.replace(str(result.assembly), 'assembly/' + name + '.asm')
                if isinstance(value, list):
                    return [stable(v) for v in value]
                if isinstance(value, dict):
                    return {k: stable(v) for k, v in value.items()}
                return value
            module = objects.ingest(stable(document))
        elif language == 'assembly':
            lines = TrackedExpansion([base / p for p in data.get('includes', [])]).file(path)
            if command == 'preprocess':
                artifacts['assembly/' + name + '.asm'] = ('\n'.join(line.text for line in lines) + '\n').encode('utf-8')
                continue
            module = Assembler().assemble(path, [base / p for p in data.get('includes', [])])
        else:
            if command == 'preprocess':
                raise ValueError('cannot preprocess an object source')
            module = objects.read_object(path)
        modules.append(module)
        artifacts['objects/' + name + '.s76o'] = objects.dumps(module)
    if command == 'archive':
        artifacts['library.s76a'] = archives.dumps(archives.StaticArchive('project', tuple((str(i), m) for i, m in enumerate(modules))))
    elif command in ('link', 'build'):
        modules += [archives.read_archive(base / p) for p in data.get('libraries', [])]
        layout = parse_layout(data['layout'], project_dir=base)
        located = Linker().link(modules, layout)
        mapping = json.loads(build_map_json(located))
        for field, limit in data.get('memory_budgets', {}).items():
            used = sum(s[field] for s in mapping['sections'])
            if used > limit:
                raise ValueError(f'{field} memory budget exceeded: {used} > {limit}')
        artifacts['build.map'] = build_map_text(located).encode('utf-8')
        artifacts['build.map.json'] = canonical(mapping)
        artifacts['source-map.json'] = canonical({k: mapping[k] for k in ('sources', 'symbols', 'unwind', 'sections')})
        if command == 'build':
            emitter = Emitter()
            image = emitter.emit_os_disk(located, layout) if layout.target == 'os_disk' else emitter.emit_boot_rom(located, layout)
            artifacts['image.img' if layout.target == 'os_disk' else 'image.bin'] = image
    if any(sha(Path(p).read_bytes()) != expected for p, expected in identities.items()):
        raise ValueError('build input changed during compilation')
    implementation = {str(p): sha(p.read_bytes()) for p in Path(__file__).parent.glob('*.py')}
    return publish(output, artifacts, dict(project=data, inputs=identities, command=command, tools=tool_records, implementation=implementation),
                   project_dir=base, protected=[Path(p) for p in identities])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['preprocess', 'compile', 'assemble', 'archive', 'link', 'build', 'map', 'qualify', 'disassemble', 'trace', 'migrate'])
    parser.add_argument('project', type=Path)
    parser.add_argument('-o', '--output', type=Path, required=True)
    parser.add_argument('--work', type=Path)
    parser.add_argument('--records', nargs='*', default=[])
    parser.add_argument('--gate', action='append', default=[])
    parser.add_argument('--trace', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'migrate':
            if args.output.suffix.lower() != '.json':
                raise ValueError('migration output must be a new .json file')
            layout = json.loads(args.project.read_text(encoding='utf-8'))
            layout.setdefault('profile', 'legacy-flat-preload')
            layout.setdefault('entry', 'entry')
            parse_layout(layout, project_dir=args.project.parent)
            target, abi = objects.identity()
            from compiler.s760_os_build import _source_files, _include_dirs
            legacy_sources = _source_files(args.project.parent)
            data = dict(schema_version=2, target_id=target, abi_id=abi, layout=layout,
                        sources=[dict(language='object' if p.suffix.lower() == '.s76o' else 'assembly', path=str(p.resolve()))
                                 for p in legacy_sources if p.suffix.lower() != '.s76a'],
                        libraries=[str(p.resolve()) for p in legacy_sources if p.suffix.lower() == '.s76a'],
                        includes=[str(p.resolve()) for p in _include_dirs(args.project.parent)])
            # Migration writes a new document exclusively; never replaces input.
            with args.output.open('x', encoding='utf-8') as stream:
                stream.write(canonical(data).decode('utf-8'))
        elif args.command == 'trace':
            from compiler.s760_trace import decode
            if args.trace is None:
                raise ValueError('--trace is required')
            print(json.dumps(decode(args.output, json.loads(args.trace.read_bytes())), indent=2))
        elif args.command == 'disassemble':
            import pypcode
            path, manifest = current(args.output)
            mapping = json.loads((path / 'build.map.json').read_bytes())
            image = (path / ('image.img' if 'image.img' in manifest['files'] else 'image.bin')).read_bytes()
            decoder = pypcode.Context('MCS96:LE:16:default')
            for section in mapping['sections']:
                if section['kind'] != 'code' or not section['initialized']:
                    continue
                print(section['name'], section['context'])
                start = section['file_offset']
                for instruction in decoder.disassemble(image[start:start + section['initialized']], base_address=section['logical']).instructions:
                    print(f'{instruction.addr.offset:04x}: {instruction.mnem} {instruction.body}')
        elif args.command == 'map':
            path, _ = current(args.output)
            print((path / 'build.map').read_text(encoding='utf-8'))
        elif args.command == 'qualify':
            from compiler.s760_qualify_toolchain import main as qualify
            _, config = load_project(args.project)
            profile = config.get('qualification', {})
            selected = args.gate or profile.get('gates', [])
            return qualify(['--records', *args.records, '--level', profile.get('level', 'native')] +
                           [v for gate in selected for v in ('--gate', gate)] +
                           [v for cap in profile.get('capabilities', []) for v in ('--require', cap)])
        else:
            print(build(args.project, args.output, command=args.command, work=args.work))
        return 0
    except (ValueError, OSError, LinkError, BuildError, EmitError, LayoutValidationError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
