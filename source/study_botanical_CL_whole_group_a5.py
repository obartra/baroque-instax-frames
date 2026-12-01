"""AUTHOR CL A5: whole connected corner, UNAPPROVED.
Explicit broad XYZ cross sections rework an untrusted retained lowpass field;
original medium residual retained without amplitude compression, with documented margin changes. No old CL face-mask union/route capsules.
All depth, reverse, ownership and edge returns are authored hypotheses.
"""
from pathlib import Path
import sys,json,hashlib
import numpy as np,trimesh as tm,shapely,triangle
from scipy.interpolate import RBFInterpolator,RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from PIL import Image
from critic_mesh_renderer import render
from render_utils import plt
R=Path(__file__).resolve().parents[1];O=R/'build/botanical-CL-whole-group-a5-2026-11-23';O.mkdir(exist_ok=True)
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
P=np.array(P,float);np.save(O/'authored-primary-XYZ-controls.npy',P)
macrofun=RBFInterpolator((P[:,:2]-[140,1000])/45,P[:,2],kernel='thin_plate_spline',smoothing=.018)
h=np.load(H);source_low=gaussian_filter(h,14.0);residual=h-source_low;medium=residual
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

px,faces=mesh_xy(body);manual_primary=macrofun((px-[140,1000])/45);source_low_at=lowinterp(px[:,::-1]);macro=.42*manual_primary+.58*source_low_at;detail=interp(px[:,::-1]);dist=shapely.distance(shapely.points(px),body.boundary)*F
# A complete curved face and authored curved reverse, not a flat skirt/floor.
# Each local perimeter closes around its mid-depth with a rounded section.
# Width/thickness are AUTHOR values, not recovered or calibrated physical values.
thick=1.18+.36*np.exp(-((px[:,0]-126)/40)**2-((px[:,1]-1045)/38)**2)
width=.94+.16*np.exp(-((px[:,0]-150)/60)**2)
dist[dist<1e-8]=0
u=np.clip(dist/width,0,1);roll=np.sqrt(np.maximum(0,2*u-u*u))
# Medium substrate fades at the exposed return so old dark-rim cliffs are not copied.
fade=np.clip(dist/.18,0,1);facebase=macro+detail*fade
reverse_target=.50+.20*macro+.08*np.sin((px[:,0]-100)/30)*np.cos((px[:,1]-1020)/35)
assert np.min(facebase-reverse_target)>0
middle=(facebase+reverse_target)/2;local_thickness=facebase-reverse_target
zf=middle+local_thickness/2*roll;zr=middle-local_thickness/2*roll
xy=np.c_[(px[:,0]-627)*F,(628-px[:,1])*F];front=np.c_[xy,zf];reverse=np.c_[xy,zr]
n=len(px);V=np.r_[front,reverse];FF=np.r_[faces[:,::-1],faces+n]
m=tm.Trimesh(vertices=V,faces=FF,process=False);m.merge_vertices(digits_vertex=7);m.update_faces(m.nondegenerate_faces(height=1e-9));m.remove_unreferenced_vertices();m.fix_normals()
m.export(O/'whole-corner-solid.stl');m.export(O/'whole-corner-solid.ply');np.savez_compressed(O/'whole-corner-exact.npz',vertices=m.vertices,faces=m.faces,source_px=px,chart_faces=faces,front_grid=front,reverse_grid=reverse,authored_macro_Z=macro,manual_authored_primary_Z=manual_primary,untrusted_source_lowpass_Z=source_low_at,source_medium_residual_mm=detail,perimeter_return_roll=roll,author_thickness_mm=thick,source_ownership_projection_px=np.array(j['whole_visible_group_projection_px']))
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
 fig,ax=plt.subplots(figsize=(8,7),dpi=145);render(ax,items,e,a,width=1250,light_direction=light);ax.set_title('CL whole corner A5 · AUTHOR, UNAPPROVED\nGround shown separately; no installation or print claim',fontsize=10);fig.tight_layout();fig.savefig(O/(name+'.png'));plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(17,11),dpi=150)
