"""OPEN diagnostic installation of exact current candidates. Not printable."""
from pathlib import Path
import json,hashlib
import numpy as np,trimesh as tm,shapely,triangle
import matplotlib.tri as mtri
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-whole-context-v17-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
inputs=[]
def j(rel):
 p=ROOT/rel;inputs.append(p);return json.loads(p.read_text())
base_path=ROOT/'build/botanical-whole-context-v10-2026-11-23/source-domain.wkt';base=shapely.from_wkt(base_path.read_text());inputs.append(base_path)
contracts=[('FUR','build/botanical-FUR-whole-carving-v1-surface-2026-11-23/projection-contract.json','study_visible_body_projection_px'),('FLR','build/botanical-FLR-whole-carving-v1-surface-2026-11-23/projection-contract.json','study_visible_body_projection_px'),('FUT','build/botanical-FUT-medium-left-pose-v6-2026-11-23/projection-contract.json','study_visible_body_projection_px'),('LM','quality/author-LM-receiving-whole-a1-2026-11-23/source-ownership-proposal.json','whole_visible_gathering_projection_px')]
polys={name:shapely.Polygon(j(rel)[key])for name,rel,key in contracts}
c=j('quality/author-CL-whole-group-a1-2026-11-23/source-ownership-proposal-v2.json');polys['CL']=shapely.Polygon(c['whole_visible_group_projection_px']).difference(shapely.union_all([shapely.Polygon(q['visible_projection_px'])for q in c['ground_interstices']]))
b=j('quality/source-full-organ-botanical-2026-11-23/frozen-full-organ-contract.json');polys['BLR']=shapely.Polygon(next(x for x in b['organs'] if x['id']=='BLR')['proposed_closed_visible_body_study_projection_px'])
# Whole existing surroundings are removed within explicit source-owned study
# bodies; no blanket4px hidden underlap at free petal margins. Source polygons
# are not proof of hidden anatomy. Result remains openly unjoined study.
contract=j('quality/historical-architecture-ownership-whole10-v2-2026-11-23/source-architecture-ownership-contract.json')
quiet=[];names=[];x0,y0,x1,y1=contract['declared_architecture_reference']['hole_source_bounds'];ox0,oy0,ox1,oy1=contract['declared_architecture_reference']['outer_source_bounds']
# Explicit source-positive mat-side reserve: remove old field's 1px sight
# ribbon where quiet rail/source grazing contacts were observed. No rim/mat
# width is changed; complete ornament solids/complete intrusions excluded.
mat_reserve=2.0
for edge,d in contract['clear_exposure_runs'].items():
 key=next(k for k in d if k.startswith('clearly_exposed_full_profile_runs'))
 for a,b in d[key]:
  p=shapely.box(a,oy0,b,y0+mat_reserve)if edge=='top'else shapely.box(a,y1-mat_reserve,b,oy1)if edge=='bottom'else shapely.box(ox0,a,x0+mat_reserve,b)if edge=='left'else shapely.box(x1-mat_reserve,a,ox1,b)
  quiet.append(p);names.append({'edge':edge,'role':'positive observed quiet-profile run','axis_run':[a,b]})
