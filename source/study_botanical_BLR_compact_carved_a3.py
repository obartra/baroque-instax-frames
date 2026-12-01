"""AUTHOR study: complete BLR compact carved body. UNAPPROVED.
Primary Z is explicit author invention, not recovered source depth. Complete
source-visible projection, unequal contact arcs, fine legacy field residual.
No old P1--7 lamina/maker geometry is imported. Inferred reverse is diagnostic.
"""
import sys,json,hashlib
from pathlib import Path
import numpy as np, trimesh as tm, triangle, shapely
from scipy.interpolate import RBFInterpolator,RegularGridInterpolator,PchipInterpolator
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from PIL import Image
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from critic_mesh_renderer import render
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build/botanical-BLR-compact-carved-a3-2026-11-23';OUT.mkdir(exist_ok=True)
SOURCE=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png'
CONTRACT=ROOT/'quality/source-full-organ-botanical-2026-11-23/frozen-full-organ-contract.json'
FIELD=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy'
organ=next(x for x in json.loads(CONTRACT.read_text())['organs'] if x['id']=='BLR')
outline=np.asarray(organ['proposed_closed_visible_body_study_projection_px'],float)[:-1]
poly=shapely.Polygon(outline);assert poly.is_valid
# Explicit authored Cartesian Z stations (mm). These are whole-organ body
# stations, not brightness values or seven separate padded face masks.
ROWS=[(874,[(1015,3.7),(1025,3.8),(1035,3.6)]),(883,[(992,4.1),(1006,4.5),(1021,4.4),(1038,4.2),(1051,3.3)]),(894,[(980,3.2),(992,3.5),(1008,4.1),(1025,4.9),(1041,4.4),(1053,2.9)]),(904,[(973,3.6),(983,4.6),(993,3.9),(1007,5.2),(1021,4.7),(1037,4.9),(1058,3.3)]),(916,[(963,3.4),(975,5.3),(986,4.7),(998,4.4),(1013,4.1),(1027,5.5),(1040,5.9),(1055,4.4),(1071,3.0)]),(927,[(959,3.6),(973,5.2),(984,5.9),(998,4.8),(1012,4.8),(1024,5.8),(1037,6.7),(1051,5.4),(1068,4.6),(1077,3.0)]),(937,[(958,3.5),(970,5.5),(982,7.0),(996,6.8),(1008,5.9),(1020,6.5),(1035,6.5),(1050,5.9),(1066,4.7),(1077,3.0)]),(948,[(959,3.4),(972,5.9),(985,7.3),(1000,7.7),(1015,8.0),(1026,7.7),(1038,6.2),(1051,6.6),(1064,5.3),(1076,3.0)]),(961,[(964,3.1),(979,6.0),(993,8.0),(1009,8.5),(1025,7.8),(1041,7.0),(1055,5.8),(1070,3.4)]),(974,[(976,3.0),(991,6.4),(1007,7.4),(1022,7.4),(1038,6.4),(1055,4.4),(1060,3.0)]),(984,[(993,3.1),(1006,5.3),(1020,5.7),(1034,4.9),(1046,3.2)]),(990,[(1007,2.9),(1018,3.5),(1031,3.1)])]
knots=np.array([[x,y,z] for y,rs in ROWS for x,z in rs])
rbf=RBFInterpolator(knots[:,:2],knots[:,2],kernel='thin_plate_spline',smoothing=.8)
# Exact polygonal source-proposal exterior; .7px interior sample. Boundary is
# deliberately not inferred from old visible-face unions.
ring=[]
for a,b in zip(outline,np.roll(outline,-1,axis=0)):
 n=max(1,int(np.ceil(np.linalg.norm(b-a)/.7)));ring.extend(a+(b-a)*np.arange(n)[:,None]/n)
