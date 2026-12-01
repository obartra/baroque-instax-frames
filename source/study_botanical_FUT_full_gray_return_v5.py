"""AUTHOR new complete companion gray return, not source-known depth.

Old source trace wrongly used an internal bright fold as the lower-left
boundary of the gray returned lobe. New ownership and whole sections explicit.
"""
from pathlib import Path
import json,hashlib,importlib.util
import numpy as np,trimesh as tm,shapely,triangle
from matplotlib.tri import Triangulation,LinearTriInterpolator
from scipy.interpolate import RBFInterpolator,RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from PIL import Image,ImageDraw
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-FUT-full-gray-return-v5-2026-11-23';O.mkdir(exist_ok=True)
C=ROOT/'build/botanical-FUT-whole-carving-v1-surface-2026-11-23/projection-contract.json'
T=ROOT/'build/botanical-FUT-hidden-continuation-v4-2026-11-23/FUT-authored-middle.npz'
S=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png'
old=json.loads(C.read_text());edge=np.array(old['study_visible_body_projection_px']);a=np.flatnonzero(np.all(edge==[354,240],axis=1))[0];b=np.flatnonzero(np.all(edge==[312,221],axis=1))[0]
edge=np.vstack([edge[:a+1],[[346,244],[338,244],[329,242],[322,239],[318,234],[317,228],[316,223]],edge[b:]])
poly=shapely.Polygon(edge);assert poly.is_valid
contract={'status':'UNAPPROVED new complete source-gray ownership proposal, not hiddenback or freecutter authority','study_visible_body_projection_px':edge.tolist(),'old_projection_px':old['study_visible_body_projection_px'],'source_observation':'Oldtrace328213→331218→333225 followed internal returnedcrease, cuttinggraybodytoleft. Sourcegrayoutsideface continues around317228/318234/322239/329242/338244; manually inspected whole source/grid. New gray boundary approximate, not measured source tolerance. Internal330..338,213..236 fold remains material, not notch/throughhole.','hidden_continuation':'RetainsFUT4 inferredhiddenlowerleft continuation underFUL; not sourceobservedendpoint.'}
(O/'projection-contract.json').write_text(json.dumps(contract,indent=2)+'\n')
boundary=[]
for aa,bb in zip(edge[:-1],edge[1:]):
 for t in np.linspace(0,1,max(1,int(np.ceil(np.linalg.norm(bb-aa)))),endpoint=False):boundary.append(aa+t*(bb-aa))
boundary=np.array(boundary);lo=np.floor(edge.min(0));hi=np.ceil(edge.max(0));xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));inside=shapely.contains_xy(poly,xx,yy);pts=np.vstack([boundary,np.c_[xx[inside],yy[inside]]]);n=len(boundary)
t=triangle.triangulate({'vertices':pts,'segments':np.c_[np.arange(n),np.roll(np.arange(n),-1)]},'pQ');px=t['vertices'];ff=t['triangles'][:,::-1];F=.0944206008583691;xy=np.c_[(px[:,0]-627)*F,(628-px[:,1])*F]
oldtop=np.load(T);q=oldtop['vertices'];interp=LinearTriInterpolator(Triangulation(q[:,0],q[:,1],oldtop['faces']),q[:,2]);ref=interp(xy[:,0],xy[:,1]);valid=~np.ma.getmaskarray(ref)
# Full proposed shoulder/crown/descending face/gray scoop/returned lower lobe
# stations. All numerical Z is authored. No late edge-only hem or crease cut.
stations=np.array([
 [274,180,3.4],[274,185,4.05],[274,197,3.5],[277,207,3.0],
 [288,175,3.25],[288,183,3.65],[288,189,4.3],[289,199,4.0],[289,208,3.5],[290,219,3.05],[295,225,3.15],
 [303,178,3.05],[303,186,3.7],[303,194,4.5],[303,204,4.05],[303,215,3.45],[303,223,3.2],
 [319,180,3.05],[319,190,3.8],[319,199,4.8],[319,208,4.4],[319,218,3.9],[316,223,3.9],[317,228,3.6],[318,234,3.35],[322,239,3.4],
 [327,184,3.1],[327,198,4.0],[327,210,4.6],[327,216,4.25],[327,222,3.55],[327,228,2.95],[329,234,2.85],[329,242,3.5],
 [334,190,3.1],[334,204,4.1],[334,214,4.7],[334,220,4.05],[334,227,3.2],[334,234,2.85],[338,239,3.2],[338,244,3.6],
 [343,182,3.05],[343,198,3.4],[343,211,4.25],[343,221,4.15],[343,229,3.7],[343,236,3.3],[346,244,3.5],
 [351,190,3.1],[351,204,3.85],[351,216,4.25],[351,225,4.1],[351,233,3.6],[354,240,3.55],
 [357,188,3.0],[357,203,3.6],[357,216,4.3],[357,228,3.8],[361,234,3.45],
 [370,191,2.9],[371,203,3.35],[371,215,3.7],[366,225,3.5]],float)