# Partial contacts are source-proposed individual seams, not a universal rail
# exposure width. Uncertainty retreats toward quietprofile, preservescarving.
for ev in contract['source_intrusion_events']:
 if 'complete' in ev['classification'] or 'flower / corner' in ev['classification']:continue
 edge=ev['edge'];q=np.array(ev['approx_visible_contact_trace_xy'],dtype=float);unc=ev['boundary_uncertainty_source_px']
 # Explicit new complete transition endpaths: connect observed contact to
 # neighboring sourcequiet outerfoot at event ROI edges. Prior11 left
 # unassigned strips between traceend andpositivequietruns. These are new
 # authored endpoint hypotheses, not claimed sourceexact/tolerance.
 a,b,c,d=ev['source_ROI']
 # Close endpoint intervals only to independently traced adjacent quiet runs
 # within this trace's declared source uncertainty. These are new author
 # connectors, not narrowing uncertainty or clipping whole source ornaments.
 runs=contract['clear_exposure_runs'][edge]
 runs=runs[next(k for k in runs if k.startswith('clearly_exposed_full_profile_runs'))]
 along0,along1=(a,c)if edge in ['top','bottom']else(b,d)
 starts=[r[0]for r in runs if 0<=r[0]-along1<=unc+1e-9]
 ends=[r[1]for r in runs if 0<=along0-r[1]<=unc+1e-9]
 if starts:along1=min(starts)
 if ends:along0=max(ends)
 if edge in ['top','bottom']:a,c=along0,along1
 else:b,d=along0,along1
 if edge in ['top','bottom']:
  q=q[np.argsort(q[:,0])];boundary=oy0 if edge=='top'else oy1
  q=np.vstack([[a,boundary-unc if edge=='top'else boundary+unc],q,[c,boundary-unc if edge=='top'else boundary+unc]])
 else:
  q=q[np.argsort(q[:,1])];boundary=ox0 if edge=='left'else ox1
  q=np.vstack([[boundary-unc if edge=='left'else boundary+unc,b],q,[boundary-unc if edge=='left'else boundary+unc,d]])

 if edge in ['top','bottom']:
  q=q[np.argsort(q[:,0])];q[:,1]+=unc if edge=='top'else-unc;q[:,1]=np.clip(q[:,1],oy0 if edge=='top'else y1,y0 if edge=='top'else oy1);line=q.tolist();inner=y0+mat_reserve if edge=='top'else y1-mat_reserve;p=shapely.Polygon(line+[[q[-1,0],inner],[q[0,0],inner]])
 else:
  q=q[np.argsort(q[:,1])];q[:,0]+=unc if edge=='left'else-unc;q[:,0]=np.clip(q[:,0],ox0 if edge=='left'else x1,x0 if edge=='left'else ox1);line=q.tolist();inner=x0+mat_reserve if edge=='left'else x1-mat_reserve;p=shapely.Polygon(line+[[inner,q[-1,1]],[inner,q[0,1]]])
 if not p.is_valid:p=shapely.make_valid(p)
 quiet.append(p);names.append({'event':ev['id'],'edge':edge,'new_author_seam_trace':line,'uncertainty_retreat_px':unc,'new_endpoint_extent_source':[along0,along1],'mat_side_quiet_reserve_px':mat_reserve})
# Exhaustive SOURCE-ONLY complement addendum, independently inspected19
# along-axis gaps. Source classifications are not sourceZ or wholebody cutters.
addendum=j('quality/source-architecture-interval-addendum-2026-11-23/proposed-complete-interval-ownership.json')
for rec in addendum['intervals']:
 edge=rec['edge'];a,b=rec['interval'];kind=rec['classification']
 if kind=='COMPLETE_BODY_OCCLUSION':continue
 if kind=='OBSERVED_QUIET_PROFILE':
  p=shapely.box(a,oy0,b,y0+mat_reserve)if edge=='top'else shapely.box(a,y1-mat_reserve,b,oy1)if edge=='bottom'else shapely.box(ox0,a,x0+mat_reserve,b)if edge=='left'else shapely.box(x1-mat_reserve,a,ox1,b)
 else:
  # Explicit partial allocation preserves all uncertain outer-flank material.
  # Numeric transverse source lines below are author selections of the
  # addendum's independently observed inner-profile visibility, not newtight
  # tolerances or a mask at every darksourcecrease.
  if rec['id']in ['G-T1','G-T2','G-T3']:p=shapely.box(a,320,b,y0+mat_reserve)
  elif rec['id']=='G-T4':p=shapely.box(a,322,b,y0+mat_reserve)
  elif rec['id']=='G-B3':p=shapely.box(a,y1-mat_reserve,b,929)
  else:raise ValueError(rec)
 quiet.append(p);names.append({'addendum_id':rec['id'],'edge':edge,'source_interval':[a,b],'classification':kind,'new_author_quiet_domain_wkt':p.wkt,'uncertain_outer_flank_retained':kind!='OBSERVED_QUIET_PROFILE','source_numeric_Z':None})
# Whole source-only all22 ownership addendum is interpreted here as author.
# Only complete positively quiet roles are removed from old field, never
# complete flower solids or uncertain gray faces. No blanket nomination union.
all22=j('quality/source-mat-side-components-whole15-2026-11-23/proposed-all22-source-ownership.json')
for group,g in all22['groups'].items():
 for k,rec in enumerate(g.get('observed_quiet_polygons',[])):
  q=shapely.Polygon(rec['points_px']);assert q.is_valid
  quiet.append(q);names.append({'group':group,'role':rec['role'],'source_polygon':rec['points_px'],'allocation':'new author oldfield quiet-role exclusion only; no wholeorgan solid changed','source_numeric_Z':None})
