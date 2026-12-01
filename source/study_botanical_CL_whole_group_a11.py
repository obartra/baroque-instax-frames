"""AUTHOR A11 complete connected CL field-body reworking. UNAPPROVED.
Original image-derived medium/fine residual is untrusted, not recovered Z.
Whole broad turns, variable reverse and edge closure are authored. No maker pass.
"""
from pathlib import Path
import sys,json,hashlib
import numpy as np,trimesh as tm,shapely,triangle
from scipy.interpolate import RBFInterpolator,RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from PIL import Image
from critic_mesh_renderer import render
from render_utils import plt
R=Path(__file__).resolve().parents[1];O=R/'build/botanical-CL-whole-group-a11-2026-11-23';O.mkdir(exist_ok=True)
C=R/'quality/author-CL-whole-group-a1-2026-11-23/source-ownership-proposal-v2.json';S=R/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png';H=R/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy';F=.0944206008583691
j=json.loads(C.read_text());outer=shapely.Polygon(j['whole_visible_group_projection_px']);gs=[shapely.Polygon(g['visible_projection_px']) for g in j['ground_interstices']];ground=shapely.union_all(gs);body=outer.difference(ground)
assert body.is_valid and body.geom_type=='Polygon'
# XYZ controls are authored visible broad section proposals, not source Z.
P=[]
def row(y,xzs):
 for x,z in xzs:P.append([x,y,z])
