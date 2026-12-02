#!/usr/bin/env python3
"""Stream the RC2 exact unchanged fronts and repaired backs into portable ZIPs.

No mesh conversion, printer operation, upload, source mutation or bulk staging.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import shutil
import stat
import subprocess
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_STORED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = HERE / 'release-manifest.json'
VERSION = 'v0.4.0-rc.2'
BLOCK = 1024 * 1024
LIMIT = 256_000_000


def require(value, message):
    if not value:
        raise ValueError(message)


def stream_sha(stream):
    h = hashlib.sha256()
    while chunk := stream.read(BLOCK):
        h.update(chunk)
    return h.hexdigest()


def file_sha(path):
    with Path(path).open('rb') as stream:
        return stream_sha(stream)


def safe(name):
    p = PurePosixPath(name)
    return not p.is_absolute() and '..' not in p.parts and '\\' not in name


def manifest():
    m = json.loads(MANIFEST.read_text())
    require(m['release'] == VERSION and m['channel'] == 'digital_prerelease', 'Wrong release identity')
    require(len(m['designs']) == 8 and len({d['id'] for d in m['designs']}) == 8, 'Expected eight unique designs')
    require(not m['physical_fit_verified'] and not m['print_started'], 'Unsupported physical/print claim')
    require(sum(f['bytes'] for d in m['designs'] for f in d['files']) == m['total_project_bytes'], 'Wrong total')
    for d in m['designs']:
        require(len(d['files']) == 2 and {f['filename'] for f in d['files']} == {'Front-Editable.3mf', 'Back-Editable.3mf'}, 'Missing exact pair')
        for f in d['files']:
            require(safe(f['source_path']) and len(f['sha256']) == 64 and f['bytes'] > 0, 'Invalid source identity')
    return m


def validate_project(z, f):
    names = z.namelist()
    require(len(names) == len(set(names)) and all(safe(n) for n in names), 'Unsafe project members')
    require({'[Content_Types].xml', '_rels/.rels', '3D/3dmodel.model', 'Metadata/project_settings.config'} <= set(names), 'Incomplete editable project')
    require(z.testzip() is None, 'Corrupt editable project')
    ns = {'m': 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
    model = ET.fromstring(z.read('3D/3dmodel.model'))
    require(model.get('unit') == 'millimeter' and model.findall('m:build/m:item', ns), 'Missing millimetre build')
    for component in model.findall('.//m:component', ns):
        for attr, value in component.attrib.items():
            if attr.rsplit('}', 1)[-1] == 'path':
                require(safe(value.lstrip('/')) and value.lstrip('/') in names, 'Missing component resource')
    settings = json.loads(z.read('Metadata/project_settings.config'))
    for key, value in f['settings'].items():
        require(settings.get(key) == value, 'Project setting changed: ' + key)
    require(settings['printer_model'] == 'Bambu Lab P2S' and settings['nozzle_diameter'] == ['0.4'], 'Unexpected printer contract')


def validate_sources(m, selected):
    h = m['handoff']
    require(file_sha(ROOT / h['path']) == h['sha256'], 'Current repaired handoff changed')
    handoff = json.loads((ROOT / h['path']).read_text())
    actual = {d['design_id']: d for d in handoff['designs']}
    for d in selected:
        for f in d['files']:
            source = actual[d['id']]['front']['project'] if f['filename'].startswith('Front') else actual[d['id']]['back_editable']
            require(source['sha256'] == f['sha256'], 'Not the current handoff artifact')
            p = ROOT / f['source_path']
            require(p.stat().st_size == f['bytes'] and file_sha(p) == f['sha256'], 'Changed source: ' + str(p))
            with ZipFile(p) as z:
                validate_project(z, f)
            print('PASS exact editable project', d['id'], f['filename'])


def design_readme(d):
    return (f"{d['name']} — {VERSION}\n\n"
            'Open Front-Editable.3mf and its matching Back-Editable.3mf as projects in Bambu Studio. '
            'The visible front is unchanged; this back restores photo slide-in/out with the back permanently glued on. '
            f"Photo entry: {d['entry_side']}, viewed from the front. "
            f"Back estimate on P2S: {d['back_print_time']}, {d['back_filament_grams']} g PLA.\n\n"
            'Preserved P2S 0.4 mm setup: PLA; front 0.20 mm first layer / 0.08 mm detail; back 0.20 mm. '
            'Supports, prime tower, raft and brim OFF. Front gray from the bed through the completed mat/base, '
            'then black; back black. Gold/white presentation renders do not change the embedded gray/black setup. '
            'Remap filament slots to your actual loaded PLA. Keep normal and negative parts and their plate poses intact.\n\n'
            'Re-slice for your printer and filament. These exact projects target P2S; no other printer Gcode is qualified. '
            'Some front projects retain embedded P2S toolpaths because their bytes are preserved. '
            'The repaired backs passed focused digital loading/toolpath checks; physical fit, spring force, glue strength '
            'and surface finish remain to be prototype-tested.\n\n'
            'Dry fit before gluing. Keep glue out of the photo channel, spring/snap slots and magnet pockets. '
            'Insert the photo after glue cures. Do not substitute older RC1 backs. '
            + ('Acanthus uses two locating snaps plus permanent glue. ' if d['id'] == 'acanthus-gallery' else '')
            + ('For Botanical, slide fully to its existing stop; the measured image registration is 0.10 mm right of the earlier test model. ' if d['id'] == 'botanical-garland' else '')
            + '\n\nModels and documentation: CC0 1.0. Modern period-inspired designs. See LICENSE.txt.\n')


def collection_readme(selected):
    return (f'Floral Instax Frames {VERSION}\n\n'
            'Eight preserved ornamental fronts with corrected matching slide-in backs. '
            'Each design folder contains its exact editable front/back pair, assembly and P2S settings guide, '
            'and SHA256 checksums. The backs are digitally checked; physical prototype fit is pending.\n\n'
            'Use each matching pair, retain its project settings, remap loaded PLA and re-slice. '
            'P2S 0.4 mm is the recorded printer. Other machines need their own reslice and validation; '
            'no fabricated cross-printer presets or Gcode are supplied. '
            'The visible fronts were not regenerated.\n\n'
            'Included designs: ' + ', '.join(d['name'] for d in selected) + '.\n'
            'Each community part is independently usable; obtain both parts for all eight.\n')


def info(name):
    z = ZipInfo(name, (2026, 12, 3, 0, 0, 0))
    z.external_attr = (stat.S_IFREG | 0o644) << 16
    return z


def write_text(z, name, text):
    z.writestr(info(name), text.encode())


def name_for(selected, community, part):
    base = 'Floral-Instax-Frames-' + VERSION
    return base + (f'-Community-Part-{part}' if part else '-Editable-3MF' if len(selected) == 8 else '-' + selected[0]['id']) + '.zip'


def build_presets(output):
    folder = HERE / 'printer-presets'
    matrix = json.loads((folder / 'PRESET-MATRIX.json').read_text())
    for row in matrix['profiles']:
        require(file_sha(folder / row['file']) == row['sha256'], 'Preset adapter changed')
        preset = json.loads((folder / row['file']).read_text())
        require(preset['inherits'] == row['inherits'] and preset['compatible_printers'] == [row['printer']], 'Preset machine/inheritance changed')
        require(not any('gcode' in key or 'temperature' in key for key in preset), 'Process adapter must not carry P2S Gcode/heat settings')
    output = output.expanduser().resolve()
    require(not output.is_relative_to(ROOT), 'Write disposable ZIP outside repo')
    sys.path.insert(0, str(ROOT / 'source'))
    from frame_storage_budget import check_budget
    check_budget(reserve_bytes=1024 * 1024)
    output.mkdir(parents=True, exist_ok=True)
    path = output / ('Floral-Instax-Frames-' + VERSION + '-Printer-Presets.zip')
    require(not path.exists(), 'Preset ZIP already exists')
    files = sorted(folder.glob('*.json')) + [folder / 'README.txt']
    with ZipFile(path, 'w', compression=ZIP_STORED) as z:
        for f in files:
            z.writestr(info(f.name), f.read_bytes())
        write_text(z, 'LICENSE.txt', (ROOT / 'LICENSE').read_text())
    with ZipFile(path) as z:
        require(z.testzip() is None, 'Corrupt preset ZIP')
        for f in files:
            require(hashlib.sha256(z.read(f.name)).hexdigest() == file_sha(f), 'Preset ZIP member changed')
    result = {'asset': str(path), 'bytes': path.stat().st_size, 'sha256': file_sha(path), 'profiles': len(matrix['profiles']), 'qualification': 'process adapters only', 'verified': True}
    path.with_suffix('.zip.sha256').write_text(result['sha256'] + '  ' + path.name + '\n')
    print(json.dumps(result))


def verify_archive(path, m, selected=None):
    with ZipFile(path) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) and all(safe(n) for n in names), 'Unsafe/duplicate exported members')
        require(z.testzip() is None, 'Corrupt release ZIP')
        embedded = json.loads(z.read('release-manifest.txt' if 'release-manifest.txt' in names else 'release-manifest.json'))
        require(embedded == m, 'Archive manifest changed')
        selected = selected or [d for d in m['designs'] if d['id'] + '/Front-Editable.3mf' in names]
        require(selected, 'No exact pairs in archive')
        expected_projects = {d['id'] + '/' + f['filename'] for d in selected for f in d['files']}
        require({n for n in names if n.endswith('.3mf')} == expected_projects, 'Extra/missing editable project')
        for d in selected:
            for f in d['files']:
                member = d['id'] + '/' + f['filename']
                require(z.getinfo(member).file_size == f['bytes'], 'Wrong exported size')
                with z.open(member) as stream:
                    require(stream_sha(stream) == f['sha256'], 'Wrong exported project SHA')
                # Each source was inspected as an editable project before streaming;
                # exact SHA equality proves all nested bytes survived export unchanged.
        if 'release-manifest.txt' in names:
            require(all(n.endswith(('.3mf', '.txt')) for n in names), 'Community ZIP has unsupported member extension')
            require(Path(path).stat().st_size < LIMIT, 'Community archive exceeds 256 MB')
    return {'asset': str(path), 'bytes': Path(path).stat().st_size, 'sha256': file_sha(path), 'designs': [d['id'] for d in selected], 'verified': True}


def build(m, selected, output, part):
    output = output.expanduser().resolve()
    require(not output.is_relative_to(ROOT), 'Write disposable release archives outside the repository')
    maximum = sum(f['bytes'] for d in selected for f in d['files']) + 1024 * 1024
    sys.path.insert(0, str(ROOT / 'source'))
    from frame_storage_budget import check_budget
    lease_path = HERE / 'RAM-RELEASE-LEASE.json'
    ram_lease = None
    if lease_path.exists():
        ram_lease = json.loads(lease_path.read_text()).get('new_release_RAM_lease')
    if ram_lease and output.is_relative_to(Path(ram_lease['mount'])):
        mount = Path(ram_lease['mount'])
        require(os.path.ismount(mount), 'RAM release mount is unavailable')
        device = plistlib.loads(subprocess.check_output(['diskutil', 'info', '-plist', str(mount)]))['DeviceNode']
        images = plistlib.loads(subprocess.check_output(['hdiutil', 'info', '-plist']))['images']
        require(any(im.get('image-path', '').startswith('ram://') and any(e.get('dev-entry') == device for e in im.get('system-entities', [])) for im in images), 'Release lease is not an actual RAM disk')
        existing = sum(p.stat().st_size for p in output.rglob('*') if p.is_file()) if output.exists() else 0
        require(existing + maximum <= ram_lease['maximum_output_bytes'], 'RAM lease output limit exceeded')
        require(shutil.disk_usage(mount).free >= maximum + ram_lease['minimum_remaining_free_bytes'], 'RAM lease free-space floor exceeded')
        # Persistent sources remain under the ordinary workspace cap; the
        # separately leased, verified RAM output does not allocate hard-disk bytes.
        check_budget(reserve_bytes=1024 * 1024)
    else:
        check_budget(reserve_bytes=maximum)
    output.mkdir(parents=True, exist_ok=True)
    require(shutil.disk_usage(output).free > maximum + 16 * BLOCK, 'Not enough space for one archive')
    path = output / name_for(selected, bool(part), part)
    require(not path.exists(), 'Archive already exists; verify it or remove the disposable copy first')
    try:
        with ZipFile(path, 'w', compression=ZIP_STORED, allowZip64=True) as z:
            for d in selected:
                prefix = d['id'] + '/'
                for f in d['files']:
                    with (ROOT / f['source_path']).open('rb') as src, z.open(info(prefix + f['filename']), 'w', force_zip64=True) as dst:
                        h = hashlib.sha256()
                        while chunk := src.read(BLOCK):
                            h.update(chunk)
                            dst.write(chunk)
                    require(h.hexdigest() == f['sha256'], 'Source changed while streaming')
                write_text(z, prefix + 'README.txt', design_readme(d))
                write_text(z, prefix + 'SHA256SUMS.txt', ''.join(f"{f['sha256']}  {f['filename']}\n" for f in d['files']))
            write_text(z, 'README.txt', collection_readme(selected))
            write_text(z, 'LICENSE.txt', (ROOT / 'LICENSE').read_text())
            write_text(z, 'SHA256SUMS.txt', ''.join(f"{f['sha256']}  {d['id']}/{f['filename']}\n" for d in selected for f in d['files']))
            write_text(z, 'release-manifest.txt' if part else 'release-manifest.json', json.dumps(m, indent=2) + '\n')
        result = verify_archive(path, m, selected)
        path.with_suffix('.zip.sha256').write_text(result['sha256'] + '  ' + path.name + '\n')
        print(json.dumps(result))
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    choice = p.add_mutually_exclusive_group()
    choice.add_argument('--design')
    choice.add_argument('--all', action='store_true')
    choice.add_argument('--platform-part', type=int, choices=(1, 2))
    choice.add_argument('--preset-pack', action='store_true')
    p.add_argument('--output', type=Path, help='Directory outside repo; creates only one ZIP per invocation')
    p.add_argument('--verify-sources', action='store_true')
    p.add_argument('--verify-archive', type=Path)
    a = p.parse_args()
    if a.preset_pack:
        require(a.output, '--preset-pack requires --output')
        build_presets(a.output)
        return
    m = manifest()
    selected = m['designs']
    if a.design:
        selected = [d for d in selected if d['id'] == a.design]
        require(len(selected) == 1, 'Unknown design')
    if a.platform_part:
        selected = [d for d in selected if d['id'] in m['community_parts'][str(a.platform_part)]]
    if a.verify_archive:
        print(json.dumps(verify_archive(a.verify_archive, m)))
        return
    if a.verify_sources or a.output:
        validate_sources(m, selected)
    if a.output:
        require(a.design or a.all or a.platform_part, 'Choose --design, --all or --platform-part')
        build(m, selected, a.output, a.platform_part)
    else:
        print(json.dumps({'release': VERSION, 'designs': len(m['designs']), 'total_project_bytes': m['total_project_bytes'], 'manifest_valid': True}))


if __name__ == '__main__':
    main()
