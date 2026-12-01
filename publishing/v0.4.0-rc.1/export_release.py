#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Stream exact editable projects to portable ZIPs without persistent duplicates.

Default validation is portable manifest validation. --verify-sources additionally
hashes the original local projects and their complete model/settings resources.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import stat
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_STORED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = HERE / 'release-manifest.json'
DESIGNS = {'acanthus-gallery', 'botanical-garland', 'canted-octagon',
           'cushion-cartouche', 'floral-corners', 'landscape-oval',
           'portrait-oval', 'segmental-arch'}
BLOCK = 1024 * 1024
PLATFORM_ASSET = 'Floral-Instax-Frames-v0.4.0-rc.1-Community-3MF.zip'
PART_DESIGNS = {1: {'acanthus-gallery', 'botanical-garland', 'canted-octagon', 'cushion-cartouche'},
                2: {'floral-corners', 'landscape-oval', 'portrait-oval', 'segmental-arch'}}
PART_ASSETS = {n: f'Floral-Instax-Frames-v0.4.0-rc.1-Community-Part-{n}.zip' for n in PART_DESIGNS}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stream_sha(source):
    result = hashlib.sha256()
    while chunk := source.read(BLOCK):
        result.update(chunk)
    return result.hexdigest()


def file_sha(path):
    with path.open('rb') as source:
        return stream_sha(source)


def safe_relative(name):
    p = PurePosixPath(name)
    return not p.is_absolute() and '..' not in p.parts and '\\' not in name


def validate_manifest():
    m = json.loads(MANIFEST.read_text())
    require(m['release'] == 'v0.4.0-rc.1', 'Wrong release')
    require(m['channel'] == 'experimental_digital_review', 'Release scope changed')
    require(m['physically_validated_pairs'] == 0 and not m['print_authorized']
            and not m['formal_prototype_or_publication_gate_granted_by_audit'],
            'Unsupported physical/formal approval claim')
    require(len(m['designs']) == 8 and {d['id'] for d in m['designs']} == DESIGNS,
            'Expected eight distinct renewed designs')
    total = 0
    for d in m['designs']:
        require({f['filename'] for f in d['files']} ==
                {'Front-Editable.3mf', 'Back-Editable.3mf'}, d['id'] + ': exact pair missing')
        require(len(d['files']) == 2, d['id'] + ': duplicate project')
        for f in d['files']:
            require(f['bytes'] > 0 and len(f['sha256']) == 64
                    and all(c in '0123456789abcdef' for c in f['sha256']), 'Invalid file identity')
            require(safe_relative(f['source_alias']) and safe_relative(f['source_path']), 'Unsafe source path')
            require(f['model_members'] and sum(x['triangle_records'] for x in f['model_members']) > 0,
                    d['id'] + ': actual editable mesh evidence missing')
            require(any(x['member'] == '3D/3dmodel.model' for x in f['model_members']), 'Missing 3MF root model')
            require(any(x['member'] == 'Metadata/project_settings.config' for x in f['process_metadata']),
                    'Missing project settings evidence')
            total += f['bytes']
    require(total == m['total_project_bytes'], 'Total project bytes mismatch')
    return m


