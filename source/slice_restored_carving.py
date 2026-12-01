import sys,json,hashlib,subprocess
from pathlib import Path
OUT=Path('/Users/os/repos/baroque-instax-frames/build/restored-carving-2026-11-22')
for q in sorted(OUT.iterdir()):
 if not q.is_dir() or (len(sys.argv)>1 and q.name not in sys.argv[1:]):continue
 p=q/(q.name+'-Restored-Carving.3mf')
 if not p.exists():continue
 sha=hashlib.sha256(p.read_bytes()).hexdigest();out=q/'slice';out.mkdir(exist_ok=True)
 with (q/'slice.log').open('w') as log:
  run=subprocess.run(['/Applications/BambuStudio.app/Contents/MacOS/BambuStudio','--slice','0','--orient','0','--arrange','0','--outputdir',str(out),'--export-3mf',q.name+'-Restored-Carving-Sliced.3mf',str(p)],stdout=log,stderr=subprocess.STDOUT)
 result=json.loads((out/'result.json').read_text());r=json.loads((q/'checks.json').read_text());assert r['project_sha256']==sha==hashlib.sha256(p.read_bytes()).hexdigest()
 r['slice_input_sha256']=sha;r['slicer_return_code']=result['return_code'];r['plates']=[{'plate':x.get('plate_index',i+1),'seconds':x['total_predication'],'grams':sum(f['total_used_g'] for f in x['filaments']),'filament_changes':x['filament_change_times'],'warning':x.get('warning_message','')} for i,x in enumerate(result.get('sliced_plates',[]))]
 (q/'checks.json').write_text(json.dumps(r,indent=2)+'\n');print('SLICED',q.name,run.returncode,json.dumps(r['plates']),flush=True)
