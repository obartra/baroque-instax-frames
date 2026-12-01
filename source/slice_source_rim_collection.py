# SPDX-License-Identifier: MIT
"""Slice local files only; never sends anything to the printer."""
import sys,json,subprocess,hashlib,concurrent.futures
from pathlib import Path
from zipfile import ZipFile
from paths import ROOT

OUT=ROOT/'build/source-rim-collection'
def one(slug):
 q=OUT/slug;r=json.loads((q/'checks.json').read_text());p=Path(r['project']);sha=hashlib.sha256(p.read_bytes()).hexdigest();assert sha==r['project_sha256']
 with ZipFile(p) as z:
  settings=json.loads(z.read('Metadata/project_settings.config'));assert settings['enable_support']=='0' and settings['brim_type']=='no_brim'
  assert settings['printer_model']=='Bambu Lab P2S' and settings['nozzle_diameter']==['0.4'] and settings['layer_height']=='0.08'
 out=q/'slice';out.mkdir(exist_ok=True)
 with (q/'slice.log').open('w') as log:
  run=subprocess.run(['/Applications/BambuStudio.app/Contents/MacOS/BambuStudio','--slice','0','--orient','0','--arrange','0','--outputdir',str(out),'--export-3mf',slug+'-Source-Rim-Sliced.3mf',str(p)],stdout=log,stderr=subprocess.STDOUT)
 result=json.loads((out/'result.json').read_text());assert run.returncode==0 and result['return_code']==0,(slug,result)
 plates=result['sliced_plates'];assert len(plates)==2;assert not any(x.get('warning_message') for x in plates),(slug,plates)
 assert [x['filament_change_times'] for x in plates]==[1,0]
 assert sha==hashlib.sha256(p.read_bytes()).hexdigest()
 r['slice_input_sha256']=sha;r['plates']=[dict(plate=x['id'],seconds=x['total_predication'],grams=sum(f['total_used_g'] for f in x['filaments']),warnings=x.get('warning_message','')) for x in plates]
 (q/'checks.json').write_text(json.dumps(r,indent=2)+'\n');print('SLICED',slug,r['plates'],flush=True)

if __name__=='__main__':
 slugs=sys.argv[1:] or [p.name for p in OUT.iterdir() if (p/'checks.json').exists()]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(one,slugs))