def validate_project_structure(z, project):
    names = set(z.namelist())
    require({'[Content_Types].xml', '_rels/.rels', '3D/3dmodel.model',
             'Metadata/project_settings.config'}.issubset(names),
            str(project) + ': incomplete project container')
    root = ET.fromstring(z.read('3D/3dmodel.model'))
    ns = {'m': 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
    require(root.get('unit') == 'millimeter' and root.findall('m:build/m:item', ns),
            str(project) + ': missing millimetre build')
    for component in root.findall('.//m:component', ns):
        for attribute, value in component.attrib.items():
            if attribute.rsplit('}', 1)[-1] == 'path':
                resource = value.lstrip('/')
                require(safe_relative(resource) and resource in names,
                        str(project) + ': external/missing component resource ' + value)
    settings = json.loads(z.read('Metadata/project_settings.config'))
    require(settings.get('printer_model') == 'Bambu Lab P2S',
            str(project) + ': unexpected machine contract')


def validate_sources(m, selected=None):
    for key in ('source_audit', 'detailed_frozen_readback'):
        r = m[key]
        require(file_sha(ROOT / r['path']) == r['sha256'], key + ': audit changed')
    for d in selected if selected is not None else m['designs']:
        for key in ('handoff', 'source', 'config'):
            r = d[key]
            require(file_sha(ROOT / r['path']) == r['sha256'], d['id'] + ': ' + key + ' changed')
        for f in d['files']:
            p = ROOT / f['source_alias']
            require(p.resolve() == (ROOT / f['source_path']).resolve(), str(p) + ': alias retargeted')
            require(p.stat().st_size == f['bytes'] and file_sha(p) == f['sha256'], str(p) + ': identity changed')
            with ZipFile(p) as z:
                validate_project_structure(z, p)
                require(z.testzip() is None, str(p) + ': corrupt project')
                for x in f['model_members'] + f['process_metadata']:
                    require(z.getinfo(x['member']).file_size == x['bytes'], str(p) + ': resource size changed')
                    with z.open(x['member']) as source:
                        require(stream_sha(source) == x['sha256'], str(p) + ': model/settings changed')
            print('PASS exact editable project', d['id'], f['filename'])


def readme(d):
    proc = d['process']
    event = proc.get('first_black_TOP_mm', proc.get('black_first_native_layer_mm'))
    if event is None and proc.get('front_process', {}).get('color_sequence') == 'GraythroughTOP0.36;oneBlacktransitionat0.44':
        event = 0.44
    back_detail = next((x['selected_actual_settings'].get('layer_height') for f in d['files'] if f['filename'] == 'Back-Editable.3mf' for x in f['process_metadata']), None)
    back_text = f' The retained back project uses {back_detail} mm detail layers; preserve its own process.' if back_detail else ''
    event_text = (f' The frozen process records the first Black layer top at {event} mm.'
                  if event is not None else '')
    return (f"# {d['name']} — v0.4.0-rc.1\n\n"
            'Experimental digital review release. **0 renewed pairs physically validated.**\n'
            'These modern period-inspired designs are not authenticated antique reproductions.\n\n'
            'Open Front-Editable.3mf and its matching Back-Editable.3mf as projects in Bambu Studio. '
            'Both are full regular files; this package requires no repository links or external mesh files. '
            'Retain the complete objects, their positive parts, plate poses and settings.\n\n'
            'Intended front setup: Bambu Lab P2S, 0.4 mm nozzle, PLA, 0.20 mm first layer and 0.08 mm detail layers. '
            'Front: Gray from the bed through the completed mat/base, then one Black transition.' + event_text +
            ' Back: Black PLA.' + back_text + ' Supports, prime tower, raft and brim OFF. Do not copy the old v0.3.0 mat height.\n\n'
            '**Re-slice for your actual printer, firmware and filament before any print.** '
            'Some exact editable projects retain embedded machine-specific native Gcode; it is retained '
            'to preserve the audited project bytes and is not supplied as a validated physical print profile.\n\n'
            'Digital reviews cover exact frozen artifacts within their bounded scope. '
            'Physical fit, snap force, adhesion, bridge finish, surface/heat/material behavior remain untested. '
            'Do not interpret this release as a formal prototype-quality gate, minimum-size certificate, '
            'new production-intake qualification, or print authorization.\n\n'
            f"Design revision: {d['revision']}. SHA256SUMS identifies both exact projects. "
            'Use this matching back; do not combine with older release parts.\n')


def write_text(z, name, value):
    info = ZipInfo(name, date_time=(2026, 12, 1, 0, 0, 0))
    info.external_attr = (stat.S_IFREG | 0o644) << 16
    z.writestr(info, value.encode())


def platform_license():
    return ('Frame designs, models, renders and documentation: CC0 1.0 Universal.\n'
            'Source code is MIT; no source code is included in this archive.\n'
            'The dedication covers rights the contributor can waive; no third-party rights are waived.\n'
            'Printer/process settings are configuration data, not Bambu Studio software.\n\n'
            + (ROOT / 'LICENSE').read_text())


def platform_readme():
    return ('Floral Instax Frames v0.4.0-rc.1 — experimental digital review\n\n'
            '0 renewed pairs physically validated. These are modern period-inspired designs.\n'
            'Each named folder contains the exact editable Front and matching Back project,\n'
            'its README.txt and SHA256SUMS.txt. Read those before use.\n'
            'Open projects in Bambu Studio and re-slice for the actual printer and filament.\n'
            'Some exact projects retain embedded machine-specific Gcode; it is not a validated physical print profile.\n'
            'Intended front: P2S0.4, PLA, 0.20 mm first/0.08 mm detail, Gray through mat/base then one Black transition.\n'
            'Back Black, retaining its own project settings. Supports/tower/raft/brim OFF.\n'
            'Digital integrity and bounded reviews do not establish physical fit, snap force, adhesion or bridge finish.\n'
            'This release grants no print authorization or formal prototype quality approval.\n'
            'Root SHA256SUMS.txt covers all sixteen exact 3MF projects.\n'
            'release-manifest.txt retains the complete frozen digital artifact identities and scope.\n'
            'Models and documentation are CC0; source tooling is MIT. See LICENSE.txt.\n')


def part_readme(selected, part):
    if part is None:
        return platform_readme()
    return (platform_readme().replace('all sixteen exact 3MF projects',
                                     'the eight exact 3MF projects in this part')
            + f'\nCommunity archive Part {part} of 2. Download both parts for all eight designs.\n'
            + 'Included designs: ' + ', '.join(d['name'] for d in selected) + '.\n'
            + 'The release manifest describes the complete collection; this ZIP contains only the four designs listed above.\n')


def build(m, selected, output, aggregate, platform=False, part=None):
    output = output.expanduser().resolve()
    require(not output.is_relative_to(ROOT), 'Write release ZIPs outside the repository; storage is capped')
    output.mkdir(parents=True, exist_ok=True)
    maximum = sum(f['bytes'] for d in selected for f in d['files']) + 1024 * 1024
    require(shutil.disk_usage(output).free >= maximum + 16 * 1024 * 1024,
            f'Need {maximum} output bytes plus a 16 MiB free-space floor')
    name = PART_ASSETS[part] if part else PLATFORM_ASSET if platform else m['aggregate_asset'] if aggregate else selected[0]['asset']
    path = output / name
    require(not path.exists(), str(path) + ': already exists; choose a fresh output directory')
    try:
        with ZipFile(path, 'w', compression=ZIP_STORED, allowZip64=True) as z:
            for d in selected:
                prefix = d['id'] + '/' if aggregate else ''
                readme_name, sums_name = ('README.txt', 'SHA256SUMS.txt') if platform else ('README.md', 'SHA256SUMS')
                for f in d['files']:
                    info = ZipInfo(prefix + f['filename'], date_time=(2026, 12, 1, 0, 0, 0))
                    info.external_attr = (stat.S_IFREG | 0o644) << 16
                    h = hashlib.sha256()
                    with (ROOT / f['source_alias']).open('rb') as source, z.open(info, 'w', force_zip64=True) as dest:
                        while chunk := source.read(BLOCK):
                            h.update(chunk)
                            dest.write(chunk)
                    require(h.hexdigest() == f['sha256'], d['id'] + ': input changed while exporting')
                write_text(z, prefix + readme_name, readme(d))
                write_text(z, prefix + sums_name, ''.join(f"{f['sha256']}  {f['filename']}\n" for f in d['files']))
            write_text(z, 'release-manifest.txt' if platform else 'release-manifest.json', json.dumps(m, indent=2) + '\n')
            if platform:
                write_text(z, 'README.txt', part_readme(selected, part))
                write_text(z, 'LICENSE.txt', platform_license())
                write_text(z, 'SHA256SUMS.txt', ''.join(f"{f['sha256']}  {d['id']}/{f['filename']}\n" for d in selected for f in d['files']))
        verify_archive(m, path, selected)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    digest = file_sha(path)
    path.with_suffix(path.suffix + '.sha256').write_text(f'{digest}  {path.name}\n')
    print(json.dumps({'asset': str(path), 'bytes': path.stat().st_size, 'sha256': digest}))


def verify_archive(m, path, selected=None):
    with ZipFile(path) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) and all(safe_relative(n) for n in names), 'Unsafe or duplicate ZIP entries')
        require(z.testzip() is None, 'Corrupt exported archive')
        aggregate = any('/' in n for n in names)
        part = next((n for n, name in PART_ASSETS.items() if path.name == name), None)
        platform = path.name == PLATFORM_ASSET or part is not None
        readme_name, sums_name = ('README.txt', 'SHA256SUMS.txt') if platform else ('README.md', 'SHA256SUMS')
        manifest_name = 'release-manifest.txt' if platform else 'release-manifest.json'
        if platform:
            require(all(n.endswith(('.3mf', '.txt')) for n in names), 'Community archive permits only 3MF/TXT filenames')
        if selected is None:
            selected = [d for d in m['designs'] if d['id'] in PART_DESIGNS[part]] if part else m['designs'] if aggregate else [d for d in m['designs'] if d['asset'] == path.name]
        require(selected, 'Unknown asset filename')
        expected = {manifest_name}
        if platform:
            expected.update({'README.txt', 'LICENSE.txt', 'SHA256SUMS.txt'})
            require(z.read('README.txt').decode() == part_readme(selected, part), 'Root README differs')
            require(z.read('LICENSE.txt').decode() == platform_license(), 'License differs')
            require(z.read('SHA256SUMS.txt').decode() == ''.join(f"{f['sha256']}  {d['id']}/{f['filename']}\n" for d in selected for f in d['files']), 'Root checksums differ')
        for d in selected:
            prefix = d['id'] + '/' if aggregate else ''
            expected.update(prefix + n for n in ('Front-Editable.3mf', 'Back-Editable.3mf', readme_name, sums_name))
            for f in d['files']:
                n = prefix + f['filename']
                require(stat.S_ISREG(z.getinfo(n).external_attr >> 16), n + ': not regular bytes')
                require(z.getinfo(n).file_size == f['bytes'], n + ': length differs')
                with z.open(n) as source:
                    require(stream_sha(source) == f['sha256'], n + ': hash differs')
            require(z.read(prefix + readme_name).decode() == readme(d), 'README differs')
            require(z.read(prefix + sums_name).decode() == ''.join(f"{f['sha256']}  {f['filename']}\n" for f in d['files']), 'Checksum manifest differs')
        require(set(names) == expected, 'Unexpected or missing ZIP members')
        require(json.loads(z.read(manifest_name)) == m, 'Embedded release manifest differs')
    print('PASS portable archive', path.name)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--verify-sources', action='store_true')
    p.add_argument('--design', choices=sorted(DESIGNS) + ['all'])
    p.add_argument('--output', type=Path)
    p.add_argument('--platform', action='store_true', help='Community all-eight ZIP using only 3MF/TXT filenames')
    p.add_argument('--verify-archive', type=Path)
    p.add_argument('--part', choices=[1, 2], type=int, help='Four-design community archive below 256 MB')
    args = p.parse_args()
    m = validate_manifest()
    selected = m['designs'] if args.design in (None, 'all') else [d for d in m['designs'] if d['id'] == args.design]
    if args.part:
        require(args.platform and args.design == 'all', '--part requires --platform --design all')
        selected = [d for d in m['designs'] if d['id'] in PART_DESIGNS[args.part]]
    if args.verify_sources:
        validate_sources(m, selected)
    if args.verify_archive:
        verify_archive(m, args.verify_archive)
    if args.output:
        require(args.design is not None, '--output requires --design <id|all>')
        validate_sources(m, selected)
        require(not args.platform or args.design == 'all', '--platform requires --design all')
        build(m, selected, args.output, args.design == 'all', args.platform, args.part)
    print('PASS v0.4.0-rc.1 manifest: eight digital pairs; physical validation 0')


if __name__ == '__main__':
    main()