row(895,[(55,3.2),(62,4.0),(77,3.8),(82,2.8)])
row(910,[(54,2.8),(67,3.8),(80,4.3),(88,3.4)])
row(920,[(60,2.7),(77,3.7),(91,4.3),(110,5.0),(127,5.0),(140,4.7)])
row(930,[(72,3.3),(83,4.5),(96,6.0),(112,6.7),(128,6.6),(143,5.8),(155,4.3)])
row(940,[(68,2.8),(78,4.2),(88,5.5),(99,5.8),(111,5.4),(126,5.1),(140,6.5),(155,6.3),(166,4.3),(203,4.6),(211,5.2),(218,3.8)])
row(952,[(65,2.8),(76,3.8),(86,4.6),(96,5.9),(105,5.2),(113,4.0),(125,3.8),(138,5.6),(151,6.8),(166,5.4),(175,3.4),(182,3.4),(188,4.7),(199,5.8),(210,5.4),(221,3.8),(231,3.1)])
row(965,[(79,3.0),(87,4.2),(97,5.0),(106,3.2),(119,3.2),(134,4.7),(150,6.7),(166,6.3),(178,3.8),(185,3.9),(196,5.6),(207,5.8),(219,4.8),(233,3.3)])
row(980,[(48,2.8),(63,4.1),(77,4.4),(87,3.0),(95,2.6),(141,4.0),(153,6.5),(164,6.9),(176,4.6),(184,4.7),(195,6.0),(206,5.7),(220,4.8),(231,3.5)])
row(995,[(39,3.0),(49,5.0),(61,5.8),(76,5.8),(89,5.0),(101,3.1),(145,4.2),(156,6.6),(167,6.5),(180,5.3),(194,6.1),(207,5.2),(219,4.8),(232,3.6)])
row(1008,[(41,3.0),(50,4.9),(58,4.8),(70,3.6),(82,4.2),(93,5.4),(106,4.7),(115,3.2),(142,4.6),(153,6.4),(166,6.4),(180,5.9),(196,5.7),(213,4.7),(225,3.6)])
row(1023,[(53,3.1),(63,2.8),(86,2.8),(96,4.9),(108,5.2),(118,3.5),(132,3.5),(145,5.7),(157,6.7),(174,6.0),(192,5.3),(211,4.2),(223,3.4)])
row(1038,[(80,2.7),(92,4.5),(105,5.7),(119,5.7),(135,6.4),(151,6.5),(170,5.8),(193,5.7),(214,5.4),(235,4.7),(255,3.8)])
row(1050,[(68,2.8),(80,4.1),(95,5.5),(110,6.3),(128,6.4),(145,6.1),(163,5.8),(183,6.0),(204,6.0),(223,5.5),(244,5.1),(265,4.0)])
row(1063,[(63,2.8),(76,4.4),(91,5.8),(106,6.4),(122,5.6),(138,4.2),(154,3.6),(171,4.4),(186,5.6),(202,6.0),(219,5.6),(239,4.8),(259,4.9),(278,4.2),(294,3.4)])
row(1076,[(62,2.7),(73,4.0),(86,5.8),(100,6.3),(112,5.4),(125,3.5),(137,2.4),(155,2.3),(175,3.7),(185,4.6),(194,5.3),(209,4.8),(226,5.4),(243,5.2),(258,4.1),(271,3.0),(291,3.1)])
row(1087,[(67,2.8),(79,4.5),(93,5.9),(105,6.3),(115,6.0),(124,3.9),(183,3.1),(194,4.1),(211,3.6),(224,4.3),(240,3.5),(253,3.2),(264,2.8)])
row(1098,[(77,2.8),(90,4.3),(104,4.8),(117,3.5),(221,2.8),(231,2.7)])
row(1106,[(94,2.5),(105,2.8)])
P=np.array(P,float)
# Fresh authored section station values: actual front-source depth is unknown.
# Each whole body receives a different broad section/cant range, rather than
# compressing an existing closed mesh. These change the primary before the
# retained fine/medium source-field residual is applied.
q=P[:,:2];newz=np.empty(len(P));upper=(q[:,1]<1034)&(q[:,0]<180);upfan=(q[:,0]>=180)&(q[:,1]<1034);lowfan=(q[:,0]>=130)&(q[:,1]>=1034);rest=~(upper|upfan|lowfan)
newz[upper]=3.85+.44*(P[upper,2]-4.5)
newz[upfan]=3.7+.52*(P[upfan,2]-4.5)
newz[lowfan]=3.85+.45*(P[lowfan,2]-4.5)
newz[rest]=3.55+.48*(P[rest,2]-4.5)
P[:,2]=newz
# Whole connected organ chart with explicit source-owned crest/scoop/return
# paths. Numerical heights are author decisions. These are interior surface
# constraints, never capsule solids or source-brightness recovered sections.
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
PATHS=[
('upper-outer-whole-crest',[[130,1047,4.35],[151,1026,4.65],[167,998,4.85],[172,972,4.8],[169,948,4.9],[157,931,4.85],[137,920,4.8],[114,920,4.65],[93,928,4.55],[80,942,4.4],[81,957,4.35],[89,966,4.45],[97,964,4.65],[99,958,4.55],[96,954,4.4],[94,956,4.5]]),
('upper-gray-scoop',[[130,1045,4.2],[145,1015,4.05],[155,985,3.95],[153,961,3.85],[144,945,3.8],[129,936,3.8],[112,935,3.85],[97,942,3.9],[90,951,4.05],[91,959,4.2]]),
('upper-broad-outside-face',[[142,1033,4.5],[160,1003,4.5],[168,977,4.5],[164,952,4.55],[151,935,4.5],[131,925,4.4],[109,925,4.25],[90,934,4.15]]),
('nested-whole-return',[[130,1044,4.25],[144,1018,4.45],[147,991,4.5],[141,974,4.55],[129,962,4.6],[117,959,4.55],[109,964,4.5]]),
('nested-lower-margin',[[127,1039,3.75],[137,1017,3.7],[140,995,3.6],[135,980,3.65],[123,969,3.75],[112,970,3.9]]),
('outer-hook-whole-crest',[[95,1042,4.0],[105,1023,4.15],[98,1008,4.3],[84,995,4.4],[65,990,4.35],[48,998,4.2],[42,1010,4.05],[44,1021,4.1],[50,1024,4.25],[55,1020,4.3]]),
('outer-hook-scoop',[[94,1040,3.4],[97,1020,3.5],[87,1007,3.55],[73,999,3.65],[60,1000,3.6],[54,1009,3.7]]),
('lower-involute-whole',[[131,1048,4.3],[111,1059,4.35],[96,1070,4.4],[92,1084,4.5],[102,1095,4.45],[115,1092,4.5],[118,1084,4.45],[113,1080,4.35],[108,1083,4.4]]),
('lower-outer-gray-face',[[119,1052,3.7],[96,1059,3.6],[78,1073,3.5],[75,1088,3.45],[87,1101,3.5],[105,1104,3.65],[117,1099,3.8]]),
('lower-fan-broad-return',[[133,1053,4.1],[157,1054,4.2],[174,1064,4.15],[181,1078,4.1],[177,1089,4.25]]),
('upright-main-shoulder',[[139,1041,4.35],[162,1028,4.55],[185,1004,4.6],[203,970,4.35],[208,937,4.05]]),
('upright-mid-fold',[[153,1036,4.0],[181,1018,3.9],[207,1003,3.85],[230,997,3.8]]),
('upright-upper-lobe',[[168,1026,4.2],[192,1000,4.25],[215,980,4.2],[231,962,4.1]]),
('lower-common-shoulder',[[139,1048,4.35],[167,1046,4.4],[195,1046,4.35],[222,1054,4.15],[251,1088,3.8]]),
('lower-left-broad-blade',[[151,1051,4.2],[178,1053,4.35],[196,1064,4.2],[192,1087,4.25]]),
('lower-outer-tip',[[163,1044,4.2],[193,1039,4.2],[226,1042,4.05],[258,1052,3.9],[294,1072,3.85]])]
path_constraints=[];allpaths=[]
for name,data in PATHS:
 arr=np.array(data,float);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(arr[:,:2],axis=0),axis=1))];t=np.linspace(0,k[-1],max(4,int(k[-1]/2)));pc=PchipInterpolator(k,arr,axis=0)(t);keep=shapely.covers(body,shapely.points(pc[:,:2]));pc=pc[keep];path_constraints.extend(pc.tolist());allpaths.append({'id':name,'source_XY_authored_Z_stations':data})