# Quiet profile and aperture share a soft mutual edge, not an uncertain organ
# edge. Connect those two quiet roles across their complete observed corner.
q=shapely.box(1029,329,1051,350)
quiet.append(q);names.append({'group':'FUR-corner','role':'full connected quiet profile/aperture transition in source-only context, above329 uncertain carving retained','source_polygon':list(q.exterior.coords),'source_numeric_Z':None})
f=all22['full_FUL_postend_region']
for key in ['observed_quiet_profile_polygon_px','observed_quiet_aperture_polygon_px','observed_quiet_profile_aperture_transition_polygon_px']:
 q=shapely.Polygon(f[key]);assert q.is_valid
 quiet.append(q);names.append({'group':'FUL-postend-whole-region','role':key,'source_polygon':f[key],'allocation':'author complete quiet-role field exclusion; full gray-face/uncertain interface untouched','source_numeric_Z':None})
# M22 connected footprint is mixed. Its explicitly quiet horizontal limb only;
# curved actual gray wrap and uncertain transition remain in authored study.
for rec in all22['regions']:
 if rec['id']=='M22':
  for part in rec.get('source_subcompartments',[]):
   if part['class']=='QUIET_PROFILE_OR_APERTURE':
    q=shapely.Polygon(part['proposal_polygon_px']);quiet.append(q);names.append({'id':'M22-quiet-limb','role':part['class'],'source_polygon':part['proposal_polygon_px'],'full_gray_wrap_unchanged':True})
(O/'all22-retained-ownership-status.json').write_text(json.dumps({'status':'New author implementation, not source-only selfapproval','whole_organ_bodies':'All 13 exact WHOLE15 parts unchanged','retained_gray_or_uncertain_regions':[{'id':r['id'],'class':r['ownership_class'],'group':r['group']}for r in all22['regions']if r['ownership_class']not in ['QUIET_APERTURE_GAP','QUIET_APERTURE_OR_ARCHITECTURAL_PROFILE']],'remaining_work':'Gray and uncertain freeedge field remains unapproved. Actual complete replacement bodies must carry source-visible gray faces; do not regard retained narrow field as finished organ or delete it blindly.'},indent=2))
# AUTHOR coherent whole-organ boundary choice within preexisting declared
# source interface uncertainty; never require every old raster fringe. Actual
# complete bodies must physically carry broad gray faces and need fresh review.
choice=j('quality/source-complete-organ-fringe-choice-2026-11-23/proposed-complete-body-and-quiet-ownership.json')
qpath=ROOT/'quality/source-complete-organ-fringe-choice-2026-11-23/proposed-complete-quiet-aperture.wkt';inputs.append(qpath);q=shapely.from_wkt(qpath.read_text());quiet.append(q);names.append({'role':'New author complete quiet aperture complement of four coherent full organ boundary choices','source_proposal_wkt':q.wkt,'source_numeric_Z':None,'limits':'Not a body cutter. Native complete organ bodies are not clipped. Source gray-side survival and boundary choice require independent whole actual review; no inferred pixel/physical tolerance.'})
quiet_arch=shapely.union_all(quiet);(O/'proposed-quiet-architecture-domain.wkt').write_text(quiet_arch.wkt);(O/'individual-source-seam-proposals.json').write_text(json.dumps(names,indent=2)+'\n')
new=base.difference(quiet_arch);raw=new
new=shapely.set_precision(new,1e-5,mode='valid_output')
(O/'old-domain.wkt').write_text(base.wkt);(O/'source-domain.wkt').write_text(new.wkt);(O/'precision-difference.wkt').write_text(raw.symmetric_difference(new).wkt)
vv=[];faces=[]
for p in list(new.geoms)if hasattr(new,'geoms')else[new]:
 if p.is_empty or p.geom_type!='Polygon':continue
 loops=[np.array(p.exterior.coords)[:-1]]+[np.array(r.coords)[:-1]for r in p.interiors];pts=[];seg=[];off=0
 for loop in loops:pts.extend(loop);seg.extend(np.c_[np.arange(len(loop))+off,np.roll(np.arange(len(loop)),-1)+off]);off+=len(loop)
 xmin,ymin,xmax,ymax=p.bounds;xx,yy=np.meshgrid(np.arange(np.ceil(xmin/2)*2,xmax,2),np.arange(np.ceil(ymin/2)*2,ymax,2));inside=shapely.contains_xy(p,xx,yy);pts.extend(np.c_[xx[inside],yy[inside]]);d={'vertices':np.array(pts),'segments':np.array(seg)}
 if p.interiors:d['holes']=[list(shapely.Polygon(r).representative_point().coords[0])for r in p.interiors]
 d['vertices']=np.rint(d['vertices']*1e5);
 if 'holes'in d:d['holes']=(np.asarray(d['holes'])*1e5).tolist()
 t=triangle.triangulate(d,'pQ');faces.extend(t['triangles'][:,::-1]+len(vv));vv.extend(t['vertices']/1e5)