ring=np.asarray(ring);nring=len(ring)
xx,yy=np.meshgrid(np.arange(958,1078,.7),np.arange(874,991,.7));inside=shapely.contains_xy(poly,xx,yy)
points=np.vstack([ring,np.c_[xx[inside],yy[inside]]]);seg=np.c_[np.arange(nring),np.roll(np.arange(nring),-1)]
t=triangle.triangulate({'vertices':points,'segments':seg},'pQ');px=t['vertices'];faces=t['triangles'][:,::-1]
assert np.allclose(px[:nring],ring)
primary=rbf(px)
# Source-specific contact folds: unequal arcs, different cross sections and
# endpoint burial. Profiles alter the WHOLE connected surface, not separate
# padded ribbons. Each numerical crest/hollow is explicitly authored.
SEAMS=[
 {'id':'rear-left-return','path':[[975,907],[982,902],[992,898],[1000,898],[1006,901]],'crest':.38,'crest_width':2.9,'hollow':-.48,'hollow_side':1,'hollow_offset':4,'hollow_width':4.6},
 {'id':'rear-right-shoulder','path':[[1008,893],[1014,886],[1023,884],[1034,887],[1043,896]],'crest':.30,'crest_width':3.8,'hollow':-.43,'hollow_side':1,'hollow_offset':5,'hollow_width':5.5},
 {'id':'inner-unequal-scalloped-row','path':[[989,922],[993,914],[1001,908],[1011,905],[1018,906],[1026,910],[1034,908],[1043,913]],'crest':.56,'crest_width':2.0,'hollow':-.72,'hollow_side':1,'hollow_offset':4.0,'hollow_width':3.7},
 {'id':'left-high-front-wrap','path':[[972,941],[977,932],[984,926],[990,929],[997,934],[1005,933],[1013,936]],'crest':.43,'crest_width':2.4,'hollow':-.65,'hollow_side':-1,'hollow_offset':3.6,'hollow_width':3.7},
 {'id':'principal-front-crown','path':[[991,957],[999,948],[1008,942],[1015,938],[1022,938],[1028,943],[1034,954]],'crest':.34,'crest_width':3.0,'hollow':-.73,'hollow_side':-1,'hollow_offset':3.4,'hollow_width':3.8},
 {'id':'inner-right-return','path':[[1041,905],[1045,912],[1048,922],[1049,934],[1044,945]],'crest':.39,'crest_width':2.7,'hollow':-.5,'hollow_side':-1,'hollow_offset':4,'hollow_width':4.5},
 {'id':'right-overlap-to-root','path':[[1035,956],[1042,949],[1050,941],[1056,942],[1055,953],[1051,968],[1042,981],[1029,988]],'crest':.25,'crest_width':2.3,'hollow':-.43,'hollow_side':1,'hollow_offset':2.8,'hollow_width':3.5},
 {'id':'left-curved-contact','path':[[990,933],[985,946],[986,960],[992,976],[1007,988]],'crest':.13,'crest_width':2.7,'hollow':-.45,'hollow_side':1,'hollow_offset':1.4,'hollow_width':2.6}]
def seam_profile(q,s):
 p=np.asarray(s['path'],float);arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];u=np.linspace(0,arc[-1],int(arc[-1]*6)+1)
 c=np.c_[PchipInterpolator(arc,p[:,0])(u),PchipInterpolator(arc,p[:,1])(u)];d,i=cKDTree(c).query(q);tan=np.gradient(c,axis=0);tan/=np.maximum(np.linalg.norm(tan,axis=1)[:,None],1e-12)
 normal=np.c_[-tan[:,1],tan[:,0]];signed=np.sum((q-c[i])*normal[i],axis=1)
 end=np.minimum(u[i],arc[-1]-u[i]);fade=np.clip(end/6,0,1);fade=fade*fade*(3-2*fade)
 w=np.exp(-(signed/s['crest_width'])**2)*s['crest']+s['hollow']*np.exp(-((signed-s['hollow_side']*s['hollow_offset'])/s['hollow_width'])**2)
 return w*fade*np.exp(-np.maximum(d-abs(signed),0)**2/4)
