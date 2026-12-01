"""AUTHOR full compound visible front/gray-return/reverse, not approval."""
from pathlib import Path
import json,hashlib,numpy as np,trimesh as tm,shapely,triangle
from scipy.ndimage import map_coordinates
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
from PIL import Image
O=ROOT/'build/botanical-BLR-compound-return-r29-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
J=json.loads((ROOT/'quality/source-full-organ-botanical-2026-11-23/frozen-full-organ-contract.json').read_text());c=next(a for a in J['organs']if a['id']=='BLR');e=np.array(c['proposed_closed_visible_body_study_projection_px']);poly=shapely.Polygon(np.c_[(e[:,0]-627)*F,(628-e[:,1])*F]);B=[];segments=[]
for q in [poly]+[p for d in [.005,.02,.045,.09,.16,.25,.4,.6,.8]for p in ([poly.buffer(-d)]if poly.buffer(-d).geom_type=='Polygon'else list(poly.buffer(-d).geoms))]:
 if q.is_empty:continue
 line=q.exterior;length=line.length;uv=np.arange(0,length,.045);pts=np.array([line.interpolate(u).coords[0]for u in uv]);off=len(B);segments.extend(np.c_[np.arange(len(pts))+off,np.roll(np.arange(len(pts)),-1)+off]);B.extend(pts)
# All inset loops are conforming sampling constraints, not separate body/cuts.
boundary_count=int(np.ceil(poly.exterior.length/.045));xmin,ymin,xmax,ymax=poly.bounds;xx,yy=np.meshgrid(np.arange(xmin,xmax,.055),np.arange(ymin,ymax,.055));inside=shapely.contains_xy(poly,xx,yy);B.extend(np.c_[xx[inside],yy[inside]]);ch=triangle.triangulate({'vertices':np.array(B),'segments':np.array(segments)},'pQ');xy=ch['vertices'];ff=ch['triangles'];s=tm.Trimesh(np.c_[xy,np.zeros(len(xy))],ff,process=False)
if np.median(s.face_normals[:,2])<0:ff=ff[:,::-1]
s=tm.Trimesh(np.c_[xy,np.zeros(len(xy))],ff,process=False);cnt=np.bincount(s.edges_unique_inverse);bid=np.unique(s.edges_unique[cnt==1]);isboundary=np.zeros(len(xy),bool);isboundary[bid]=True
# Construct interior samples for every nonboundary edge with two boundary
# endpoints and all-boundary faces; no zero-thickness chords instantiated.
mid={};points=list(xy)
for eid in np.flatnonzero((cnt>1)&isboundary[s.edges_unique].all(1)):
 a,b=s.edges_unique[eid];mid[int(eid)]=len(points);points.append((xy[a]+xy[b])/2)
fnew=[]
for face,eids in zip(ff,s.faces_unique_edges):
 if not any(int(i)in mid for i in eids)and not isboundary[face].all():fnew.append(face);continue
 centre=len(points);points.append(xy[face].mean(0));ring=[]
 for k in range(3):
  a,b=int(face[k]),int(face[(k+1)%3]);ring.append(a);ii=next(int(i)for i in eids if set(s.edges_unique[i])=={a,b})
  if ii in mid:ring.append(mid[ii])
 fnew.extend([[centre,a,b]for a,b in zip(ring,np.roll(ring,-1))])
xy=np.array(points);ff=np.array(fnew);distance=shapely.distance(shapely.points(xy),poly.boundary);distance[bid]=0.;px=np.c_[xy[:,0]/F+627,628-xy[:,1]/F]
height=np.load(ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy');original=map_coordinates(height,[px[:,1],px[:,0]],order=1)
# Full round-return section. Outer projected extremum is ONE shared boundary;
# complete front and reverse approach it with vertical limiting tangents.
# Thus no independent vertical side-curtain/extruded planar reverse is added.
body_back=2.6+.3*((px[:,0]-1014)/64)**2+.2*((px[:,1]-952)/65)**2
body_back=np.minimum(body_back,original-.55)
edge_z=original-.5
u=np.clip(distance/.8,0,1);w=np.sqrt(np.maximum(0,1-(1-u)**2));front_z=edge_z+w*(original-edge_z);back_z=edge_z+w*(body_back-edge_z)
assert np.all(front_z[distance>1e-10]>back_z[distance>1e-10])
inside_ids=np.setdiff1d(np.arange(len(xy)),bid);lower=np.arange(len(xy));lower[inside_ids]=len(xy)+np.arange(len(inside_ids));top=np.c_[xy,front_z];back=np.c_[xy[inside_ids],back_z[inside_ids]];m=tm.Trimesh(np.vstack([top,back]),np.vstack([ff,lower[ff[:,::-1]]]),process=False);assert m.is_watertight and m.is_winding_consistent and (m.area_faces>0).all()
np.savez_compressed(O/'whole-exact-solid.npz',vertices=m.vertices,faces=m.faces);np.savez_compressed(O/'full-section-controls.npz',xy=xy,source_xy=px,original_front=original,front_z=front_z,back_z=back_z,edge_z=edge_z,body_back=body_back,distance_mm=distance,front_faces=ff,shared_boundary=bid,reverse_index_map=lower);m.export(O/'BLR-compound-return-r29.stl')
fig,axs=plt.subplots(2,4,figsize=(20,11),dpi=145)
for ax,(name,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-125,None),('right',25,-55,None),('low',8,-90,None),('opposite low',8,90,None),('under',-30,-65,None),('rakeL',90,-90,[.94,0,.342]),('rakeR',90,-90,[-.94,0,.342])]):render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(name)
fig.suptitle('BLR29 whole compound source-informed carving and round gray-return sections; UNAPPROVED');fig.tight_layout();fig.savefig(O/'whole-eight-actual.png');plt.close(fig)
box=(950,868,1086,1000);lim=(((box[0]-627)*F,(628-box[3])*F),((box[2]-627)*F,(628-box[1])*F));fig,axs=plt.subplots(1,3,figsize=(19,7),dpi=160);axs[0].imshow(Image.open(ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png').crop(box),extent=[lim[0][0],lim[1][0],lim[0][1],lim[1][1]]);axs[0].axis('off')
for ax,l in [(axs[1],None),(axs[2],[.94,0,.342])]:render(ax,[(m,np.array([.6]*3))],90,-90,width=1350,limits=lim,light_direction=l)
fig.suptitle('BLR29 full source vs actual new body: inferred depth, not authenticated anatomy');fig.tight_layout();fig.savefig(O/'source-whole-actual.png');plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'AUTHOR unapproved source-assisted whole compound volume; not master/print','construction':'Source fullbody projection and original screened-Poisson depth/normal front as unapproved substrate. Full outer.8mm front/gray-return/reverse reauthored via actual elliptical round sections meeting at ONE projected shared extremum. Front beyond.8 preserved at new sampling; curved reverse artistinference not planar extruded base. Shape subordinate folds source field may still lack proper actual overlap anatomy; no approval from source similarity. Inset loops only sampling constraints. Explicit nonboundary chord/face centroid construction prevents zero-thickness tessellation. No facet/component/cavity deletion, no pad/apron/rail extension/no cosmetic normals.','source_height_sha256':hashlib.sha256((ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-surface-height.npy').read_bytes()).hexdigest(),'native':{'vertices':len(m.vertices),'faces':len(m.faces),'zeros':int((m.area_faces==0).sum()),'closed':bool(m.is_watertight)},'printed':False},indent=2));(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('BLR29 complete',flush=True)