PC=np.array(path_constraints);near=cKDTree(PC[:,:2]).query(P[:,:2])[0];P=np.r_[P[near>8],PC]
# Merge subpixel-near constraint samples without silently inconsistent values.
# Their mean is an explicit author interpolation choice, recorded below.
keys=np.round(P[:,:2]*1.3).astype(int);unique,inv=np.unique(keys,axis=0,return_inverse=True);merged=np.zeros((len(unique),3));count=np.bincount(inv)
for col in range(3):merged[:,col]=np.bincount(inv,weights=P[:,col])/count
P=merged
np.save(O/'authored-primary-XYZ-controls.npy',P)
macrofun=RBFInterpolator((P[:,:2]-[140,1000])/45,P[:,2],kernel='thin_plate_spline',smoothing=.0015,neighbors=80)
h=np.load(H);source_low=gaussian_filter(h,1.25);residual=h-source_low;medium=residual
lowinterp=RegularGridInterpolator((np.arange(1254),np.arange(1254)),source_low,bounds_error=True)
interp=RegularGridInterpolator((np.arange(1254),np.arange(1254)),medium,bounds_error=True)
# PSLG actual source-owned connected body, with ground interstices excluded.
def mesh_xy(poly):
 loops=[np.array(poly.exterior.coords[:-1])]+[np.array(q.coords[:-1]) for q in poly.interiors];v=[];edges=[]
 for loop in loops:
  qq=[]
  for a,b in zip(loop,np.roll(loop,-1,axis=0)):
   n=max(1,int(np.ceil(np.linalg.norm(b-a)/.9)));qq.extend(a+(b-a)*np.arange(n)[:,None]/n)
  start=len(v);v.extend(qq);edges.extend([[start+i,start+(i+1)%len(qq)] for i in range(len(qq))])
 data={'vertices':np.array(v),'segments':np.array(edges)}
 if poly.interiors:data['holes']=np.array([list(shapely.Polygon(q).representative_point().coords)[0] for q in poly.interiors])
 # Preserve the topological distinction between true perimeter and interior
 # diagonals joining perimeter vertices. Such diagonals cannot be shared by
 # front/reverse; explicitly sample them in the chart before closure.
 for iteration in range(12):
  t=triangle.triangulate(data,'pq22a1.5');v=t['vertices'];f=t['triangles'];bd=shapely.distance(shapely.points(v),poly.boundary)<1e-7
  e=np.unique(np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=1),axis=0)
  midpoint=v[e].mean(1);bad=np.all(bd[e],axis=1)&(shapely.distance(shapely.points(midpoint),poly.boundary)>1e-7)
  if not np.any(bad):return v,f
  data['vertices']=np.r_[data['vertices'],midpoint[bad]]
 raise ValueError('Boundary/internal chart edges remain unresolved')

