#!/usr/bin/env python3
"""Resume exact draft-release uploads sequentially, deleting verified scratch ZIPs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPO = 'obartra/baroque-instax-frames'
TAG = 'v0.4.0-rc.2'
SCRATCH = Path('/tmp/frame-rc2-upload')
REPORT = HERE / 'ASSET-UPLOAD-VERIFICATION.json'


def run(args):
    return subprocess.check_output(args, cwd=ROOT, text=True)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def release():
    # GitHub's by-tag endpoint excludes unpublished draft tags.
    candidates = json.loads(run(['gh', 'api', f'repos/{REPO}/releases?per_page=100']))
    matches = [r for r in candidates if r['tag_name'] == TAG]
    assert len(matches) == 1, 'Expected exactly one draft release'
    return matches[0]


def upload(path):
    wanted_sha, wanted_size = sha(path), path.stat().st_size
    remote = release()
    if not remote['draft']:
        raise ValueError('Release is no longer a draft; do not silently publish or mutate a public release')
    existing = [a for a in remote['assets'] if a['name'] == path.name]
    if not existing:
        print('UPLOAD', path.name, wanted_size, flush=True)
        subprocess.run(['gh', 'release', 'upload', TAG, '--repo', REPO, str(path)], cwd=ROOT, check=True)
    current = [a for a in release()['assets'] if a['name'] == path.name]
    assert len(current) == 1, 'Missing or duplicate remote asset'
    a = current[0]
    assert a['size'] == wanted_size and a['digest'] == 'sha256:' + wanted_sha, 'GitHub digest/size mismatch'
    return {'name': path.name, 'bytes': wanted_size, 'sha256': wanted_sha,
            'github_asset_id': a['id'], 'github_digest': a['digest'],
            'url': a['browser_download_url'], 'server_verified': True}


def main():
    manifest = json.loads((HERE / 'release-manifest.json').read_text())
    result = json.loads(REPORT.read_text()) if REPORT.exists() else {
        'release': TAG, 'repo': REPO, 'release_stays_draft': True,
        'source_manifest_sha256': sha(HERE / 'release-manifest.json'), 'assets': []}
    done = {a['name'] for a in result['assets']}
    SCRATCH.mkdir(exist_ok=True)
    jobs = [(d['id'], f'Floral-Instax-Frames-{TAG}-{d["id"]}.zip') for d in manifest['designs']]
    jobs.append(('presets', f'Floral-Instax-Frames-{TAG}-Printer-Presets.zip'))
    for design, name in jobs:
        if name in done and name + '.sha256' in done:
            print('RECORDED', name, flush=True)
            continue
        path = SCRATCH / name
        if not path.exists():
            args = ['--preset-pack'] if design == 'presets' else ['--design', design]
            subprocess.run([sys.executable, '-u', str(HERE / 'export_release.py'), *args, '--output', str(SCRATCH)], cwd=ROOT, check=True)
        if design != 'presets':
            subprocess.run([sys.executable, str(HERE / 'export_release.py'), '--verify-archive', str(path)], cwd=ROOT, check=True)
        for p in (path, path.with_suffix('.zip.sha256')):
            row = upload(p)
            result['assets'] = [a for a in result['assets'] if a['name'] != row['name']] + [row]
            REPORT.write_text(json.dumps(result, indent=2) + '\n')
        path.unlink()
        path.with_suffix('.zip.sha256').unlink()
        print('VERIFIED_AND_REMOVED', name, flush=True)
    print('DONE', len(result['assets']), 'server-verified assets; release remains draft', flush=True)


if __name__ == '__main__':
    main()
