#!/usr/bin/env python3
"""Once-only local job guard with cancellation, deadline and process-group cleanup.

Earlier versions remain immutable. Cleanup errors are terminal evidence, never
an excuse to leave the watch falsely RUNNING. SIGTERM/SIGINT request cleanup;
SIGKILL and machine failure remain uncatchable. This guard does not qualify geometry.
"""
from pathlib import Path
import argparse,hashlib,json,math,os,re,shutil,signal,stat,subprocess,sys,time

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def output_bytes(root):
    """Polled logical size; vanished checkpoint generations no longer count.

    This is not an atomic allocation cap. New writes are seen on later polls;
    the independent free-space check also remains active. Only ENOENT is ignored.
    """
    def onerror(exc):
        if not isinstance(exc,FileNotFoundError):raise exc
    size=0
    for base,dirs,files in os.walk(root,onerror=onerror):
        for name in files:
            try:s=(Path(base)/name).stat()
            except FileNotFoundError:continue
            if stat.S_ISREG(s.st_mode):size+=s.st_size
    return size
def process_group(pgid):
    rows=subprocess.run(['ps','-Ao','pid=,ppid=,pgid=,rss=,stat='],capture_output=True,text=True,check=True).stdout.splitlines()
    return [(int(p),int(pp),int(rss)*1024,state)for line in rows for p,pp,g,rss,state in [line.split()]if int(g)==pgid and not state.startswith('Z')]
def stop_group(pgid,process):
    result={'signals_sent':[],'cleanup_errors':[]}
    for sig in [signal.SIGTERM,signal.SIGKILL]:
        try:os.killpg(pgid,sig);result['signals_sent'].append(signal.Signals(sig).name)
        except ProcessLookupError:break
        except OSError as exc:result['cleanup_errors'].append({'signal':signal.Signals(sig).name,'error':repr(exc)})
        if sig==signal.SIGTERM:time.sleep(.25)
    try:process.wait(timeout=2)
    except subprocess.TimeoutExpired:result['wait_timeout']=True
    result['remaining_group_pids']=[row[0]for row in process_group(pgid)]
    result['termination_confirmed']=not result['remaining_group_pids'] and process.poll() is not None
    return result
def run(config):
    config=Path(config).resolve();D=config.parent;R=Path(__file__).resolve().parents[1];k=json.loads(config.read_text())
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',k['id']):raise ValueError('Unsafe job id')
    seconds=k['time_seconds']
    if type(seconds)not in (int,float)or not math.isfinite(seconds)or seconds<=0:raise ValueError('Positive finite time_seconds required')
    for name in ['max_RSS_bytes','max_output_bytes','disk_floor_bytes']:
        if type(k[name])is not int or k[name]<=0:raise ValueError('Positive integer '+name+' required')
    if digest(k['producer']['path'])!=k['producer']['sha256']:raise ValueError('Stale producer')
    for rec in k.get('bindings',[]):
        if digest(rec['path'])!=rec['sha256']:raise ValueError('Stale bound input: '+rec['path'])
    if shutil.disk_usage(D).free<k['disk_floor_bytes']:raise ValueError('Disk floor not met')
    watch=D/(k['id']+'-RESOURCE-WATCH.json')
    if watch.exists():raise ValueError('No automatic repeat; preserve prior result')
    argv=[sys.executable,k['producer']['path'],*k['args']]
    q={'config':{'path':str(config),'sha256':digest(config)},'guard':{'path':str(Path(__file__).resolve()),'sha256':digest(__file__)},'owner_pid':os.getpid(),'argv':argv,'auto_restart':False,'peak_tree_RSS_bytes':0,'time_limit_seconds':seconds,'deadline_policy':'Monotonic limit; terminate entire inherited process group, then unconditional SIGKILL after .25s grace. No geometry restart.'}
    def save():
        tmp=watch.with_suffix('.json.tmp');tmp.write_text(json.dumps(q,indent=2)+'\n');tmp.replace(watch)
    start=time.monotonic();p=None
    pending_signals=[]
    def request_cancel(signum,frame):
        # Do not raise between Popen and assignment or interrupt cleanup itself.
        if signum not in pending_signals:pending_signals.append(signum)
    old_handlers={sig:signal.signal(sig,request_cancel) for sig in (signal.SIGTERM,signal.SIGINT)}
    try:
        with (D/(k['id']+'-STDOUT.log')).open('w') as log:
            p=subprocess.Popen(argv,cwd=R,stdout=log,stderr=subprocess.STDOUT,start_new_session=True);q.update(pid=p.pid,process_group=p.pid,status='RUNNING');save()
            while True:
                rc=p.poll();members=process_group(p.pid);rss=sum(row[2]for row in members);elapsed=time.monotonic()-start
                q.update(elapsed_seconds=elapsed,peak_tree_RSS_bytes=max(q['peak_tree_RSS_bytes'],rss),active_tree_pids=[row[0]for row in members],disk_free_bytes=shutil.disk_usage(D).free,output_bytes=output_bytes(D))
                q['received_cancellation_signals']=[signal.Signals(sig).name for sig in pending_signals]
                reason=('CANCELLED'if pending_signals else'TIMEOUT'if elapsed>=seconds else'RSS_LIMIT'if rss>k['max_RSS_bytes']else'DISK_FLOOR'if q['disk_free_bytes']<k['disk_floor_bytes']else'OUTPUT_LIMIT'if q['output_bytes']>k['max_output_bytes']else None)
                if rc is not None and not members:q.update(status='TERMINAL_SUCCESS'if rc==0 else'TERMINAL_FAILURE',exit_code=rc)
                elif reason:
                    q.update(status='TERMINATION_REQUESTED',termination_reason=reason);save()
                    cleanup=stop_group(p.pid,p);q.update(cleanup)
                    q.update(status=('CANCELLED_TERMINATED'if reason=='CANCELLED'else'TIMEOUT_TERMINATED'if reason=='TIMEOUT'else'RESOURCE_TERMINATED')if cleanup['termination_confirmed']else'TERMINATION_INCOMPLETE',exit_code=p.returncode)
                else:q['status']='RUNNING'
                save()
                if q['status']!='RUNNING':break
                time.sleep(min(.1,max(.001,seconds-elapsed)))
    except BaseException as exc:
        if p is not None:
            try:q.update(stop_group(p.pid,p))
            except BaseException as cleanup_exc:q['cleanup_failure']=repr(cleanup_exc)
        q.update(status='GUARD_FAILURE',error=repr(exc),elapsed_seconds=time.monotonic()-start);save();raise
    finally:
        for sig,handler in old_handlers.items():signal.signal(sig,handler)
    q['terminal_elapsed_seconds']=time.monotonic()-start;save();return q
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--config',required=True,type=Path);k=a.parse_args();result=run(k.config);print(json.dumps(result,indent=2));sys.exit(0 if result['status']=='TERMINAL_SUCCESS'else 1)