px,faces=mesh_xy(body);manual_primary=macrofun((px-[140,1000])/45);source_low_at=lowinterp(px[:,::-1]);detail=interp(px[:,::-1]);raw_source=source_low_at+detail
# AUTHOR: keep the complete untrusted source-field surface as the starting
# carving substrate, rather than splitting bright facial masks into ribbons.
# Explicit broad turn displacements are authored on the complete body. They
# do not recover source Z or introduce small grooves to simulate a curl.
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
turn_paths=[
 {'id':'upper-C-outer-shoulder','path':[[132,1041],[151,1017],[163,987],[165,960],[153,936],[130,924],[108,925],[90,938],[85,952],[94,963]],'amplitude_mm':.34,'width_px':8.5},
 {'id':'upper-connected-gray-return','path':[[134,1035],[146,1008],[148,981],[137,961],[119,954],[109,959]],'amplitude_mm':-.23,'width_px':7.0},
 {'id':'lower-involute-whole-turn','path':[[135,1049],[111,1058],[88,1072],[82,1089],[95,1100],[111,1096],[117,1087],[111,1084]],'amplitude_mm':.30,'width_px':6.5},
 {'id':'outer-hook-complete-face','path':[[122,1040],[112,1021],[96,1000],[75,990],[57,996],[46,1009],[50,1020]],'amplitude_mm':.22,'width_px':7.5},
 {'id':'whole-fan-common-shoulder','path':[[116,1055],[141,1041],[166,1024],[188,997],[205,965],[208,937]],'amplitude_mm':.28,'width_px':8.5},
 {'id':'lower-unequal-rolled-face','path':[[140,1048],[168,1048],[192,1058],[194,1076],[185,1089]],'amplitude_mm':.23,'width_px':7.5}
]
turn=np.zeros(len(px));turns=[]
for spec in turn_paths:
 a=np.array(spec['path'],float);k=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))];k/=k[-1];tt=np.linspace(0,1,1200);cc=PchipInterpolator(k,a,axis=0)(tt);ds,ii=cKDTree(cc).query(px);u=tt[ii];v=spec['amplitude_mm']*np.sin(np.pi*u)**.5*np.exp(-.5*(ds/spec['width_px'])**2);turn+=v;turns.append(spec)
# The scalar low field is not copied as primary sculpture. Whole anatomical
# station surfaces now define the primary. Original h−Gaussian1.25px retains
# subordinate source-specific marks, without amplitude clamp or random noise.
macro=manual_primary+turn
# All original scalar medium amplitudes are kept in the interior. Their
# presence is not sculptural acceptance; actual source-field artifacts stay
# visible for independent diagnosis. No old manual-RBF mass blend is used.
dist=shapely.distance(shapely.points(px),body.boundary)*F
# A new author-proposed curved reverse follows the broad carved front,
# rather than the low common floor of A5. Source field depth remains untrusted.
# The local clearance cap is explicitly a vertical author construction, not
# shortest-normal wall certification. No post smoothing or field reskin.
from scipy.ndimage import map_coordinates
broad4=gaussian_filter(h,4.5)
broad_at=map_coordinates(broad4,px[:,::-1].T,order=1,mode='nearest')
# Unequal reverse/root poses are numerical author choices.
reverse_uncapped=macro-.62-.10*np.exp(-((px[:,0]-132)/32)**2-((px[:,1]-1044)/30)**2)+.09*np.sin((px[:,0]-65)/27)*np.sin((px[:,1]-930)/39)
facebase=macro+detail
reverse_target=np.minimum(reverse_uncapped,facebase-.34)
local_thickness=facebase-reverse_target
rootweight=np.exp(-((px[:,0]-132)/35)**2-((px[:,1]-1045)/35)**2)
width=.27+.13*rootweight+.045*np.sin((px[:,0]-70)/23)*np.cos((px[:,1]-960)/31)
dist[dist<1e-8]=0
u=np.clip(dist/width,0,1);roll=np.sqrt(np.maximum(0,2*u-u*u))
middle=(facebase+reverse_target)/2
zf=middle+local_thickness/2*roll;zr=middle-local_thickness/2*roll
thick=local_thickness
xy=np.c_[(px[:,0]-627)*F,(628-px[:,1])*F];front=np.c_[xy,zf];reverse=np.c_[xy,zr]
n=len(px);V=np.r_[front,reverse];FF=np.r_[faces[:,::-1],faces+n]
m=tm.Trimesh(vertices=V,faces=FF,process=False);m.merge_vertices(digits_vertex=7);m.update_faces(m.nondegenerate_faces(height=1e-9));m.remove_unreferenced_vertices();m.fix_normals()
m.export(O/'whole-corner-solid.stl');m.export(O/'whole-corner-solid.ply');np.savez_compressed(O/'whole-corner-exact.npz',vertices=m.vertices,faces=m.faces,source_px=px,chart_faces=faces,front_grid=front,reverse_grid=reverse,authored_macro_Z=macro,manual_authored_primary_Z=manual_primary,untrusted_source_lowpass_Z=source_low_at,source_medium_residual_mm=detail,untrusted_input_front_Z=raw_source,authored_broad_turn_displacement_Z=turn,reverse_before_vertical_cap_Z=reverse_uncapped,perimeter_return_roll=roll,author_thickness_mm=thick,source_ownership_projection_px=np.array(j['whole_visible_group_projection_px']))
# Quiet nonplanar ground context only where original shows texture. Kept separate
# and OPEN, not unioned as a body backing or introduced outside source.
groundmeshes=[]
for i,g in enumerate(gs):
 p,f=mesh_xy(g);x=(p[:,0]-120)*F;y=(p[:,1]-1010)*F;z=1.72+.12*np.cos(x/4)*np.cos(y/7)+.10*interp(p[:,::-1]);v=np.c_[(p[:,0]-627)*F,(628-p[:,1])*F,z];gm=tm.Trimesh(vertices=v,faces=f[:,::-1],process=False);groundmeshes.append(gm)