px=np.array(vv);ff=np.array(faces);lattice=np.rint(px*1e5).astype('i8');assert abs(px-lattice/1e5).max()<1e-8
uniq,inv=np.unique(lattice,axis=0,return_inverse=True);px=uniq/1e5;ff=inv[ff];a=uniq[ff[:,1]]-uniq[ff[:,0]];b=uniq[ff[:,2]]-uniq[ff[:,0]];assert np.all(a[:,0]*b[:,1]-a[:,1]*b[:,0]!=0)
p=ROOT/'build/botanical-whole-context-v9-2026-11-23/surroundings-open-exact.npz';inputs.append(p);old=np.load(p);v=old['vertices'];f=old['faces'];oldpx=np.c_[v[:,0]/F+627,628-v[:,1]/F]
# Actual original piecewise linear field, not source re-sampling/re-solving.
tri=mtri.Triangulation(oldpx[:,0],oldpx[:,1],f[:,::-1]);interp=mtri.LinearTriInterpolator(tri,v[:,2]);z=interp(px[:,0],px[:,1]);missing=np.ma.getmaskarray(z);fallback=[]
for delta in [(1e-7,0),(-1e-7,0),(0,1e-7),(0,-1e-7),(1e-6,0),(-1e-6,0),(0,1e-6),(0,-1e-6)]:
 ids=np.flatnonzero(missing)
 if not len(ids):break
 zz=interp(px[ids,0]+delta[0],px[ids,1]+delta[1]);ok=~np.ma.getmaskarray(zz);z[ids[ok]]=zz[ok];fallback.extend([{'id':int(i),'source_xy':px[i].tolist(),'query_offset_px':delta}for i in ids[ok]]);missing=np.ma.getmaskarray(z)
np.savez_compressed(O/'outside-field-query-diagnostic.npz',source_xy=px[missing])
# Four precision-boundary points only: evaluate exact nearest actual triangle
# when separation is <=1e-5 sourcepx. Never extend a field across a bay.
if missing.any():
 from shapely.ops import nearest_points
 pp=shapely.polygons(oldpx[f]);tree=shapely.STRtree(pp)
 for k in np.flatnonzero(missing):
  pt=shapely.Point(px[k]);i=int(tree.nearest(pt));dist=pt.distance(pp[i]);assert dist<=1e-5,(px[k],dist)
  q=np.array(nearest_points(pt,pp[i])[1].coords[0]);t=oldpx[f[i]];bary=np.linalg.solve(np.column_stack([t[1]-t[0],t[2]-t[0]]),q-t[0]);bary=np.maximum([1-bary.sum(),*bary],0);bary/=bary.sum();z[k]=bary@v[f[i],2]
  fallback.append({'id':int(k),'source_xy':px[k].tolist(),'actual_source_query':q.tolist(),'native_old_face':i,'distance_px':dist,'bounded_precision_boundary_projection':True})
missing=np.ma.getmaskarray(z);assert not missing.any(),'uncovered field, no generalnearestfill'