folds=sum(seam_profile(px,s) for s in SEAMS)
# Existing source field supplies ONLY a bounded fine-detail residual. No raw
# scalar primary depth or low-frequency silhouette-fill floor is retained.
h=np.load(FIELD);res=h-gaussian_filter(h,3.2)
detail=RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),res)(px[:,::-1]);detail=np.clip(detail,-.23,.23)*.75
# At actual margin detail is suppressed to protect the broad turning surface.
bdist=shapely.distance(shapely.points(px),poly.boundary);detail*=np.minimum(bdist/3,1)
# A few unequal tiny interior forms remain PARTLY TUCKED, all connected to the
# compact underlying body. These are local creased sublobes, not a bead array.
CENTRE=[(997.7,925.3,1.6,1.8,.26),(1002.4,923.2,2.0,1.55,.34),(1007.0,921.2,1.55,1.8,.38),(1012.1,920.1,1.7,1.3,.31),(1017.3,921.4,1.8,1.5,.42),(1021.5,924.2,1.4,1.9,.29),(1010.6,925.7,1.6,1.3,.23),(1017.3,926.5,1.8,1.1,.25)]
centre=np.zeros(len(px))
for x,y,sx,sy,a in CENTRE:centre+=a*np.exp(-.5*((px[:,0]-x)/sx)**2-.5*((px[:,1]-y)/sy)**2)
# A3 primary body lower/less mound-like than superseded A1. Fine and medium
# source residuals are separate declared layers, not primary depth recovery.
primary=2.3+(primary-2.3)*.77
# Preserve a bounded source-specific medium fold rhythm. This is an untrusted
# design substrate and carries NO claim that illustrated brightness is real Z.
mediumfield=gaussian_filter(h,2.0)-gaussian_filter(h,8.0)
medium=RegularGridInterpolator((np.arange(h.shape[0]),np.arange(h.shape[1])),mediumfield)(px[:,::-1]);medium=np.clip(medium,-.50,.50)*.42*np.minimum(bdist/4,1)
z=primary+.64*folds+detail+centre+medium
# A deliberately authored actual C-turn through the principal foreground crown.
# This modifies XYZ in the INTERNAL lip band, leaving the whole exterior fixed.
# Signed-normal coordinate may reverse: this is not a scalar heightfield lip.
turnpath=np.array([[991,957],[999,948],[1008,942],[1015,938],[1022,938],[1028,943],[1034,954]],float)
a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(turnpath,axis=0),axis=1))];u=np.linspace(0,a[-1],int(a[-1]*8))
cpath=np.c_[PchipInterpolator(a,turnpath[:,0])(u),PchipInterpolator(a,turnpath[:,1])(u)];dist,ix=cKDTree(cpath).query(px)
tan=np.gradient(cpath,axis=0);tan/=np.linalg.norm(tan,axis=1)[:,None];normal=np.c_[-tan[:,1],tan[:,0]];sn=np.sum((px-cpath[ix])*normal[ix],axis=1)
# Stations are in source normal px and author Z mm, not source observations.
turn_s=np.array([-10,-7,-4,-2,0,1.5,3.4,6.0,10.0])
turn_n=np.array([-10,-7,-3.0,-.7,.8,.5,-.35,4.0,10.0])
turn_z=np.array([0,0,.20,.70,.80,.40,-.20,-.10,0])
wt=np.minimum(np.minimum(u[ix],a[-1]-u[ix])/10,1).clip(0,1);wt=wt*wt*(3-2*wt)
wt*=np.minimum(bdist/7,1);wt*=np.clip((12-dist)/2,0,1)
use=(sn>=-10)&(sn<=10);wt*=use
edgefade=np.clip((10-abs(sn))/2.5,0,1);wt*=edgefade*edgefade*(3-2*edgefade)
newn=PchipInterpolator(turn_s,turn_n,extrapolate=True)(np.clip(sn,-10,10));newz=PchipInterpolator(turn_s,turn_z,extrapolate=True)(np.clip(sn,-10,10))
# Residual detail is retained on the authored turn, small enough not to author
# its section or replace the deliberately descending/returned surface.
xyz_px=px+normal[ix]*(wt*(newn-sn))[:,None]
z=z+newz*wt
F=.0944206008583691
v=np.c_[(xyz_px[:,0]-627)*F,(628-xyz_px[:,1])*F,z]
np.savez_compressed(OUT/'whole-bud-authored-top-exact.npz',vertices=v,faces=faces,source_px=px,authored_projected_px=xyz_px,primary_z=primary,authored_fold_delta=folds,legacy_fine_residual=detail,legacy_medium_residual=medium,authored_turn_weight=wt,authored_centre_delta=centre)
front=tm.Trimesh(v,faces,process=False);front.export(OUT/'whole-bud-authored-top.ply')
# New inferred full reverse: outer body rounds into a narrower reverse. No
# vertical silhouette extrusion, constant offset skin, added collar or calyx.
# Root/installation is unknown; this diagnostic reverse is NOT a back master.
vv=[v];ff=[faces];prev=np.arange(nring);rz=z[:nring];c=np.array([1017.,951.])
for k in range(1,49):
 a=k/48;theta=a*np.pi/2
 q=ring*(1-.48*(1-np.cos(theta)))+c*.48*(1-np.cos(theta))
 zz=1.4+(rz-1.4)*(1-np.sin(theta))
 ids=np.arange(len(np.vstack(vv)),len(np.vstack(vv))+nring);nv=np.c_[(q[:,0]-627)*F,(628-q[:,1])*F,zz];vv.append(nv)
 for i in range(nring):
  j=(i+1)%nring;ff.append(np.array([[prev[i],ids[i],ids[j]],[prev[i],ids[j],prev[j]]]))
 prev=ids
