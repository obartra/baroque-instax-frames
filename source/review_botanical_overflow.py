# SPDX-License-Identifier: MIT
"""Review the isolated restored-overflow prototype against the printed v3."""
import json,hashlib
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np
from lxml import etree as E
import build_catalog as b
from paths import ROOT,P
from finalize_portrait_oval import palette
from render_utils import plt,picture,shifted
from render_floral_utils import render
ID='16-Botanical-Garland-Mat-Overflow-v4'
project=P/(ID+'-Instax-Mini-3-Magnets.3mf')
palette(project)
with ZipFile(project) as z:files={n:z.read(n) for n in z.namelist()}
t=E.fromstring(files['Metadata/model_settings.config'])
for m in t.find("object[@id='5']").iter('metadata'):
 if m.get('key')=='extruder':m.set('value','2')
 if m.get('key')=='name' and m.get('value')=='White flexible-clip back':m.set('value','Black flexible-clip back')
for pl,name in zip(t.findall('plate'),['Gray mat then black restored overflowing flowers','Matching black Botanical Garland back']):pl.find("metadata[@key='plater_name']").set('value',name)
files['Metadata/model_settings.config']=E.tostring(t,xml_declaration=True,encoding='utf-8')
with ZipFile(project,'w',ZIP_DEFLATED) as z:
 for n,v in files.items():z.writestr(n,v)
old=ROOT/'models/current/16-Rocaille-Botanical-Garland-Sculpted-v3-Instax-Mini-3-Magnets.3mf'
base=[b.read_project_mesh(old,i) for i in (1,2,4)];new=[b.read_project_mesh(project,i) for i in (1,2,4)]
report=json.loads((P/ID/'validation.json').read_text())
for name,i in [('mat',0),('back',2)]:
 vol=abs(b.diff(base[i],new[i]).volume)+abs(b.diff(new[i],base[i]).volume)
 assert vol<.002,(name,vol)
 report[name+'_symmetric_difference_mm3']=vol
removed=abs(b.diff(base[1],new[1]).volume)
added=abs(b.diff(new[1],base[1]).volume)
assert removed<.02,('Existing ornament altered',removed)
report.update(ornament_removed_mm3=removed,ornament_added_mm3=added,back_compatible_with_printed_v3=True,prototype_only=True,print_submitted=False)
assert report['petal_overlap_area_mm2']>1
for p in [P/ID/'validation.json',P/'validation'/(ID+'-geometry.json')]:p.write_text(json.dumps(report,indent=2)+'\n')
print('GEOMETRY PASS',json.dumps({k:v for k,v in report.items() if 'difference' in k or 'petal' in k or 'ornament_' in k}),flush=True)
out=P/'renders';out.mkdir(exist_ok=True)
GRAY=np.full(3,.69);BLACK=np.array([.22,.23,.24]);GOLD=np.array([.82,.57,.22])
fig,axes=plt.subplots(2,2,figsize=(12,10),dpi=145)
for col,(meshes,label) in enumerate([(base,'Printed v3: straight cut at mat'),(new,'Restored: petals overflow onto mat')]):
 for row,(color,limits) in enumerate([(BLACK,([-60,-49],[61,54])),(GOLD,([-51,20],[-25,46]))]):
  items=shifted([(meshes[0],GRAY),(meshes[1],color)],3.6)+picture(False)
  render(axes[row,col],items,90,-90,limits=limits,width=850,relief_shadows=True)
  axes[row,col].set_title(label if row==0 else 'Upper-left flower detail',fontsize=12,weight='bold')
fig.suptitle('Botanical Garland — restored flower overlap\nActual CAD meshes, identical views and lighting',fontsize=16,weight='bold')
fig.subplots_adjust(top=.89,bottom=.04,left=.02,right=.98,wspace=.04,hspace=.10)
fig.savefig(out/'Botanical-Garland-Restored-Overflow-Comparison.png');plt.close(fig)
print('RENDER COMPLETE',flush=True)