# One smooth displacement of the newly source-owned remaining contactfield.
# No per-vertex profile-height cap, widenedrail or newmaterial. Entireflower/
# scrollsolids remain unchanged. This is new author geometry, notsourceproof.
from scipy import sparse
from scipy.sparse.linalg import spsolve
xy=np.c_[(px[:,0]-627)*F,(628-px[:,1])*F];z=np.asarray(z);prior_z=z.copy();dist=shapely.distance(shapely.points(px),quiet_arch)*F
anchors=dist<1e-7;off=np.maximum(abs(xy[:,0])-39.137339055794,abs(xy[:,1]-.188841201717)-27.334763948498);profile=np.interp(off,[0,.25,.5,.8,1.1,1.4,1.8],[1.65,1.65,2,2.35,2,1.6,1.301]);target=np.zeros(len(z));target[anchors]=profile[anchors]-z[anchors];conf=np.full(len(z),.12);conf[dist>.85]=10000.;conf[anchors]=1e7
rows=[];cols=[];values=[]
for aa,bb,cc in [(0,1,2),(1,2,0),(2,0,1)]:
 e=xy[ff[:,aa]]-xy[ff[:,cc]];g=xy[ff[:,bb]]-xy[ff[:,cc]];cross=e[:,0]*g[:,1]-e[:,1]*g[:,0];cw=np.clip((e*g).sum(1)/np.maximum(abs(cross),1e-12)*.5,-100,100);ia,ib=ff[:,aa],ff[:,bb]
 for a,b,w in [(ia,ib,-cw),(ib,ia,-cw),(ia,ia,cw),(ib,ib,cw)]:rows.extend(a);cols.extend(b);values.extend(w)
L=sparse.coo_matrix((values,(rows,cols)),shape=(len(xy),len(xy))).tocsr();area=np.zeros(len(xy));e=xy[ff[:,1]]-xy[ff[:,0]];g=xy[ff[:,2]]-xy[ff[:,0]];ta=abs(e[:,0]*g[:,1]-e[:,1]*g[:,0])*.5
for k in range(3):np.add.at(area,ff[:,k],ta/3)
H=L.T@sparse.diags(1/np.maximum(area,1e-4))@L
print('new source-owned contactwarp solve',len(z),int(anchors.sum()),flush=True);delta=spsolve(.04*H+sparse.diags(conf),conf*target);assert np.isfinite(delta).all();z=z+delta
np.savez_compressed(O/'source-contact-displacement.npz',prior_native_PL_Z=prior_z,target_delta=target,confidence=conf,solved_delta=delta,quiet_architecture_boundary_anchor=anchors,distance_to_quiet_source_seams_mm=dist)
(O/'contact-operation.json').write_text(json.dumps({'status':'new source-guided contactgeometry, unapproved','max_displacement_mm':float(abs(delta).max()),'min_max_delta_mm':[float(delta.min()),float(delta.max())],'anchors':int(anchors.sum()),'max_anchor_residual_mm':float(abs(z[anchors]-profile[anchors]).max()),'body_solids_changed':False,'whole_annotation':'Onlyremainingmixedcontactfield reposed; fullornament/rimnative solidsunchanged. Newlysource-owned quietarchitecture domain belongsactualrim. Partialsourcepathsuncertain2–4px retained asdeclaration; no source-derivednumericZ, clippingprincipalbodies, pads/bands or universalheightcap. Exactnewfieldmustbeindependentlycompared atallcontacts.'},indent=2)+'\n')
vv=np.c_[xy,z];np.savez_compressed(O/'surroundings-open-exact.npz',vertices=vv,faces=ff)
items=[('surroundings',tm.Trimesh(vv,np.vstack([ff,ff[:,::-1]]),process=False))]
parts=[('FUL','build/botanical-FUL-preserved-margin-back-v52-2026-11-23/body-exact-solid.npz',-1.5),('FUL-centre','build/botanical-seedhead-coplanar-patch-v2-2026-11-23/cap-exact-solid.npz',-1.5),('LU','build/botanical-LU-feeding-pose-v35-2026-11-23/body-exact-solid.npz',0),('FUT','build/botanical-FUT-root-embedding-body8-2026-11-23/body-exact-solid.npz',0),('FUT-centre','quality/author-FUT-upper-hierarchy-a6-2026-11-23/frozen-build/centre-exact-solid.npz',0),('FUR','build/botanical-FUR-selective-whole-grains-r13-2026-11-23/body-exact-solid.npz',0),('FUR-centre','build/botanical-FUR-selective-whole-grains-r13-2026-11-23/centre-exact-solid.npz',0),('FLR','build/botanical-FLR-radial-root-r14-2026-11-23/FLR-body-root-r14-exact.npz',0),('FLR-centre','quality/author-FLR-upper-whole-grains-r16-2026-11-23/frozen-build/FLR-centre-r16-exact.npz',0),('BLR','build/botanical-BLR-compound-return-r29-2026-11-23/whole-exact-solid.npz',0),('LM','quality/author-LM-complete-faces-a3-2026-11-23/LM3-whole-exact.npz',0),('CL','build/botanical-CL-complete-faces-v19-2026-11-23/body-exact-solid.npz',0),('rim','build/botanical-uncut-architecture-v1-2026-11-23/rim-exact-solid.npz',0)]
for name,rel,dz in parts:
 p=ROOT/rel;inputs.append(p);d=np.load(p);v=d['vertices'].copy();v[:,2]+=dz;m=tm.Trimesh(v,d['faces'],process=False);items.append((name,m));np.savez_compressed(O/(name+'-exact.npz'),vertices=v,faces=d['faces'])