# Constrained reverse triangulation, same boundary; constant .8mm inferred rear.
q=ring*.52+c*.48;bt=triangle.triangulate({'vertices':q,'segments':seg},'pQ');off=len(np.vstack(vv));bv=np.c_[(bt['vertices'][:,0]-627)*F,(628-bt['vertices'][:,1])*F,np.full(len(bt['vertices']),1.4)]
# Reuse last ring vertices exactly, append only any new reverse vertices.
assert np.allclose(bt['vertices'][:nring],q)
mapidx=np.r_[prev,np.arange(off,off+len(bv)-nring)];vv.append(bv[nring:]);ff.append(mapidx[bt['triangles']])
solid=tm.Trimesh(np.vstack(vv),np.vstack(ff),process=False);solid.fix_normals();solid.export(OUT/'whole-bud-inferred-solid.stl');solid.export(OUT/'whole-bud-inferred-solid.ply')
np.savez_compressed(OUT/'whole-bud-inferred-solid-exact.npz',vertices=solid.vertices,faces=solid.faces)
# Source-only context comparator uses original pixels, never a cosmetic render.
im=Image.open(SOURCE).convert('RGB');crop=im.crop((942,864,1106,1009));crop.resize((820,725)).save(OUT/'source-context-original.png')
fig,ax=plt.subplots(figsize=(8,7));ax.imshow(im);ax.set_xlim(946,1095);ax.set_ylim(1003,864);ax.plot(*np.r_[outline,outline[:1]].T,color='cyan',lw=1)
for s in SEAMS:ax.plot(*np.array(s['path']).T,lw=1,label=s['id'])
ax.scatter(knots[:,0],knots[:,1],s=6,c=knots[:,2],cmap='plasma');ax.set_title('AUTHOR A3 source paths + invented Z stations (mm)');ax.legend(fontsize=5);fig.tight_layout();fig.savefig(OUT/'authored-paths-and-stations-source-overlay.png',dpi=180);plt.close(fig)
# All rendered evidence uses actual triangles, no normal map/displacement.
views=[('front',90,-90,None),('left-oblique',30,-125,None),('right-oblique',30,-55,None),('bottom-low',10,-90,None),('rake-left',90,-90,[-.94,0,.342]),('rake-right',90,-90,[.94,0,.342]),('reverse',-90,-90,None)]
for name,e,a,light in views:
 fig,ax=plt.subplots(figsize=(7,7),dpi=130);render(ax,[(solid,np.array([.60]*3))],e,a,width=1000,light_direction=light);ax.set_title('BLR complete compact carved A3 · AUTHOR / UNAPPROVED',fontsize=10);fig.tight_layout();fig.savefig(OUT/(name+'.png'));plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=140)
