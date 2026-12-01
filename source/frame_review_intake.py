#!/usr/bin/env python3
"""Whitelist a views-only critic intake; keep producer provenance separately.

Does not inspect image quality or grant approval. Labels inside images and prior
reviewer knowledge still need separate disclosure.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from PIL import Image, __version__ as pillow_version


def binding(item, base):
    path = Path(item['path'])
    path = (path if path.is_absolute() else base / path).resolve()
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError('Expected nonempty file: ' + str(path))
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != item['sha256']:
        raise ValueError('Stale input: ' + str(path))
    return {'path': str(path), 'sha256': actual}


def prepare(manifest, subject_key, images_key, output):
    manifest, output = Path(manifest).resolve(), Path(output).resolve()
    data = json.loads(manifest.read_text())
    subject = binding(data[subject_key], manifest.parent)
    images = []
    for item in data[images_key]:
        image = binding(item, manifest.parent)
        if Path(image['path']).suffix.lower() not in ('.png', '.jpg', '.jpeg', '.webp'):
            raise ValueError('Expected image input')
        with Image.open(image['path']) as decoded:
            if decoded.format not in ('PNG', 'JPEG', 'WEBP'):
                raise ValueError('Unexpected actual image format')
            decoded.verify()
        with Image.open(image['path']) as decoded:
            decoded.load()
            if min(decoded.size) <= 0:
                raise ValueError('Empty image dimensions')
        images.append(image)
    if not images:
        raise ValueError('Empty image intake')
    output.mkdir(parents=True, exist_ok=False)
    snapshot = output / 'producer'
    snapshot.mkdir()
    snapshot_code = snapshot / Path(__file__).name
    snapshot_code.write_bytes(Path(__file__).read_bytes())
    public = {'scope': 'Actual supplied images and exact subject only. No engineering '
                       'metrics, author verdicts, peer verdicts or original-packet link. '
                       'Image content and prior reviewer exposure are not sanitized.',
              'subject': subject, 'images': images, 'print_authorized': False}
    public_path = output / 'VIEWS-ONLY.json'
    public_path.write_text(json.dumps(public, indent=2) + '\n')
    provenance = {'original_manifest': binding({'path': str(manifest),
                  'sha256': hashlib.sha256(manifest.read_bytes()).hexdigest()}, manifest.parent),
                  'producer': binding({'path': str(snapshot_code),
                  'sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}, Path.cwd()),
                  'decoder': {'package': 'Pillow', 'version': pillow_version},
                  'subject_key': subject_key, 'images_key': images_key,
                  'public_intake': binding({'path': str(public_path),
                  'sha256': hashlib.sha256(public_path.read_bytes()).hexdigest()}, output),
                  'argv': [sys.executable, str(Path(__file__).resolve()), '--manifest', str(manifest),
                           '--subject-key', subject_key, '--images-key', images_key,
                           '--output', str(output)],
                  'routing': 'Root provenance only before visual freeze; do not supply as first-pass critic input.'}
    (output / 'ROOT-PROVENANCE.json').write_text(json.dumps(provenance, indent=2) + '\n')
    return provenance['public_intake']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--subject-key', required=True)
    parser.add_argument('--images-key', default='views')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.manifest, args.subject_key, args.images_key, args.output)))
