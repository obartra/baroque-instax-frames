#!/usr/bin/env python3
"""Once-only local numerical job guard; never restarts or dispatches prints."""
from pathlib import Path
import argparse,json,hashlib,subprocess,sys,os,time,shutil,signal
def run(config):
    config=Path(config).resolve();D=config.parent;R=Path(__file__).resolve().parents[1];k=json.load(open(config));H=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert H(k['producer']['path'])==k['producer']['sha256'];assert shutil.disk_usage(D).free>=k['disk_floor_bytes']
    watch=D/(k['id']+'-RESOURCE-WATCH.json');assert not watch.exists(),'No automatic repeat'
    argv=[sys.executable,k['producer']['path']]+k['args'];q=dict(config=dict(path=str(config),sha256=H(config)),guard=dict(path=str(Path(__file__).resolve()),sha256=H(__file__)),owner_pid=os.getpid(),argv=argv,auto_restart=False,peak_tree_RSS_bytes=0);start=time.monotonic();p=subprocess.Popen(argv,cwd=R,stdout=open(D/(k['id']+'-STDOUT.log'),'w'),stderr=subprocess.STDOUT,start_new_session=True);q['pid']=p.pid
    while True:
        rc=p.poll();ps=subprocess.run(['ps','-Ao','pid=,ppid=,rss='],capture_output=True,text=True).stdout.splitlines();procs=[list(map(int,l.split()))for l in ps];tree={p.pid};change=True
        while change:
            kids={i for i,j,r in procs if j in tree};change=not kids.issubset(tree);tree|=kids
        rss=sum(r*1024 for i,j,r in procs if i in tree);q.update(elapsed_seconds=time.monotonic()-start,peak_tree_RSS_bytes=max(q['peak_tree_RSS_bytes'],rss),active_tree_pids=sorted(tree),disk_free_bytes=shutil.disk_usage(D).free,output_bytes=sum(x.stat().st_size for x in D.rglob('*')if x.is_file()))
        if rc is not None:q.update(status='TERMINAL_SUCCESS'if rc==0 else'TERMINAL_FAILURE',exit_code=rc)
        elif rss>k['max_RSS_bytes']or q['disk_free_bytes']<k['disk_floor_bytes']or q['output_bytes']>k['max_output_bytes']:os.killpg(p.pid,signal.SIGTERM);q.update(status='RESOURCE_TERMINATED',exit_code=p.wait())
        else:q['status']='RUNNING'
        watch.write_text(json.dumps(q,indent=2)+'\n')
        if q['status']!='RUNNING':break
        time.sleep(.4)
    print(json.dumps(q,indent=2));return q
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',required=True,type=Path);run(p.parse_args().config)