for ax,(name,*_) in zip(axs.flat,views):ax.imshow(Image.open(OUT/(name+'.png')));ax.axis('off');ax.set_title(name)
fig.tight_layout();fig.savefig(OUT/'actual-six-views.png');plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(12,7),dpi=140)
axs[0].imshow(crop);axs[0].set_title('Original source whole body + context');axs[0].axis('off')
axs[1].imshow(Image.open(OUT/'front.png'));axs[1].set_title('Exact actual geometry · A3 authored / UNAPPROVED');axs[1].axis('off')
fig.tight_layout();fig.savefig(OUT/'source-versus-whole-bud-actual-front.png');plt.close(fig)
# Equal-axis actual triangle sections in source coordinate locations.
fig,axs=plt.subplots(2,3,figsize=(15,8),dpi=150);segments={}
for ax,(axis,pcoord) in zip(axs.flat,[(1,895),(1,914),(1,938),(1,960),(0,990),(0,1037)]):
 n=np.eye(3)[axis];origin=np.zeros(3);origin[axis]=(628-pcoord)*F if axis==1 else (pcoord-627)*F
 sec=solid.section(plane_normal=n,plane_origin=origin);runs=[]
 if sec is not None:
  for ent in sec.entities:
   run=ent.discrete(sec.vertices);runs.append(run)
   if axis==1:ax.plot(run[:,0]/F+627,run[:,2],lw=.8)
   else:ax.plot(628-run[:,1]/F,run[:,2],lw=.8)
 segments[f'{axis}-{pcoord}']=[r.tolist() for r in runs]
 ax.set_title(('source y=' if axis==1 else 'source x=')+str(pcoord));ax.set_ylabel('authored Z mm');ax.set_xlabel('source x px' if axis==1 else 'source y px');ax.set_aspect(1/F);ax.grid(alpha=.25)
fig.suptitle('Actual closed study triangle sections · equal physical axes · inferred reverse');fig.tight_layout();fig.savefig(OUT/'exact-sections-equal-mm.png');plt.close(fig)
(OUT/'exact-section-polylines.json').write_text(json.dumps(segments))
inputs=[SOURCE,CONTRACT,FIELD,ROOT/'quality/source-BLR-broad-turns-addendum-2026-11-23/report.txt',Path(__file__)]
meta={'status':'AUTHOR GEOMETRY STUDY — UNAPPROVED, no author selfapproval','role_change':'Explicit parent instruction switched historian to author; independent roles must review this geometry','construction':'One complete connected source-proposal body with explicitly authored Cartesian broad Z stations, source-located unequal crest/hollow profiles, bounded fine/medium legacy field residual and authored non-heightfield XYZ principal C-return. No P1--7 face union, repeated lamina rows or old maker mesh.','primary_z_origin':'All numerical primary depth invented by author, not a measurement or brightness conversion','source_projection':'Frozen approximate BLR whole visible-body proposal; upper-right connector hidden behind FLR remains inferred; not cutting authority','fine_residual':'0.75*(raw source integrated field minus Gaussian sigma3.2px), clipped +/-0.23mm before scale, faded to0 at source margin. Only detail, not primary anatomy. Uncalibrated scalar artifacts may remain.','reverse':'New author inference, curved retreat inside silhouette to narrower flat1.4mm diagnostic reverse. No source observation or installation/back/profile approval.','root':'No new calyx/collar/pad/stalk. Existing source bottom gathering retained in projection; installed contact unresolved.','units':'native frame mm; source pixel mapping x=(px-627)*.0944206008583691, y=(628-py)*same','inputs':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in inputs],'source_author_z_stations':knots.tolist(),'a3_primary_scaling':'2.3+(station_field-2.3)*.77','a3_medium_residual':'0.42*clip(Gaussian(raw,2)-Gaussian(raw,8),+/-0.50), fade to boundary','a3_crown_turn':{'source_path':turnpath.tolist(),'signed_normal_stations_px':turn_s.tolist(),'authored_normal_positions_px':turn_n.tolist(),'authored_Z_delta_mm':turn_z.tolist(),'change':'relative-depth continuous turn instead of superseded A2 absolute-Z splice','endpoint_and_boundary_fade':True,'numerical_depth_is_invented':True},'authored_source_contact_profiles':SEAMS,'small_tucked_centre_lobes':CENTRE,'geometry':{'top_vertices':len(v),'top_faces':len(faces),'solid_vertices':len(solid.vertices),'solid_faces':len(solid.faces),'watertight':bool(solid.is_watertight),'winding_consistent':bool(solid.is_winding_consistent),'volume_mm3':float(solid.volume),'bounds_mm':solid.bounds.tolist(),'z_range_mm':[float(z.min()),float(z.max())]},'not_claimed':['source recovered depth','historical authenticity of illustration','independent sculpture verdict','fine carving completed','hidden petal ownership','installed fullframe','printability','user approval']}
(OUT/'study.json').write_text(json.dumps(meta,indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes());print(json.dumps(meta['geometry'],indent=2))
