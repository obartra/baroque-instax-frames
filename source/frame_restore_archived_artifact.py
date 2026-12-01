#!/usr/bin/env python3
"""Restore one archived frame input/record/export without unpacking the collection."""
from pathlib import Path
import argparse,hashlib,io,json,os,re,subprocess,tarfile,zipfile
from frame_storage_budget import check_budget
ROOT=Path(__file__).resolve().parent.parent
A=ROOT/'archive'
def digest_file(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(8388608),b''):h.update(b)
 return h.hexdigest()
def restore(request):
 p=Path(request);p=(p if p.is_absolute()else ROOT/p).resolve()
 if not p.is_relative_to(ROOT):raise ValueError('Restores are restricted to this frame repository.')
 if p.exists():return {'status':'ALREADY_EXISTS_UNCHANGED','path':str(p)}
 rel=str(p.relative_to(ROOT));index=json.loads((A/'INDEX.json').read_text())
 def verified(name):
  q=A/name
  if digest_file(q)!=index['archives'][name]['sha256']:raise ValueError('Archive hash mismatch: '+name)
  return q
 def write(stream,size,expected=None,mode=0o644):
  check_budget(reserve_bytes=size);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name('.'+p.name+'.restore-'+str(os.getpid()));h=hashlib.sha256()
  try:
   with tmp.open('xb')as out:
    for b in iter(lambda:stream.read(8388608),b''):out.write(b);h.update(b)
   if expected and h.hexdigest()!=expected:raise ValueError('Restored artifact hash mismatch.')
   os.chmod(tmp,mode);os.replace(tmp,p)
  finally:
   if tmp.exists():tmp.unlink()
  return {'status':'RESTORED_ONE_ARTIFACT','path':str(p),'sha256':h.hexdigest(),'bytes':size}
 with zipfile.ZipFile(verified('Original-models.zip'))as z:
  for row in json.loads(z.read('CONTENTS.json')):
   if any(Path(x).resolve()==p for x in row['aliases']):
    with z.open(row['archive_member'])as stream:return write(stream,row['bytes'],row['sha256'])
 for name in ['Development-records.tar.xz','Factory-source-and-settings.tar.gz','Cleanup-history.tar.gz']:
  q=verified(name)
  with tarfile.open(q,'r:*')as t:
   try:m=t.getmember(rel)
   except KeyError:continue
   if not m.isfile():raise ValueError('Archive member is not a regular file.')
   with t.extractfile(m)as stream:return write(stream,m.size,mode=m.mode)
 for row in json.loads((A/'GIT-EXPORT-INDEX.json').read_text()):
  if row['path']==rel:
   oid=row['git_blob']
   if not re.fullmatch(r'[0-9a-f]{40,64}',oid):raise ValueError('Invalid stored Git object ID.')
   data=subprocess.check_output(['git','-C',str(ROOT),'cat-file','blob',oid])
   return write(io.BytesIO(data),len(data),row['sha256'])
 raise ValueError('This path was a disposable cache, not an archived source or record. Regenerate only the needed measurement from the retained masters/project.')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('path');a=p.parse_args()
 try:print(json.dumps(restore(a.path),indent=2))
 except (ValueError,OSError)as e:p.exit(2,str(e)+'\n')
