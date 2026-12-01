"""Necessary 2D fit study: original outline + unchanged room, not a front/back approval."""
from pathlib import Path
import json,hashlib,sys
import numpy as np,trimesh as tm
from shapely.geometry import Polygon,Point,box
from shapely import affinity,union_all
from manifold3d import CrossSection,FillRule
from solid_frame_ground import manifold
from render_utils import plt
R=Path(__file__).resolve().parents[1];O=R/'studies/collection-uniform-fit-study-2026-11-25';O.mkdir(exist_ok=True)
slugs=['segmental-arch','botanical-garland','cushion-cartouche','portrait-oval','landscape-oval','canted-octagon','acanthus-gallery'];records=[]
fig,axes=plt.subplots(3,3,figsize=(16,15),dpi=130)
for slug,ax in zip(slugs,axes.flat):
 d=R/'studies/frame-renewal'/slug/'r01';opened=d/'open-centre-r01/Open-Centre-Carving.npz';raw=list((d/'raw').glob('*.stl'))[0];pose=json.loads((d/'raw-previews/POSE.json').read_text())
 if opened.exists():
  a=np.load(opened);m=tm.Trimesh(a['vertices'],a['faces'],process=False);inputpath=opened
 else:m=tm.load(raw,force='mesh',process=True);m.apply_transform(pose['transform']);inputpath=raw
 # Native positive projection gives only existing exterior. Decorative voids may be backed.
 polys=manifold(m).project().to_polygons();positive=[];holes=[]
 for xy in polys:
  signed=.5*np.sum(xy[:,0]*np.roll(xy[:,1],-1)-xy[:,1]*np.roll(xy[:,0],-1));p=Polygon(xy)
  (positive if signed>0 else holes).append(p)
 outer=union_all(positive);assert outer.geom_type=='Polygon';outer=Polygon(outer.exterior.coords)
 central=[p for p in holes if p.covers(Point(0,0))];assert len(central)==1,(slug,len(central));aperture=central[0]
 # For centre-corrected sources, the low architectural cutter is preferable to upper petal silhouettes.
 cut=d/'open-centre-r01/CUT-FOOTPRINT.npz'
 architecture=Polygon(np.load(cut)['xy']) if cut.exists() else aperture
 b=architecture.bounds;ic0=np.array([(b[0]+b[2])/2,(b[1]+b[3])/2]);portrait=slug in ['segmental-arch','portrait-oval'];room=np.array([54.3,86.3] if portrait else [86.3,54.3]);win=np.array([44.,60.] if portrait else [60.,44.]);offset=np.array([0.,-4.] if portrait else [-4.,0.]);extra=np.array([.075,.151] if portrait else [.151,.075])+.6
 def at(s):
  ic=ic0*s;fc=ic+offset;op=affinity.scale(outer,xfact=s,yfact=s,origin=(0,0));required=box(*(fc-room/2-extra),*(fc+room/2+extra));return ic,fc,op,required
 def enough(s):return at(s)[2].covers(at(s)[3])
 low,high=.2,2.
 assert enough(high)
 for _ in range(40):
  mid=(low+high)/2
  if enough(mid):high=mid
  else:low=mid
 # A small additional scale is geometry budget, not a printer tolerance guarantee.
 s=np.ceil((high+.003)*1000)/1000;ic,fc,op,required=at(s);scaledap=affinity.scale(aperture,xfact=s,yfact=s,origin=(0,0));architecture=affinity.scale(architecture,xfact=s,yfact=s,origin=(0,0));window=box(*(ic-win/2),*(ic+win/2));nominalfilm=box(*(fc-np.array([54.,86.] if portrait else [86.,54.])/2),*(fc+np.array([54.,86.] if portrait else [86.,54.])/2))
 targetpoly=window
 if slug in ['portrait-oval','landscape-oval']:
  targetpoly=affinity.scale(Point(*ic).buffer(1,resolution=128),xfact=win[0]/2,yfact=win[1]/2,origin=tuple(ic))
 # Projection occlusion can be intentional petals; do not mislabel it as clipping or fit approval.
 rec={'design':slug,'status':'NECESSARY_XY_ONLY_NOT_ENGINEERED_FRONT_OR_BACK','source_path':str(inputpath),'source_sha256':hashlib.sha256(inputpath.read_bytes()).hexdigest(),'uniform_scale_from120mm_pose':float(s),'outline_dimensions_mm':(m.extents[:2]*s).tolist(),'image_center_xy_mm':ic.tolist(),'room_center_xy_mm':fc.tolist(),'room_dimensions_mm':room.tolist()+[1.2],'baseline_window_bbox_mm':win.tolist(),'window_shape_study':'ellipse' if slug in ['portrait-oval','landscape-oval'] else 'rectangular bounds; arch/canted shapedmask pending','additional_xy_mask_budget_mm':extra.tolist(),'required_room_outside_original_outline_mm2':required.difference(op).area,'required_room_to_outline_min_distance_mm':required.boundary.distance(op.boundary),'projected_source_over_window_area_mm2':targetpoly.difference(scaledap).area,'interpretation':'Source-over-window projection may be intentional intact petal/rim overlap. Do not cut carving to force rectangular clearance. Inspect actualmat+image evidence before selecting a size.','holds':['No actual mat/room Z/back/contact or all-angle whitefilm hiding established.','No local root or silhouette modification.','Original source/prototype/print approvals do not transfer.']}
 records.append(rec)
 for poly,col,alpha in [(op,'#353a37',1),(architecture,'#b4b9b6',1),(nominalfilm,'#fff6df',.95),(targetpoly,'#49677a',1)]:
  x,y=poly.exterior.xy;ax.fill(x,y,color=col,alpha=alpha)
 x,y=required.exterior.xy;ax.plot(x,y,'--',color='#bd6b32',lw=.8);ax.set_aspect('equal');ax.set_title(slug.replace('-',' ').title()+f'\n{m.extents[0]*s:.1f} × {m.extents[1]*s:.1f} mm',fontsize=10);ax.axis('off');print(slug,rec['outline_dimensions_mm'],flush=True)
for ax in axes.flat[len(slugs):]:ax.axis('off')
fig.suptitle('Necessary footprint studies · whole original silhouette and unchanged photo-room · NOT fitted/approved frames',fontsize=14);fig.text(.5,.015,'Source projection only, not an actual3D mat render. Cream: nominal film; dashed: room/play/mask budget; blue: intended baseline image window. No source was squashed or cropped.',ha='center',fontsize=9);fig.tight_layout(rect=[0,.035,1,.96]);fig.savefig(O/'NECESSARY-XY-FIT-STUDIES.png');plt.close(fig);(O/'FIT-STUDIES.json').write_text(json.dumps({'status':'NECESSARY_XY_ONLY_NOT_PRINT_READY','studies':records},indent=2)+'\n')
