"""New installed whole study; complete independent narrow architecture.
Open surroundings and overlapping candidate solids are not a printable master.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm,shapely,triangle
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
from scipy.spatial import cKDTree
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
out=ROOT/'build/botanical-whole-context-v9-2026-11-23';out.mkdir(exist_ok=True);f=.0944206008583691
p=ROOT/'build/botanical-whole-density-control-v1-2026-11-23/source-domain.wkt';domain=shapely.from_wkt(p.read_text());inputs=[p]
contracts=[('FUL',ROOT/'build/botanical-FUL-field-body-v38-2026-11-23/projection-contract.json','study_visible_body_projection_px'),('LU',ROOT/'build/botanical-LU-gray-returns-v29-2026-11-23/new-visible-return-proposal.json','study_visible_body_projection_px'),('FLR',ROOT/'build/botanical-FLR-whole-carving-v1-surface-2026-11-23/projection-contract.json','study_visible_body_projection_px'),('FUR',ROOT/'build/botanical-FUR-whole-carving-v1-surface-2026-11-23/projection-contract.json','study_visible_body_projection_px')]
contracts.append(('FUT',ROOT/'build/botanical-FUT-whole-carving-v1-surface-2026-11-23/projection-contract.json','study_visible_body_projection_px'))
polys={};base=domain
for name,p,key in contracts:
 poly=shapely.Polygon(json.loads(p.read_text())[key]);polys[name]=poly;outside=domain.difference(poly)
 # FUL has a free whole margin. The former automatic4px underlap generated
 # sloping field tethers around its free petals, not observed roots. Remove
 # background inside its complete body projection; retain full FUL artwork.
 # Other contacts are unchanged diagnostic proposals, not accepted anatomy.
 underlap=shapely.Polygon() if name=='FUL' else poly.intersection(outside.buffer(4.0))
 base=base.difference(poly.difference(underlap));inputs.append(p)
(out/'FUL-full-margin-ownership.json').write_text(json.dumps({'status':'UNAPPROVED new field ownership, not hiddenroot reconstruction','construction':'Remove background throughout complete FUL projection before triangulation, no automatic4pxunderlap aroundfreepetals. FUL52+cap2 unchanged. Existing field outsideFULprojection not cropped/buffered. No newfloor/pad/support. True root must be deliberately authored at source stalk, not every petalmargin. Domain/WKT differences archived; no individualmeshtriangle deletion.','source_failure_witnesses':[[190.20946,382.79329],[192,386],[194.15482,387.12545],[318,310],[317.88912,307.24915],[316.21261,316.46999]],'all_roots_or_connected_master_claimed':False},indent=2)+'\n')
# Explicit new precision model before constrained triangulation. Save both
# domains and exact symmetric difference; no invisible area deletion claimed.
preprecision=base
base=shapely.set_precision(base,1e-5,mode='valid_output')
(out/'source-domain-before-precision.wkt').write_text(preprecision.wkt)
(out/'source-domain-precision-v5.wkt').write_text(base.wkt)
(out/'source-domain-precision-difference.wkt').write_text(preprecision.symmetric_difference(base).wkt)
(out/'precision-operation.json').write_text(json.dumps({'source_pixel_grid':1e-5,'world_grid_mm':1e-5*f,'operation':'shapely.set_precision valid_output; collapses invalid tiny components recorded in exact WKT difference, not assumed source-neutral','before_area_px2':preprecision.area,'after_area_px2':base.area,'symmetric_difference_area_px2':preprecision.symmetric_difference(base).area,'before_components':len(preprecision.geoms)if hasattr(preprecision,'geoms')else 1,'after_components':len(base.geoms)if hasattr(base,'geoms')else 1},indent=2)+'\n')
vv=[];faces=[]
for poly in list(base.geoms) if hasattr(base,'geoms') else [base]:
 if poly.is_empty:continue
 loops=[np.asarray(poly.exterior.coords)[:-1]]+[np.asarray(r.coords)[:-1] for r in poly.interiors];pts=[];seg=[];offset=0
 for loop in loops:pts.extend(loop);seg.extend(np.c_[np.arange(len(loop))+offset,np.roll(np.arange(len(loop)),-1)+offset]);offset+=len(loop)
 xmin,ymin,xmax,ymax=poly.bounds;xx,yy=np.meshgrid(np.arange(np.ceil(xmin/2)*2,xmax,2),np.arange(np.ceil(ymin/2)*2,ymax,2));inside=shapely.contains_xy(poly,xx,yy);pts.extend(np.c_[xx[inside],yy[inside]]);data={'vertices':np.asarray(pts),'segments':np.asarray(seg)}
 if poly.interiors:data['holes']=[list(shapely.Polygon(r).representative_point().coords[0]) for r in poly.interiors]
 t=triangle.triangulate(data,'pQ');faces.extend(t['triangles'][:,::-1]+len(vv));vv.extend(t['vertices'])
px=np.asarray(vv);ff=np.asarray(faces)
# Triangulator may reorder, but all source points must remain on the precision
# lattice. Merge duplicate coordinate indices, never delete triangle faces.
intpx=np.rint(px*1e5).astype(np.int64)
assert np.max(np.abs(px-intpx/1e5))<1e-8
unique,inverse=np.unique(intpx,axis=0,return_inverse=True);px=unique/1e5;ff=inverse[ff]
a=unique[ff[:,1]]-unique[ff[:,0]];b=unique[ff[:,2]]-unique[ff[:,0]]
integer_cross=a[:,0]*b[:,1]-a[:,1]*b[:,0]
assert np.all(integer_cross!=0),'zero projected triangle after precision triangulation'
xy=np.c_[(px[:,0]-627)*f,(628-px[:,1])*f]
hp=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy';h=np.load(hp);broad=gaussian_filter(h,5.);fine=h-broad;sample=lambda a:RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),a)(px[:,::-1]);z=1.3+.62*(sample(broad)-1.3)+.8*sample(fine);inputs.append(hp)
# Keep complete flower and leaf source bodies distinct from architecture.
up=ROOT/'quality/source-upper-flower-domains-2026-11-23/source-contract.json';upper=json.loads(up.read_text())['flowers'];protected=shapely.union_all([*polys.values(),*[shapely.Polygon(q['complete_visible_footprint_px']) for q in upper]]);inputs.append(up)
protected_d=shapely.distance(shapely.points(px),protected)*f;smooth=lambda x:(lambda q:q*q*(3-2*q))(np.clip(x,0,1));protect=smooth(protected_d/.35)
cy=.188841201717;dy=27.334763948498;off=np.maximum(abs(xy[:,0])-39.137339055794,abs(xy[:,1]-cy)-dy);profile=np.interp(off,[0,.25,.5,.8,1.1,1.4,1.8],[1.65,1.65,2,2.35,2,1.6,1.301]);# Keep the raw source-specific carving, then solve ONE smooth displacement
# field from observed exposed architecture and concealed contact proposals.
# No hard protection-falloff cap is applied triangle by triangle.
raw_z=z.copy();target_delta=np.zeros(len(z));confidence=np.full(len(z),.15)
exposed=((px[:,0]<240)&(px[:,1]>440)&(px[:,1]<905))|((px[:,0]>1000)&(px[:,1]>355)&(px[:,1]<730))|((px[:,1]<350)&(px[:,0]>330)&(px[:,0]<995))|((px[:,1]>900)&(px[:,0]>250)&(px[:,0]<1000))
anchors=(off>=0)&(off<=1.1)&(protected_d>.4)&exposed
target_delta[anchors]=profile[anchors]-.06-z[anchors];confidence[anchors]=30.
# Source-owned quiet sight edge under FUL: source x210..213.5/y392..442
# lies on the existing narrow architecture, beyond the separate gray return
# to its left. No flower is lowered or cropped. The old >.4mm protection
# exclusion prevented these exposed profile anchors from acting near FUL.
# A new deliberate architecture-contact hypothesis, not a universal cap.
local_profile=(px[:,0]>=210)&(px[:,0]<=213.5)&(px[:,1]>=392)&(px[:,1]<=442)
local_profile &= ~shapely.covers(protected,shapely.points(px))
target_delta[local_profile]=profile[local_profile]-.06-z[local_profile]
confidence[local_profile]=10000.
anchors |= local_profile
(out/'new-exposed-profile-anchor-contract.json').write_text(json.dumps({'status':'UNAPPROVED source ownership/pose hypothesis','source_corridor_px':[210,392,213.5,442],'source_role':'Existing narrow vertical sight profile, not FUL petal/leaf or new rail extension. Separate gray leaf/stem remains to its left. Any principal body projection excluded.','construction':'New high confidence source-architecture anchors within ONE cotan displacement solve; target actual existing profile-.06mm. XY/domain/triangle faces unchanged from same triangulation. No clipping/no per-vertex cap/no added floor.','confidence':10000.,'count':int(local_profile.sum())},indent=2)+'\n')

items=[];installed={}
for name,rel,dz in [('FUL','build/botanical-FUL-preserved-margin-back-v52-2026-11-23/body-exact-solid.npz',-1.5),('FUT','build/botanical-FUT-hidden-continuation-v4-2026-11-23/body-exact-solid.npz',0),('FUL-centre','build/botanical-seedhead-coplanar-patch-v2-2026-11-23/cap-exact-solid.npz',-1.5),('LU','build/botanical-LU-feeding-pose-v35-2026-11-23/body-exact-solid.npz',0),('FLR','quality/author-FLR-rooted-gathering-a10-2026-11-23/frozen-build/FLR-body-centre-basin-exact.npz',0),('FLR-centre','quality/author-FLR-rooted-gathering-a10-2026-11-23/frozen-build/FLR-centre-exact-solid.npz',0),('FUR','quality/author-FUR-crowded-whole-grains-a8-2026-11-23/frozen-build/FUR-body-root-continuation-exact.npz',0),('FUR-centre','quality/author-FUR-crowded-whole-grains-a8-2026-11-23/frozen-build/FUR-centre-exact-solid.npz',0)]:
 p=ROOT/rel;d=np.load(p);v=d['vertices'].copy();v[:,2]+=dz;m=tm.Trimesh(v,d['faces'],process=False);installed[name]=m;np.savez_compressed(out/(name+'-exact.npz'),vertices=v,faces=d['faces']);items.append((m,np.array([.6]*3)));inputs.append(p)
# Continue only source-contact surroundings under the candidate body. No
# floor follows free petals over the mat/exterior. The 4px interval is an
# authored concealed contact proposal, not a source-proven root/tolerance.
for name,poly in polys.items():
 inside=shapely.covers(poly,shapely.points(px));ids=np.flatnonzero(inside)
 if len(ids):
  m=installed[name];nearest=cKDTree(m.vertices[:,:2]).query(xy[ids],k=16)[1];lower=m.vertices[nearest,2].min(1);target_delta[ids]=np.minimum(0,lower+.12-z[ids]);confidence[ids]=8.
# The legitimate narrow architecture continues beneath the free lower FUL
# margin. It must not rise to the flower back as a silhouette-following field
# skirt. Explicitly replace that former contact hypothesis inside this existing
# architectural ribbon; the full FUL solid remains unchanged and unsupported
# air beneath its free edge is intentional. Separate source gray stalk/leaf
# outside this ribbon and outside the flower remains independently present.
under_FUL_architecture=shapely.covers(polys['FUL'],shapely.points(px))&(off>=0)&(off<=1.8)
quiet_inner_profile=(px[:,0]>=210)&(px[:,0]<=213.5)&(px[:,1]>=375)&(px[:,1]<=442)
no_skirt_architecture=under_FUL_architecture|quiet_inner_profile
target_delta[no_skirt_architecture]=profile[no_skirt_architecture]-.06-z[no_skirt_architecture]
confidence[no_skirt_architecture]=10000.
anchors |= no_skirt_architecture
(out/'no-field-skirt-ownership.json').write_text(json.dumps({'status':'UNAPPROVED new local ownership/contact hypothesis','construction':'FUL artwork unchanged. Existing narrow architecture owns underlying field in off0..1.8mm ribbon withinFUL projection; override former all-boundarycontact anchor, keepfieldbelowactualrim. Also quietinnercorridor210..213.5,y375..442. No newprofilewidth/pad/floor; no source-ownedflower crop. Other sourcegrayleaf/stalk outsidequietcorridor+outsideFUL unchangedasdomain, fieldsolve stillnewart.','anchor_count':int(no_skirt_architecture.sum()),'old_failure':'Whole7 field rose toFULreverse+0.12 underitsfreeedge, then short steepdropatquietrim. Removingthatfalsecontact, not justloweringoneoutsidewitness.'},indent=2)+'\n')
# Cotangent biharmonic displacement, with explicit regularization on badly
# shaped source-contact triangles. Geometry and sourceXY are never repaired
# by this numerical weight cap. Preserve original fine/medium fields as an
# additive sculptural displacement, not all-over surface smoothing.
from scipy import sparse
from scipy.sparse.linalg import spsolve
rows=[];cols=[];values=[]
for aa,bb,cc in [(0,1,2),(1,2,0),(2,0,1)]:
 e=xy[ff[:,aa]]-xy[ff[:,cc]];g=xy[ff[:,bb]]-xy[ff[:,cc]];cross=e[:,0]*g[:,1]-e[:,1]*g[:,0];cw=np.clip((e*g).sum(1)/np.maximum(abs(cross),1e-12)*.5,-100,100);ia,ib=ff[:,aa],ff[:,bb]
 for a,b,w in [(ia,ib,-cw),(ib,ia,-cw),(ia,ia,cw),(ib,ib,cw)]:rows.extend(a);cols.extend(b);values.extend(w)
L=sparse.coo_matrix((values,(rows,cols)),shape=(len(xy),len(xy))).tocsr();area=np.zeros(len(xy));a=xy[ff[:,1]]-xy[ff[:,0]];b=xy[ff[:,2]]-xy[ff[:,0]];ta=abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
for j in range(3):np.add.at(area,ff[:,j],ta/3)
H=L.T@sparse.diags(1/np.maximum(area,1e-4))@L
print('whole smooth contact solve',len(xy),int(anchors.sum()),flush=True)
delta=spsolve(.5*H+sparse.diags(confidence),confidence*target_delta);assert np.isfinite(delta).all();z=raw_z+delta
np.savez_compressed(out/'contact-displacement-control.npz',raw_z_mm=raw_z,target_delta_mm=target_delta,confidence=confidence,solved_delta_mm=delta,architecture_anchor_mask=anchors)
print('displacement range',delta.min(),delta.max(),flush=True)
v=np.c_[xy,z];np.savez_compressed(out/'surroundings-open-exact.npz',vertices=v,faces=ff);sur=tm.Trimesh(v,np.vstack([ff,ff[:,::-1]]),process=False);items.insert(0,(sur,np.array([.6]*3)))
p=ROOT/'build/botanical-uncut-architecture-v1-2026-11-23/rim-exact-solid.npz';d=np.load(p);rim=tm.Trimesh(d['vertices'],d['faces'],process=False);items.append((rim,np.array([.6]*3)));inputs.append(p)
p=ROOT/'build/botanical-recarved-whole-study-v2-2026-11-23/gray-mat-reserve-only.stl';mat=tm.load(p,process=False);items.append((mat,np.array([.72]*3)));inputs.append(p)
for name,e,a,light,material in [('front-clay',90,-90,None,False),('front-material',90,-90,None,True),('left-oblique',25,-120,None,False),('right-oblique',25,-60,None,False),('bottom-low',8,-90,None,False),('opposite-rake',90,-90,[.94,0,.342],False)]:
 fig,ax=plt.subplots(figsize=(10,10),dpi=170);ii=[(m,np.array([.13]*3) if material and k<len(items)-1 else (np.array([.6]*3) if material else color)) for k,(m,color) in enumerate(items)];render(ax,ii,e,a,width=1600,light_direction=light);ax.set_title('Whole context9 · OPEN/UNJOINED · UNAPPROVED');fig.tight_layout();fig.savefig(out/(name+'.png'));plt.close(fig)
(out/'study.json').write_text(json.dumps({'status':'UNAPPROVED OPEN WHOLE INSTALLATION, not connected printable master; no claimed completehistorical/sculpturalpass','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in inputs],'construction':'Same full source-domain surroundings with completecarvingcontactunderlap4px onlywhereothersourcecarvingexists; nofullfreepetalfloor. ONE smooth cotanbiharmonic displacement on backgroundcarving from quietexposedinnerprofile sourceanchors (off0..1.1mm, completeflowermasks distant>.4mm) and proposedconcealed bodylower+.12 contacts. Additive displacement preserves local source fine/medium differences; no original pervertex hardclip, no protection-falloffheightcap. Sourceartistry notknownheighttruth. Weightcaps100, area1e-4 stabilize solveronly; topology/XY unchanged. Anchorconfidence30/contact8/rest.15, Hstrength.5; explicit arrays saved. Actual root/anatomy/rounding/fit remainunapproved. Truecomplete1.8mmarchitecture uncut beneathallornament.', 'precision_revision':'Exact precision operation/differences archived. Source input precision1e-5px, merged equal lattice sourceXY indices; all triangle integer cross-products nonzero, no face deletion. New XY+triangulation and displacement are new candidate, not inherited pass. LU29 newwhole source-returnwarp and FLR A7 diagnostic centre (art REVISE/mfgfail) intentionally shown for integrated context only. Not finalselectedparts.', 'v9_inputs':'LU33 wholeC reverse hypothesis (wholefront32); new FUT4 complete forwardfan and hiddenFULcontinuation; FUR8 crowdedwholegrain/bodyroot proposal; no blanketartaccepted; newFLR10body/cap artpending/STLrejected; remainderoriginalsourcefield. No joinedmaster.', 'installation':'FUL52cap2 rigidZ−1.5; LU26 whole affinegroundanchoredpose replaces invalidrigidshift; newFLRwholebody3 plus independentauthorcapA3; FURbody1 with cap3 (knownunfinishedstyle, no approval), remainingcompanion/BLR/shells/branches stillunderdevelopment. Openbackground, allvolumesunjoined.','printed':False},indent=2)+'\n');(out/'generator.py').write_bytes(Path(__file__).read_bytes())
