#!/usr/bin/env python3
"""Transparent macOS compression of quiescent, unique-size text evidence.

No logical files or bytes are removed. Duplicate-size groups are skipped to
avoid expanding shared APFS clone storage. No printer or network operations.

This separate text-evidence adapter preserves the raw adapter used by older
reports. Files remain ordinary readable files at the same paths with exact
logical bytes; only transparent macOS storage changes.
"""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import shutil
import stat
import subprocess
import time


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(8*1024*1024), b''):
            h.update(b)
    return h.hexdigest()


def attr_names(p):
    return subprocess.check_output(['/usr/bin/xattr', str(p)], text=True).splitlines()


def attrs(p):
    return {n: subprocess.check_output(['/usr/bin/xattr', '-px', n, str(p)]) for n in attr_names(p)
            if n not in {'com.apple.decmpfs', 'com.apple.ResourceFork'}}


def allocated(p):
    return int(subprocess.check_output(['du', '-k', str(p)], text=True).split()[0])*1024


def run(root, report, age_minutes):
    root, report = root.resolve(), report.resolve()
    if report.exists():
        raise ValueError('Preserve existing reports.')
    groups = {}
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in {'.git', '.venv', 'node_modules', '__pycache__'}]
        for name in files:
            p = Path(base)/name
            if p.suffix.lower() not in {'.wkt', '.json', '.txt', '.log'} or p.is_symlink():
                continue
            s = p.stat()
            if stat.S_ISREG(s.st_mode):
                groups.setdefault(s.st_size, []).append(p)
    now = time.time()
    rows = []
    before_free = shutil.disk_usage(root).free
    def checkpoint(status):
        result = {'status': status, 'rows': rows, 'method': __doc__,
                  'age_minutes': age_minutes,
                  'file_allocated_bytes_saved': sum(r['before_allocated_bytes']-r['after_allocated_bytes'] for r in rows),
                  'volume_free_bytes_before': before_free,
                  'volume_free_bytes_after': shutil.disk_usage(root).free,
                  'volume_limit': 'Background volume activity and APFS sharing can affect free-space deltas.',
                  'producer': {'path': str(Path(__file__).resolve()), 'sha256': sha(Path(__file__))},
                  'updated_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
        report.parent.mkdir(parents=True, exist_ok=True)
        journal = report.with_suffix(report.suffix+'.tmp')
        journal.write_text(json.dumps(result, indent=2)+'\n')
        os.replace(journal, report)
        return result
    checkpoint('IN_PROGRESS_NO_LOGICAL_FILES_REMOVED')
    for size, ps in groups.items():
        if len(ps) != 1 or size < 4*1024*1024:
            continue
        p = ps[0]
        s = p.stat()
        if (now-s.st_mtime < age_minutes*60 or s.st_nlink != 1 or
                s.st_uid != os.getuid() or s.st_flags != 0 or
                'com.apple.ResourceFork' in attr_names(p)):
            continue
        tmp = p.with_name('.'+p.name+'.transparent-compression-'+str(os.getpid()))
        if tmp.exists():
            raise ValueError('Unexpected temporary file: '+str(tmp))
        h, original_attrs, old_allocated = sha(p), attrs(p), allocated(p)
        try:
            subprocess.run(['/usr/bin/ditto', '--hfsCompression', '--noclone', str(p), str(tmp)], check=True)
            t, current = tmp.stat(), p.stat()
            if ((current.st_ino, current.st_size, current.st_mtime_ns) !=
                    (s.st_ino, s.st_size, s.st_mtime_ns)):
                raise ValueError('Source changed concurrently: '+str(p))
            if sha(tmp) != h or sha(p) != h:
                raise ValueError('Bytes differ: '+str(p))
            if ((t.st_size, t.st_mode, t.st_uid, t.st_gid, t.st_mtime_ns) !=
                    (s.st_size, s.st_mode, s.st_uid, s.st_gid, s.st_mtime_ns) or
                    attrs(tmp) != original_attrs):
                rows.append({'path': str(p), 'sha256': h, 'logical_bytes': size,
                             'before_allocated_bytes': old_allocated,
                             'after_allocated_bytes': old_allocated, 'applied': False,
                             'reason': 'SKIP_COPY_METADATA_DIFFERS_ORIGINAL_UNCHANGED'})
                checkpoint('IN_PROGRESS_NO_LOGICAL_FILES_REMOVED')
                continue
            new_allocated = allocated(tmp)
            applied = bool(t.st_flags & 0x20) and new_allocated < old_allocated
            if applied:
                os.replace(tmp, p)
                if sha(p) != h:
                    raise ValueError('Post-replacement hash differs.')
            rows.append({'path': str(p), 'sha256': h, 'logical_bytes': size,
                         'before_allocated_bytes': old_allocated,
                         'after_allocated_bytes': new_allocated if applied else old_allocated,
                         'applied': applied})
            checkpoint('IN_PROGRESS_NO_LOGICAL_FILES_REMOVED')
            if len(rows) % 20 == 0:
                print(json.dumps({'checked': len(rows), 'file_allocated_bytes_saved':
                    sum(r['before_allocated_bytes']-r['after_allocated_bytes'] for r in rows)}), flush=True)
        finally:
            if tmp.exists():
                tmp.unlink()
    result = checkpoint('COMPLETE_PATHS_BYTES_AND_METADATA_RETAINED')
    print(json.dumps({'report': str(report), 'files_checked': len(rows),
                      'file_allocated_bytes_saved': result['file_allocated_bytes_saved']}), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--report', type=Path, required=True)
    p.add_argument('--older-minutes', type=float, default=30)
    a = p.parse_args()
    if not a.older_minutes >= 30:
        p.error('Quiescence window must be at least30 minutes.')
    run(a.root, a.report, a.older_minutes)
