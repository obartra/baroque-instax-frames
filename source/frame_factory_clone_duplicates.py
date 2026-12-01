#!/usr/bin/env python3
"""Share byte-identical APFS artifact storage without changing paths or bytes.
No hardlinks. Future edits remain independent. Only quiescent regular artifacts.
"""
from pathlib import Path
import os,json,hashlib,time,ctypes,shutil,argparse,datetime

def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--root',type=Path,required=True);a.add_argument('--previous',type=Path,required=True);a.add_argument('--report',type=Path,required=True);a.add_argument('--apply',action='store_true');q=a.parse_args();root=q.root.resolve();assert root.is_dir()and not q.report.exists();old=json.loads(q.previous.read_text());done={str(Path(r['path']).resolve())for r in old['rows']};groups={};now=time.time();ext={'.npz','.stl','.glb','.3mf','.gcode','.zip','.png'}
 for base,dirs,files in os.walk(root):
  dirs[:]=[d for d in dirs if d not in {'.git','.venv','node_modules','__pycache__'}]
  for n in files:
   p=Path(base)/n
   if p.suffix.lower()not in ext or p.is_symlink():continue
   s=p.stat()
   if s.st_size<4*1024*1024 or now-s.st_mtime<120:continue
   groups.setdefault(s.st_size,[]).append(p)
 candidates=[]
 for size,ps in groups.items():
  if len(ps)<2 or all(str(p.resolve())in done for p in ps):continue
  hashed={}
  for p in ps:hashed.setdefault(sha(p),[]).append(p)
  for h,ps in hashed.items():
   if len(ps)<2:continue
   ps.sort(key=lambda p:(p.stat().st_mtime,str(p)));canonical=ps[0]
   for p in ps[1:]:
    if str(p.resolve())not in done:candidates.append((canonical,p,h,size))
 print(json.dumps({'new_duplicate_paths':len(candidates),'logical_bytes':sum(r[3]for r in candidates),'apply':q.apply}),flush=True)
 rows=[];started=datetime.datetime.now(datetime.timezone.utc).isoformat();lib=ctypes.CDLL(None,use_errno=True);clone=lib.clonefile;clone.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_int];clone.restype=ctypes.c_int
 for canonical,p,h,size in candidates:
  s0=p.stat();cs=canonical.stat();temp=p.with_name('.'+p.name+'.cow-clone-'+str(os.getpid()));assert not temp.exists()
  if not q.apply:rows.append({'canonical':str(canonical),'path':str(p),'sha256':h,'bytes':size,'action':'DRY_RUN'});continue
  try:
   if clone(os.fsencode(canonical),os.fsencode(temp),0):raise OSError(ctypes.get_errno(),'clonefile failed')
   assert sha(temp)==h==sha(p)==sha(canonical),'Concurrent byte change'
   assert (p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)==(s0.st_ino,s0.st_size,s0.st_mtime_ns),'Concurrent destination change'
   assert(canonical.stat().st_ino,canonical.stat().st_size,canonical.stat().st_mtime_ns)==(cs.st_ino,cs.st_size,cs.st_mtime_ns),'Concurrent canonical change'
   shutil.copystat(p,temp,follow_symlinks=False);assert temp.stat().st_ino!=canonical.stat().st_ino;os.replace(temp,p);assert sha(p)==h;rows.append({'canonical':str(canonical),'path':str(p),'sha256':h,'bytes':size,'independent_inode':p.stat().st_ino!=canonical.stat().st_ino})
  finally:
   if temp.exists():temp.unlink()
 result={'status':'COMPLETE_ALL_BYTES_AND_PATHS_RETAINED'if q.apply else'DRY_RUN_NO_MUTATIONS','method':'APFS clonefile copy-on-write; distinct independent inodes. Hash validation before and after atomic replacement; original per-path metadata preserved. No logical artifact removed.','logical_bytes_consolidated':sum(r['bytes']for r in rows),'rows':rows,'started_utc':started,'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'producer':{'path':str(Path(__file__).resolve()),'sha256':sha(__file__)},'previous_report':{'path':str(q.previous.resolve()),'sha256':sha(q.previous)}};q.report.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'report':str(q.report),'paths':len(rows),'logical_bytes':result['logical_bytes_consolidated']}),flush=True)
if __name__=='__main__':main()