p=ROOT/'build/botanical-recarved-whole-study-v2-2026-11-23/gray-mat-reserve-only.stl';inputs.append(p);items.append(('mat',tm.load(p,process=False)))
meta={'status':'UNAPPROVED WORK IN PROGRESS; OPEN/UNJOINED actual candidates, not a printable master or user approval request','printed':False,'parts':[{'name':n,'input':r,'installed_dz_mm':z}for n,r,z in parts],'inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in inputs],'construction':'New17 applies complete proposed quiet aperture complement of coherent four full-organ outlines, no native body crop or arbitrary buffer; full gray-side/uncertain boundary actual review pending. Installs new BLR29 full body (bounded primary/edge keep but medium/fine REVISE), BODY8 root repair unapproved, FLR16 exact isolated keep. Otherheld parts explicitly remain; no approval inheritance. New16 applies whole source-classified quiet domains from all22/postFUL source addendum to field only, not automatic all22cut. Gray-body and uncertain edge fields retained for full-organ ownership assessment; same13actual parts. New15 removes remaining old mat-side field to its actual2px extent in already source-owned quiet/partial profile ranges; actual rim/mat/bodies are unchanged. Explicit quiet-profile polygon beyond FUL source309..318/y330..336.5 removes old detached reserve, no flower triangle cut or field-height cap. New14 adds explicit whole19gap sourceclassification allocation;12quiet intervals becomequietfieldremoval;4ambiguousouterflanks/1partialretainoutermaterial withonlyobservedinnerprofileexposure;2completeocclusionsunaltered. New13 field-only ownership:prior1.5sourcepx mat-side quiet reserve and traceend connectors to actualadjacentquiet runs within declared uncertainty; no addedmaterial. Subset of exactwhole10domain with new individually source-owned quietarchitectureseams and oneexplicitfullcontactwarp; no addedbands/railwidth or ornamentbodycrop. New triangulation, unchangedpriorPL sculpturalfield outsidecuts subject to bounded boundaryqueries. Existing complete narrow rim retained uncut. Candidate bodies unchanged; FUL rigid−1.5 only. Display doubles openfield faces only; not a physicalreverse. Contextcontacts/joins/neighbor sourceownership still unapproved. CL19/LM3/FUTA6centre/BLR29medium-fine knownpending or REVISE; BODY8 engineeringpending, FLR16 boundedisolatedkeep; FUR13 isolatedboundedpass not fullmasterpass.','precision_difference_px2':raw.symmetric_difference(new).area,'new_domain_outside_old_px2':new.difference(base).area,'bounded_boundary_queries':fallback}
(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('assembled',sum(len(m.faces)for _,m in items),'triangles',len(fallback),'boundaryqueries',flush=True)
import gc
for name,e,az,light,material in [('front-clay',90,-90,None,False),('front-material',90,-90,None,True),('left-oblique',25,-120,None,False),('right-oblique',25,-60,None,False),('bottom-low',8,-90,None,False),('opposite-rake',90,-90,[.94,0,.342],False),('reverse-rake',90,-90,[-.94,0,.342],False)]:
 fig,ax=plt.subplots(figsize=(10,10),dpi=155);ii=[(m,np.array([.72]*3)if n=='mat'else np.array([.13]*3)if material else np.array([.6]*3))for n,m in items];render(ax,ii,e,az,width=1450,light_direction=light);ax.set_title('Botanical whole17 · WORK IN PROGRESS · OPEN/UNJOINED');fig.tight_layout();fig.savefig(O/(name+'.png'));plt.close(fig);gc.collect();print(name,flush=True)