for ax,(name,*_) in zip(axs.flat,views):ax.imshow(Image.open(O/(name+'.png')));ax.axis('off');ax.set_title(name)
fig.tight_layout();fig.savefig(O/'actual-six-views.png');plt.close(fig)
box=(25,875,315,1120);limits=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F));crop=Image.open(S).crop(box);crop.resize((1160,980)).save(O/'source-original-context.png')
fig,axs=plt.subplots(1,2,figsize=(15,7),dpi=170);axs[0].imshow(crop,extent=(limits[0][0],limits[1][0],limits[0][1],limits[1][1]));axs[0].set_aspect('equal');axs[0].axis('off');axs[0].set_title('Original illustration · hidden depth unknown');render(axs[1],items,90,-90,width=1350,limits=limits);axs[1].set_title('Actual A5 triangles · same native/source XY crop');fig.tight_layout();fig.savefig(O/'source-versus-actual-front.png');plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(15,7),dpi=170);primary=tm.Trimesh(vertices=np.c_[xy,(macro+reverse_target)/2+(macro-reverse_target)/2*roll],faces=faces[:,::-1],process=False)
for ax,mm,title in zip(axs,[primary,m],['Authored primary only (OPEN chart)','Exact primary + bounded medium substrate']):render(ax,[(mm,np.array([.6]*3))],30,-115,width=1200);ax.set_title(title)
fig.tight_layout();fig.savefig(O/'actual-primary-vs-detail.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(19,9),dpi=160);segments={}
for ax,(axis,pos) in zip(axs.flat,[(1,940),(1,965),(1,995),(1,1038),(1,1063),(1,1087),(0,105),(0,155)]):
 n=np.eye(3)[axis];orig=np.zeros(3);orig[axis]=(628-pos)*F if axis==1 else (pos-627)*F;sec=m.section(plane_normal=n,plane_origin=orig);runs=[]
 if sec is not None:
  for ent in sec.entities:
   q=ent.discrete(sec.vertices);runs.append(q);ax.plot(q[:,0]/F+627 if axis==1 else 628-q[:,1]/F,q[:,2],lw=.7)
 segments[f'{axis}-{pos}']=[q.tolist() for q in runs];ax.set_title(('source y=' if axis==1 else 'source x=')+str(pos));ax.set_aspect(1/F);ax.set_xlabel('source px');ax.set_ylabel('authored mm Z');ax.grid(alpha=.25)
fig.suptitle('A5 exact triangle sections · equal physical axes · no source-depth claim');fig.tight_layout();fig.savefig(O/'actual-sections-equal-mm.png');plt.close(fig);(O/'exact-section-polylines.json').write_text(json.dumps(segments))
fig,ax=plt.subplots(figsize=(9,8),dpi=160);ax.imshow(Image.open(S));s=ax.scatter(P[:,0],P[:,1],c=P[:,2],s=17,cmap='viridis');fig.colorbar(s,ax=ax,label='Authored primary mm Z, not source');ax.set_xlim(25,315);ax.set_ylim(1120,875);ax.set_title('A5 manually authored primary section controls');fig.tight_layout();fig.savefig(O/'source-authored-controls.png');plt.close(fig)
meta={'status':'AUTHOR STUDY A5, UNAPPROVED; author cannot approve','scope':'Complete source-owned visible CL gathering as one curved body; hidden topology uncertain. Not installed into frame.','local_revision':'A5 retains the A4 broad primary chart but restores uncompressed/unblurred original medium residual. The independent reverse is lowered by its authored formula .50+.20*macro+.08*sin*cos; wider .94–1.10mm two-sided return closes around independently authored reverse. Interior diagonals joining perimeter points are explicitly sampled until no internal edge is shared by front/reverse; actual perimeter alone is merged. No frozen or canonical geometry edited.', 'primary_geometry':'Manual XYZ broad section values interpolated in one connected anatomical chart; primary reworking explicitly blends .42 manually authored broad cross sections with .58 source lowpass as an untrusted retained substrate. It does not recover source depth. No route tube, old face-mask union, duplicated narrow fingers, plain rail/band/skirt or automatic silhouette-fill.','medium_substrate':{'path':str(H),'formula':'sourceH-Gaussian(sourceH,14px), retained without amplitude compression or preblur and faded over .18mm at the boundary. A5 restores exact sampled field residual, so outside the return collar front = original field + .42*(manual primary - source lowpass). Inside the collar closure changes that relation. Lowpass substrate also contributes .58 of primary chart and is untrusted, not measured carving.','primary_low_frequency_source_depth_carried':True,'minmax_residual_mm':[float(detail.min()),float(detail.max())], 'medium_relation':'For chart distance >= local return width, front = bilinear(sourceH)+.42*(manual primary - Gaussian14px(sourceH)); residual is unchanged. Within .94–1.10mm perimeter return the new closure changes its relief. Neither establishes source-recovered anatomy.'},'reverse_and_edge':'Independent numerical reverse .50+.20*macro+.08*sin(x/30)*cos(y/35), with measured positive front/reverse separation before closure. Rounded two-sided perimeter width~.94–1.10mm, meeting at same authored local middepth. No flat backing plane; no post reskin/smoothing. Thickness has not been calibrated.','ground':'Two separate open quiet curved context patches at authored~1.7mm; source-visible texture intervals only, not full silhouette floor or solid backing. Ground/bodies displayed separately.','source_ownership':'V2 proposal manual source-boundary recheck; G-upper excluded from ornament, G-lower intersects exterior and acts as source ground context. Lower cut/contact ownership still inferred.','operations':'PSLG constrained triangulation, authored broad primary thin-plate interpolation, bounded medium residual, independent curved reverse from authored formula, explicit two-sided curved closure, exact shared perimeter merge, degenerate-face removal/normals. No booleans/automatic repair/source-mask union.','inputs':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [S,H,C,Path(__file__),R/'source/critic_mesh_renderer.py']], 'mesh':{'vertices':len(m.vertices),'faces':len(m.faces),'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'components':len(m.split(only_watertight=False)),'volume_mm3':float(m.volume),'bounds_mm':m.bounds.tolist(),'primary_Z_range_mm':[float(macro.min()),float(macro.max())], 'interior_target_separation_min_mm':float(np.min(facebase-reverse_target))},'author_risks':['A single front graph cannot recreate unknown hidden overhangs; internal returned-face volume may remain insufficient.','Uncompressed source medium residual may retain graphic troughs or scalloped ridges from the original field; no finished carving or density preservation claim.','Primary interpolated chart may read as broad waves/common lamina rather than specific distinct turns; independent source-first review required.','Source ownership/manual boundaries and quiet-ground connection remain proposed; no cut/integration authority.','Thin edge/reverse/root skin and support access uncalibrated.'],'not_claimed':['independent approval','historical authentication','source-recovered depth','proven source organ count','installed frame/root/rail contact','manufacturing/print approval','physical validation']}
(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print(json.dumps(meta['mesh'],indent=2))
