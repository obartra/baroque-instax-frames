"""Exercise completion, deadline and cancellation of actual child process groups."""
from pathlib import Path
import hashlib,json,os,signal,subprocess,sys,tempfile,time,unittest
ROOT=Path(__file__).resolve().parents[1]
GUARD=ROOT/'source/frame_bounded_local_job_v5.py'
class GuardTests(unittest.TestCase):
 def exercise(self,mode):
  with tempfile.TemporaryDirectory(prefix='frame-guard-v5-') as tmp:
   d=Path(tmp);producer=d/'producer.py';pidfile=d/'pids.json'
   producer.write_text("import json,os,subprocess,sys,time\nfrom pathlib import Path\n"+("print('complete')\n" if mode=='success' else "q=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'])\nPath(sys.argv[1]).write_text(json.dumps([os.getpid(),q.pid]))\ntime.sleep(60)\n"))
   config=d/'config.json';config.write_text(json.dumps(dict(id=mode,producer=dict(path=str(producer),sha256=hashlib.sha256(producer.read_bytes()).hexdigest()),args=[str(pidfile)],time_seconds=15 if mode!='timeout' else .7,max_RSS_bytes=512*1024**2,max_output_bytes=4*1024**2,disk_floor_bytes=1024**2)))
   proc=subprocess.Popen([sys.executable,str(GUARD),'--config',str(config)],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   pids=[]
   if mode!='success':
    until=time.monotonic()+5
    while not pidfile.exists() and time.monotonic()<until:time.sleep(.02)
    self.assertTrue(pidfile.exists())
    pids=json.loads(pidfile.read_text())
    if mode=='cancel':proc.send_signal(signal.SIGTERM)
   stdout,stderr=proc.communicate(timeout=10)
   w=json.loads((d/(mode+'-RESOURCE-WATCH.json')).read_text())
   expected=dict(success='TERMINAL_SUCCESS',timeout='TIMEOUT_TERMINATED',cancel='CANCELLED_TERMINATED')[mode]
   self.assertEqual(w['status'],expected,(stdout,stderr,w))
   self.assertEqual(proc.returncode,0 if mode=='success' else 1)
   if mode!='success':
    self.assertTrue(w['termination_confirmed']);self.assertEqual(w['remaining_group_pids'],[])
    for pid in pids:
     state=subprocess.run(['ps','-p',str(pid),'-o','stat='],capture_output=True,text=True).stdout.strip()
     self.assertTrue(not state or state.startswith('Z'),(pid,state))
   return dict(mode=mode,status=w['status'],elapsed_seconds=w['terminal_elapsed_seconds'],cancel_signals=w.get('received_cancellation_signals',[]))
 def test_all(self):
  rows=[self.exercise(mode) for mode in ('success','timeout','cancel')]
  print(json.dumps(rows))
if __name__=='__main__':unittest.main()
