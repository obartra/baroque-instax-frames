"""Source-specific unequal subsidiary face-lines on the complete LU body.
These narrow cuts are deliberately subordinate to the existing broad bodies.
Artist section dimensions are not calibrated printer or historical limits.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw
from paths import ROOT
out=ROOT/'build/botanical-LU-nested-lines-v24-surface-2026-11-23';out.mkdir(exist_ok=True)
p=ROOT/'build/botanical-LU-fan-bodies-v23-surface-2026-11-23/LU-authored-middle.npz';d=np.load(p);v=d['vertices'].copy();ff=d['faces'];f=.0944206008583691;px=np.c_[v[:,0]/f+627,628-v[:,1]/f]
paths=[
 ('upper outer subsidiary',[[114,446],[130,435],[149,428],[163,430],[169,436]],[.10,.14,.15,.12,.04],[.04,.11,.13,.08,.01]),
 ('upper middle nested face',[[113,449],[129,441],[143,438],[153,441],[157,449]],[.10,.14,.14,.11,.04],[.04,.12,.15,.11,.01]),
 ('upper short nested face',[[113,452],[126,447],[136,447],[142,450],[143,456]],[.09,.12,.12,.10,.04],[.03,.10,.13,.09,.01]),
 ('lower long face line',[[126,604],[109,587],[91,575],[72,566],[53,561]],[.10,.15,.15,.12,.04],[.03,.13,.15,.11,.01]),
 ('lower nested return line',[[125,604],[108,590],[92,583],[77,583],[67,587]],[.10,.16,.16,.13,.04],[.03,.13,.16,.11,.01]),
 ('lower short return line',[[124,604],[109,594],[98,591],[88,594],[82,600]],[.09,.13,.14,.11,.04],[.03,.11,.13,.08,.01]),
 ('fork upper subsidiary',[[98,543],[104,524],[114,506],[124,496]],[.08,.11,.11,.03],[.02,.08,.08,.01]),
 ('fork middle subsidiary',[[99,544],[105,529],[114,517],[123,511]],[.08,.11,.12,.03],[.02,.08,.09,.01]),
 ('fork short subsidiary',[[100,545],[105,537],[110,532],[115,533]],[.07,.10,.10,.03],[.02,.06,.07,.01])]
delta=np.zeros(len(v));records=[];source=Image.open(ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png').convert('RGB');draw=ImageDraw.Draw(source)
for name,path,width,depth in paths:
 a=np.asarray(path,float);xy=np.c_[(a[:,0]-627)*f,(628-a[:,1])*f];k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))];k/=k[-1];curve=CubicSpline(k,xy,bc_type='natural');ts=np.linspace(0,1,2500);q=curve(ts);dist,ids=cKDTree(q).query(v[:,:2]);u=ts[ids];w=np.interp(u,k,width);dep=np.interp(u,k,depth);end=np.sin(np.pi*u)**.45
 # Rounded U section and different taper/width/depth. No uniform etched
 # groove substitutes for a missing parent body. All broad bodies retained.
 cut=-dep*np.exp(-2*(dist/w)**2)*end;delta=np.minimum(delta,cut)
 records.append({'id':name,'source_path_px':path,'halfwidth_mm':width,'depth_mm':depth,'status':'author source locator and new fine section proposal, not source-measuredZ'})
 draw.line([tuple(p) for p in a],fill=(255,90,70),width=1)
v[:,2]+=delta;np.savez_compressed(out/'LU-authored-middle.npz',vertices=v,faces=ff);tm.Trimesh(v,ff,process=False).export(out/'LU-open-middle.ply');source.crop((35,410,195,620)).resize((960,1260)).save(out/'source-proposed-line-locators.png')
(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED new whole fine-carving proposal; source-specificness/broadbodypreservation/toolpaths need review','input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'construction':'Same complete LU23primarymediumbody and sourceXY/triangles. Nine separately source-located nested subsidiary face lines with unequal path/width/depth and rounded U section, fadingends. Actual maximum displacement .16mm, no largebodyloft or flatmask. This is new deliberate fine anatomy, no inherited complete approval, and dimensions are artist choices not calibrated printerminimum.','source_paths':records,'max_actual_delta_z_mm':float(abs(delta).max()),'printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
