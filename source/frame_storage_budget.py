#!/usr/bin/env python3
"""Check this user's whole frame-workspace storage before creating more artifacts."""
from pathlib import Path
import argparse,json,os,stat,sys
ROOT=Path(__file__).resolve().parent.parent
POLICY=ROOT/'workflows/frame-factory/storage/STORAGE-BUDGET.json'
def usage(root):
 total=0;seen=set()
 if not root.exists():return 0
 for base,dirs,files in os.walk(root,followlinks=False):
  dirs[:]=[d for d in dirs if not(Path(base)/d).is_symlink()]
  for name in files:
   p=Path(base)/name
   try:s=p.lstat()
   except FileNotFoundError:continue
   identity=(s.st_dev,s.st_ino)
   if stat.S_ISREG(s.st_mode)and identity not in seen:
    seen.add(identity);total+=s.st_blocks*512
 return total
def check_budget(root=ROOT,reserve_bytes=0,raise_on_failure=True):
 policy=json.loads(POLICY.read_text());used=usage(root)
 for p in policy.get('additional_task_paths',[]):used+=usage(Path(p))
 report={'status':'WITHIN_STORAGE_BUDGET','allocated_bytes':used,'reserve_bytes':reserve_bytes,'projected_bytes':used+reserve_bytes,'limit_bytes':policy['hard_limit_bytes'],'target_bytes':policy['target_bytes'],'root':str(root)}
 if report['projected_bytes']>report['limit_bytes']:
  report['status']='STOP_STORAGE_BUDGET'
  if raise_on_failure:raise ValueError('Frame storage budget exceeded. Retire regenerable caches before continuing; do not expand storage without discussing it with the user. '+json.dumps(report))
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['status','check']);p.add_argument('--reserve-mb',type=float,default=0);a=p.parse_args()
 if a.reserve_mb<0:p.error('Reserve must be nonnegative.')
 r=check_budget(reserve_bytes=int(a.reserve_mb*1024**2),raise_on_failure=False);print(json.dumps(r,indent=2));sys.exit(2 if a.command=='check'and r['status']=='STOP_STORAGE_BUDGET'else 0)