gm=tm.util.concatenate(groundmeshes);np.savez_compressed(O/'visible-ground-context-open.npz',vertices=gm.vertices,faces=gm.faces);gm.export(O/'visible-ground-context-open.ply')
# Primary-only comparator is exact authored geometry with no source residual.
vm=m.copy(); # save unsolid source-chart primary front separately, no re-used union topology claim
np.savez_compressed(O/'primary-only-front-open.npz',vertices=np.c_[xy,(macro+reverse_target)/2+(macro-reverse_target)/2*roll],faces=faces[:,::-1])
items=[(m,np.array([.6]*3)),(gm,np.array([.40]*3))]
views=[('front',90,-90,None),('left-oblique',30,-125,None),('right-oblique',30,-55,None),('bottom-low',10,-90,None),('rake-left',90,-90,[-.94,0,.342]),('rake-right',90,-90,[.94,0,.342]),('reverse',-90,-90,None)]
for name,e,a,light in views:
 fig,ax=plt.subplots(figsize=(8,7),dpi=145);render(ax,items,e,a,width=1250,light_direction=light);ax.set_title('CL whole corner A11 · AUTHOR, UNAPPROVED\nGround shown separately; no installation or print claim',fontsize=10);fig.tight_layout();fig.savefig(O/(name+'.png'));plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(17,11),dpi=150)