target=RBFInterpolator(stations[:,:2],stations[:,2],kernel='thin_plate_spline',smoothing=.035)(px)
h=np.load(ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy');g2=gaussian_filter(h,2);g6=gaussian_filter(h,6);sample=lambda x:RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),x)(px[:,::-1]);target+=.22*np.clip(sample(g2-g6),-.5,.5)+.22*np.clip(sample(h-g2),-.25,.25)
smooth=lambda x:(lambda a:a*a*(3-2*a))(np.clip(x,0,1));w=smooth((px[:,1]-168)/17)*smooth((px[:,0]-260)/15)
assert np.all(w[~valid]>.999),'newgrayterritorynotcoveredbynewfullface'
z=np.where(valid,np.asarray(ref),target);z+=w*(target-z)
np.savez_compressed(O/'FUT-authored-middle.npz',vertices=np.c_[xy,z],faces=ff)
np.savez_compressed(O/'whole-forward-operation.npz',source_xy=px,new_full_target_z=target,old_actual_reference_valid=valid,old_actual_reference_z=np.asarray(ref),new_weight=w,source_xy_artist_z_sections=stations)
# Paired curved body helper, independently unapproved normal walls/toolpaths.
helper=ROOT/'source/paired_carved_volume.py'
if not helper.exists():helper=ROOT/'quality/author-FUR-crowded-whole-grains-a8-2026-11-23/frozen-inputs/botanical-FUR-whole-carving-v1-2026-11-23--generator.py'
spec=importlib.util.spec_from_file_location('paired_FUT5',helper);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.main(O/'FUT-authored-middle.npz',O/'projection-contract.json',O)
# Keep helper's emitted construction info intact in a separately named record.
(O/'paired-volume-study.json').write_bytes((O/'study.json').read_bytes())
im=Image.open(S).convert('RGB');box=(265,175,385,250);crop=im.crop(box).resize((960,600));draw=ImageDraw.Draw(crop)
def point(p):return((p[0]-box[0])*8,(p[1]-box[1])*8)
draw.line([point(p)for p in old['study_visible_body_projection_px']],fill=(255,100,30),width=2);draw.line([point(p)for p in edge],fill=(20,180,80),width=2);crop.save(O/'source-old-orange-new-green-ownership.png')
meta={'status':'UNAPPROVED completegrayreturn/body; not printablemaster','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in[C,T,S,helper]],'construction':'New source-ownedgrayterritory+newtriangulation; originalFUT4 actualmiddle retained outsidefullforwardsharedtransition. New full forward sections include whole gray scoop/inwardreturn/lowerlobe, not an isolatedline or latehem. Exactsectionposes areauthorshipnotrecoveredZ. Sourcefinebounded/subordinate, no texture rescue. Allgeometrynew needsindependentwholeart/embedding/contact/normalwalls/fit/toolpath/physical review. Retainedcentreplaceholderunresolved.','source_ownership':'Oldinternalfold-as-boundary correction separately archived. Newextentapproximate manuallyinspectedgraybody, no inventedsupportfloor.','printed':False}
(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('FUT5 source-owned graybody/wholefold generated',flush=True)
