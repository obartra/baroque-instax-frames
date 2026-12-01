#!/usr/bin/env python3
"""Transparent compression of quiescent NPY evidence; paths/bytes stay intact."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, stat, subprocess, time
from frame_factory_compress_raw_artifacts import sha, attrs, attr_names, allocated


def run(root, report):
    root, report = root.resolve(), report.resolve()
    if report.exists():
        raise ValueError('Preserve existing report')
    groups = {}
    for p in root.rglob('*.npy'):
        if not p.is_symlink() and p.is_file():
            groups.setdefault(p.stat().st_size, []).append(p)
    result = {'status': 'IN_PROGRESS', 'root': str(root), 'rows': [],
              'producer': {'path': str(Path(__file__).resolve()), 'sha256': sha(Path(__file__))},
              'shared_checks': {'path': str(Path(__file__).with_name('frame_factory_compress_raw_artifacts.py').resolve()),
                                'sha256': sha(Path(__file__).with_name('frame_factory_compress_raw_artifacts.py'))},
              'free_bytes_before': shutil.disk_usage(root).free}
    def save():
        report.parent.mkdir(parents=True, exist_ok=True)
        tmp = report.with_suffix('.json.tmp')
        tmp.write_text(json.dumps(result, indent=2) + '\n'); os.replace(tmp, report)
    save()
    for size, ps in groups.items():
        if len(ps) != 1 or size < 4*1024**2:
            continue
        p = ps[0]; s = p.stat()
        if (not stat.S_ISREG(s.st_mode) or time.time()-s.st_mtime < 1800 or
                s.st_nlink != 1 or s.st_uid != os.getuid() or s.st_flags != 0 or
                'com.apple.ResourceFork' in attr_names(p)):
            continue
        h, oldattrs, before = sha(p), attrs(p), allocated(p)
        tmp = p.with_name('.' + p.name + '.transparent-compression-' + str(os.getpid()))
        if tmp.exists():
            raise ValueError('Unexpected temporary file')
        try:
            subprocess.run(['/usr/bin/ditto', '--hfsCompression', '--noclone', str(p), str(tmp)], check=True)
            t, current = tmp.stat(), p.stat()
            if ((current.st_ino, current.st_size, current.st_mtime_ns) !=
                    (s.st_ino, s.st_size, s.st_mtime_ns) or sha(tmp) != h or sha(p) != h):
                raise ValueError('Concurrent change or different logical bytes')
            same = ((t.st_size, t.st_mode, t.st_uid, t.st_gid, t.st_mtime_ns) ==
                    (s.st_size, s.st_mode, s.st_uid, s.st_gid, s.st_mtime_ns) and attrs(tmp) == oldattrs)
            after = allocated(tmp)
            applied = bool(same and t.st_flags & 0x20 and after < before)
            if applied:
                os.replace(tmp, p)
                if sha(p) != h:
                    raise ValueError('Post-replacement bytes differ')
            result['rows'].append({'path': str(p), 'sha256': h, 'logical_bytes': size,
                                   'applied': applied, 'saved_allocated_bytes': before-after if applied else 0})
            save()
        finally:
            if tmp.exists(): tmp.unlink()
    result.update(status='COMPLETE_LOGICAL_BYTES_PATHS_AND_METADATA_PRESERVED',
                  saved_allocated_bytes=sum(r['saved_allocated_bytes'] for r in result['rows']),
                  free_bytes_after=shutil.disk_usage(root).free)
    save()
    print(json.dumps({'report': str(report), 'files_checked': len(result['rows']),
                      'saved_allocated_bytes': result['saved_allocated_bytes']}))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--report', type=Path, required=True)
    a = p.parse_args(); run(a.root, a.report)
