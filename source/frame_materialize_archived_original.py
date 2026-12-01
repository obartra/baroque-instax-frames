#!/usr/bin/env python3
"""Restore a recorded original archive entry exactly, without overwriting files."""
from pathlib import Path
from zipfile import ZipFile
import argparse,hashlib,json,os,stat

def digest_stream(stream):
    h=hashlib.sha256()
    for block in iter(lambda:stream.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()

def materialize(record_path):
    k=json.loads(Path(record_path).read_text());archive=Path(k['archive']['path'])
    with archive.open('rb') as stream:
        if digest_stream(stream)!=k['archive']['sha256']:raise ValueError('Changed original archive')
    target=Path(k['materialization_path']);temp=target.with_name(target.name+'.materializing')
    if target.exists() or temp.exists():raise ValueError('Preserve existing files')
    target.parent.mkdir(parents=True,exist_ok=True)
    try:
        with ZipFile(archive) as z:
            entry=z.getinfo(k['archive_entry'])
            if entry.file_size!=k['original_bytes']:raise ValueError('Changed original entry')
            with z.open(entry) as src,temp.open('xb') as dst:
                h=hashlib.sha256()
                for block in iter(lambda:src.read(8*1024*1024),b''):dst.write(block);h.update(block)
        if h.hexdigest()!=k['original_sha256']:raise ValueError('Restored bytes differ')
        os.chmod(temp,stat.S_IMODE(k['original_mode']))
        os.utime(temp,ns=(k['original_mtime_ns'],k['original_mtime_ns']))
        # link refuses a concurrent destination; unlink only our completed temp.
        os.link(temp,target);temp.unlink()
        return {'path':str(target),'sha256':h.hexdigest(),'bytes':target.stat().st_size}
    finally:
        if temp.exists():temp.unlink()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('record',type=Path)
    print(json.dumps(materialize(p.parse_args().record),indent=2))
