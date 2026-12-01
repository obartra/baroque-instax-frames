#!/usr/bin/env python3
"""Parse frozen saved native cases sequentially, preserving every failed prefix.

Keep a virtual-environment interpreter's invocation path; resolving its executable
symlink can select the base Python without that environment's installed packages.
No geometry, slicer, printer or publication operations are performed here.
"""
from pathlib import Path
import argparse, hashlib, json, subprocess, sys, time
def binding(p):
    p=Path(p).resolve()
    return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def run(config):
    config=Path(config).resolve();k=json.loads(config.read_text())
    for q in k['bindings']: assert binding(q['path'])==q,q['path']
    progress=Path(k['progress']);assert not progress.exists()
    rows=[];start=time.monotonic()
    for c in k['cases']:
        out=Path(c['output']);assert not out.exists(),'Preserve saved output'
        with Path(c['log']).open('x')as f:
            p=subprocess.run(c['argv'],cwd=k['cwd'],stdout=f,stderr=subprocess.STDOUT)
        rows.append(dict(id=c['id'],exit_code=p.returncode,files=[binding(p)for p in out.glob('*')if p.is_file()],log=binding(c['log'])))
        progress.write_text(json.dumps(dict(config=binding(config),rows=rows,seconds=time.monotonic()-start),indent=2)+'\n')
        assert p.returncode==0,'Preserve failed prefix; never rerun native'
    print(json.dumps(dict(cases=len(rows),seconds=time.monotonic()-start)))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',required=True,type=Path)
    run(p.parse_args().config)
