# SPDX-License-Identifier: MIT
"""Validate and render staged revisions against exact distributed meshes."""
import json,sys
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
import numpy as np
import shapely
from paths import ROOT,P
import build_catalog as b
from build_floral_rococo import drawing,aperture_for,choose_geometry,petal_overlap
from render_utils import plt,picture,shifted
from render_floral_utils import render

DS=json.loads((ROOT/'source/designs-collection-mat-overflow-v2.json').read_text())
CAT={f['id']:f for f in json.loads((ROOT/'catalog/current.json').read_text())['frames']}
def one(d):
 project=P/(d['id']+'-Instax-Mini-3-Magnets.3mf');oldid=d['id'].removesuffix('-Mat-Overflow-v2');frame=CAT[oldid]
 with ZipFile(project) as z:files={n:z.read(n) for n in z.namelist()}
 settings=json.loads(files['Metadata/project_settings.config']);assert len(settings['filament_colour'])==2
 settings['filament_colour']=['#B5B5B5','#181818'];assert settings['enable_support']=='0' and settings['brim_type']=='no_brim'
 files['Metadata/project_settings.config']=json.dumps(settings,indent=2).encode()
 t=E.fromstring(files['Metadata/model_settings.config'])
 for node in t.find("object[@id='5']").iter('metadata'):
  if node.get('key')=='extruder':node.set('value','2')
 for plate,name in zip(t.findall('plate'),[frame['name']+' restored overflow front',frame['name']+' matching black back']):
  plate.find("metadata[@key='plater_name']").set('value',name)
 files['Metadata/model_settings.config']=E.tostring(t,xml_declaration=True,encoding='utf-8')
 with ZipFile(project,'w',ZIP_DEFLATED) as z:
  for name,data in files.items():z.writestr(name,data)
 base=[b.read_project_mesh(ROOT/frame['model'],i) for i in (1,2,4)]
 new=[b.read_project_mesh(project,i) for i in (1,2,4)]
 report=json.loads((P/d['id']/'validation.json').read_text())
 for name,i in [('mat',0),('back',2)]:
  vol=abs(b.diff(base[i],new[i]).volume)+abs(b.diff(new[i],base[i]).volume);assert vol<.002,(d['id'],name,vol)
  report[name+'_symmetric_difference_mm3']=vol
 removed=abs(b.diff(base[1],new[1]).volume);added=abs(b.diff(new[1],base[1]).volume)
 assert removed<.02,(d['id'],'Original ornament removed',removed)
 report.update(ornament_removed_mm3=removed,ornament_added_mm3=added,existing_back_compatible=True,clear_aperture_preserved=True,prototype_only=True,print_submitted=False,print_started=False)
 for p in [P/d['id']/'validation.json',P/'validation'/(d['id']+'-geometry.json')]:p.write_text(json.dumps(report,indent=2)+'\n')
 print('GEOMETRY PASS',d['id'],f'added={added:.3f}; removed={removed:.7f}; overlap={report["petal_overlap_area_mm2"]:.3f}',flush=True)
 rgb,gold,solid,pix,cx,cy,f0=drawing(d);a=aperture_for(d);o,_,_,_,_,f,_,join=choose_geometry(d,pix,f0,a);petals=petal_overlap(d,gold,cx,cy,f,a.buffer(6.5,join_style=join),a)
 parts=list(petals.geoms) if hasattr(petals,'geoms') else [petals];largest=max(parts,key=lambda p:p.area);xmin,ymin,xmax,ymax=largest.bounds
 detail=([xmin-4,ymin-4],[xmax+4,ymax+4]);full=([o.bounds[0]-2,o.bounds[1]-2],[o.bounds[2]+2,o.bounds[3]+2])
 fig,axes=plt.subplots(2,2,figsize=(11,10),dpi=130)
 for col,(meshes,label) in enumerate([(base,'Existing print: clipped at mat'),(new,'Restored overflow')]):
  for row,(color,lim) in enumerate([(np.array([.22,.23,.24]),full),(np.array([.82,.57,.22]),detail)]):
   render(axes[row,col],shifted([(meshes[0],np.full(3,.69)),(meshes[1],color)],3.6)+picture(d['orientation']=='portrait'),90,-90,limits=lim,width=700,relief_shadows=True)
   axes[row,col].set_title(label if row==0 else 'Same detail · gold used to reveal the carving',fontsize=11)
 fig.suptitle(frame['name']+' — actual CAD before and after',fontsize=17,weight='bold');fig.subplots_adjust(top=.91,bottom=.03,left=.02,right=.98,wspace=.04,hspace=.10)
 renders=P/'renders';renders.mkdir(exist_ok=True);fig.savefig(renders/(frame['slug']+'-before-after.png'));plt.close(fig)
 print('RENDER PASS',d['id'],flush=True)
if __name__=='__main__':
 for d in DS:
  if len(sys.argv)==1 or d['id'] in sys.argv[1:]:one(d)
