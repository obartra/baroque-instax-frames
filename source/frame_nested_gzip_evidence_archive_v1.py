#!/usr/bin/env python3
"""Losslessly retain evidence member bytes without nesting compressed streams.

No geometry is interpreted. A gzip member is unpacked only when this runtime's
explicit deterministic gzip recipe reproduces EVERY original byte. Otherwise its
original bytes are stored. The completed archive is read back against the source
ZIP before any success record is written. ZIP wrapper byte identity is not claimed.
"""
import argparse
import gzip
import hashlib
import io
import json
import lzma
from pathlib import Path
import sys
import tarfile
import zipfile
import zlib


def sha(b):
    return hashlib.sha256(b).hexdigest()


def add(t, name, data):
    i = tarfile.TarInfo(name)
    i.size = len(data)
    i.mtime = 0
    t.addfile(i, io.BytesIO(data))


def encode(blob):
    if blob[:2] == b'\x1f\x8b':
        plain = gzip.decompress(blob)
        rebuilt = gzip.compress(plain, compresslevel=9, mtime=0)
        if rebuilt == blob:
            return plain, 'gzip-compresslevel9-mtime0-exact'
    return blob, 'original-bytes'


def decode(blob, kind):
    if kind == 'gzip-compresslevel9-mtime0-exact':
        return gzip.compress(blob, compresslevel=9, mtime=0)
    if kind != 'original-bytes':
        raise ValueError('Unknown storage encoding')
    return blob


def main(source, output, cap):
    if output.exists():
        raise ValueError('No overwriting or automatic retry')
    output.parent.mkdir(parents=True, exist_ok=True)
    records = []
    source_sha = sha(source.read_bytes())
    with zipfile.ZipFile(source) as z, lzma.open(output, 'wb', preset=6) as x:
        with tarfile.open(fileobj=x, mode='w|') as t:
            for n, info in enumerate(z.infolist()):
                original = z.read(info)
                saved, kind = encode(original)
                name = 'payload/%06d' % n
                add(t, name, saved)
                records.append({'index': n, 'source_name': info.filename,
                                'payload': name, 'encoding': kind,
                                'original_sha256': sha(original),
                                'original_bytes': len(original),
                                'payload_sha256': sha(saved),
                                'payload_bytes': len(saved)})
                if output.stat().st_size > cap:
                    raise ValueError('Measured archive bound exceeded; preserve partial')
            manifest = {'schema_version': 1, 'source_zip_sha256': source_sha,
                        'source_path': str(source), 'member_count': len(records),
                        'python': sys.version, 'zlib_runtime': zlib.ZLIB_RUNTIME_VERSION,
                        'gzip_recipe': {'compresslevel': 9, 'mtime': 0},
                        'source_zip_wrapper_identity_claimed': False,
                        'records': records}
            add(t, 'MANIFEST.json', json.dumps(manifest, separators=(',', ':')).encode())
    if output.stat().st_size > cap:
        raise ValueError('Final archive bound exceeded; preserve partial')
    with zipfile.ZipFile(source) as z, tarfile.open(output, mode='r:xz') as t:
        infos = z.infolist()
        for rec in records:
            saved = t.extractfile(rec['payload']).read()
            assert sha(saved) == rec['payload_sha256']
            original = decode(saved, rec['encoding'])
            assert original == z.read(infos[rec['index']])
            assert sha(original) == rec['original_sha256']
        restored_manifest = json.loads(t.extractfile('MANIFEST.json').read())
        assert restored_manifest == manifest
        assert len(t.getmembers()) == len(records) + 1
    result = {'status': 'ALL_ORIGINAL_MEMBER_BYTES_EXACT_READBACK',
              'source_zip': str(source), 'source_zip_sha256': source_sha,
              'archive': str(output), 'archive_sha256': sha(output.read_bytes()),
              'archive_bytes': output.stat().st_size,
              'member_count': len(records),
              'unpacked_gzip_members': sum(r['encoding'] != 'original-bytes' for r in records),
              'python': sys.version, 'zlib_runtime': zlib.ZLIB_RUNTIME_VERSION,
              'source_zip_wrapper_identity_claimed': False,
              'numeric_or_geometry_recomputation': False}
    output.with_suffix(output.suffix + '.proof.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--archive-cap-bytes', required=True, type=int)
    a = p.parse_args()
    main(a.source, a.output, a.archive_cap_bytes)