for ax,(name,*_) in zip(axs.flat,views):ax.imshow(Image.open(O/(name+'.png')));ax.axis('off');ax.set_title(name)
fig.tight_layout();fig.savefig(O/'actual-six-views.png');plt.close(fig)
box=(25,875,315,1120);limits=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F));crop=Image.open(S).crop(box);crop.resize((1160,980)).save(O/'source-original-context.png')
fig,axs=plt.subplots(1,2,figsize=(15,7),dpi=170);axs[0].imshow(crop,extent=(limits[0][0],limits[1][0],limits[0][1],limits[1][1]));axs[0].set_aspect('equal');axs[0].axis('off');axs[0].set_title('Original illustration · hidden depth unknown');render(axs[1],items,90,-90,width=1350,limits=limits);axs[1].set_title('Actual A11 triangles · same native/source XY crop');fig.tight_layout();fig.savefig(O/'source-versus-actual-front.png');plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(15,7),dpi=170);primary=tm.Trimesh(vertices=np.c_[xy,(macro+reverse_target)/2+(macro-reverse_target)/2*roll],faces=faces[:,::-1],process=False)
for ax,mm,title in zip(axs,[primary,m],['Authored whole primary only (OPEN chart)','Exact primary + untrusted source medium/fine']):render(ax,[(mm,np.array([.6]*3))],30,-115,width=1200);ax.set_title(title)
fig.tight_layout();fig.savefig(O/'actual-primary-vs-detail.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(19,9),dpi=160);segments={}
for ax,(axis,pos) in zip(axs.flat,[(1,940),(1,965),(1,995),(1,1038),(1,1063),(1,1087),(0,105),(0,155)]):
 n=np.eye(3)[axis];orig=np.zeros(3);orig[axis]=(628-pos)*F if axis==1 else (pos-627)*F;sec=m.section(plane_normal=n,plane_origin=orig);runs=[]
 if sec is not None:
  for ent in sec.entities:
   q=ent.discrete(sec.vertices);runs.append(q);ax.plot(q[:,0]/F+627 if axis==1 else 628-q[:,1]/F,q[:,2],lw=.7)
 segments[f'{axis}-{pos}']=[q.tolist() for q in runs];ax.set_title(('source y=' if axis==1 else 'source x=')+str(pos));ax.set_aspect(1/F);ax.set_xlabel('source px');ax.set_ylabel('authored mm Z');ax.grid(alpha=.25)
fig.suptitle('A11 exact triangle sections · equal physical axes · no source-depth claim');fig.tight_layout();fig.savefig(O/'actual-sections-equal-mm.png');plt.close(fig);(O/'exact-section-polylines.json').write_text(json.dumps(segments))
fig,ax=plt.subplots(figsize=(9,8),dpi=160);ax.imshow(Image.open(S));s=ax.scatter(P[:,0],P[:,1],c=P[:,2],s=17,cmap='viridis');fig.colorbar(s,ax=ax,label='Authored primary mm Z, not source');ax.set_xlim(25,315);ax.set_ylim(1120,875);ax.set_title('A11 manually authored primary section controls');fig.tight_layout();fig.savefig(O/'source-authored-controls.png');plt.close(fig)
meta={'status':'AUTHOR STUDY A11, UNAPPROVED; author cannot approve','scope':'Complete source-owned visible CL connected group. No strips, no through-holes in textured ground. Hidden ownership unknown.','construction':'Complete connected body chart, newly constrained by sixteen explicit authored source-owned longitudinal whole shoulder/scoop/return paths plus unequal broad station surfaces. Paths are interpolated interior XYZ constraints, not capsules or separate masked face lofts. Source lowpass not copied into primary. Only h−Gaussian1.25px source-field residual is retained uncompressed as untrusted fine substrate. New reverse follows authored broad primary with unequal root/side warp and explicit vertical clearance cap; variable~.23–.44mm rounded closure.','source_warning':'Original h−Gaussian1.25px residual is retained as untrusted medium/fine substrate; original broad height field is replaced by authored primary stations. Source brightness is not measured depth. This is an authored interpretation, not recovered carving; residual graphic artifacts can independently reject the route.','turns':turns,'whole_connected_surface_constraint_paths':allpaths,'source_lowpass_primary_carried':False,'reverse':'Authored primary+wholeturn−.62−.10 rootweight+.09 unequal sine product, capped at final front−.34mm vertical. No source lowpass behind the body. Not source-recovered reverse or shortest wall. Two branches close by variable-width rounded return.','ground':'Two separate OPEN quiet context patches only at source-visible textured regions. These are not a floor, blank silhouette fill or print backing.','source_ownership':'Existing full-group V2 proposal, source-rechecked for broad connected upperC/nested face continuity. No generic union of old facial masks; no cutter approval.','inputs':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [S,H,C,Path(__file__),R/'source/critic_mesh_renderer.py']], 'mesh':{'vertices':len(m.vertices),'faces':len(m.faces),'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'components':len(m.split(only_watertight=False)),'volume_mm3':float(m.volume),'bounds_mm':m.bounds.tolist(),'author_vertical_separation_before_closure_min_mm':float(np.min(local_thickness)), 'authored_turn_displacement_range_mm':[float(turn.min()),float(turn.max())]},'author_risks':['Source-field h−Gaussian1.25px medium/fine residual is carried; no claim it is authenticated carving.','Single front graph cannot recover hidden overlapping/overhung surfaces.','Untrusted field artifacts, constant graphical ridges and weak terminals may remain.','Proposed projection/ground ownership and reverse remain uncertain.','No installed frame/rim/neighbor, wall, contact, triangle intersection or manufacturing approval.'],'not_claimed':['independent approval','historical authentication','source-recovered depth','proven source organ count','installed frame/root/rail contact','manufacturing/print approval','physical validation']}
(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print(json.dumps(meta['mesh'],indent=2))
