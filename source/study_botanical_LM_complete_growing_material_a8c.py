"""AUTHOR LM8c complete source-owned continuous tissue; no author acceptance.
A8/A8b exact controls remain unchanged. All front/reverse depths inferred art.
One whole connected visible material domain with broad source-specific folds.
"""
from pathlib import Path
import sys,json,numpy as np,trimesh as tm,triangle
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
from scipy.interpolate import RBFInterpolator
R=Path('/Users/os/repos/baroque-instax-frames');O=R/'build/botanical-LM-complete-growing-material-a8c-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
sys.path.insert(0,str(R/'source'));from critic_mesh_renderer import render
from render_utils import plt
# Whole organ domains are new source-body proposals. These are NOT unions of
# prior bright-face masks. Shared shoulders overlap deliberately; hidden roots
# and all numerical Z are new authored adaptation, not recovered antique depth.
P={
'main-C-S':[[95,865],[106,843],[123,820],[144,799],[161,777],[174,752],[178,731],[178,713],[173,700],[165,687],[155,677],[144,671],[132,670],[124,672],[118,677],[111,681],[105,682],[102,678],[101,674],[97,676],[91,682],[87,689],[87,695],[91,699],[96,700],[99,698],[98,696],[96,697],[96,694],[101,693],[105,696],[105,702],[100,707],[93,709],[86,706],[81,700],[79,695],[77,686],[78,676],[81,667],[87,659],[98,653],[111,649],[126,647],[140,649],[154,655],[166,664],[178,678],[187,695],[192,714],[194,734],[190,753],[182,772],[170,789],[154,807],[135,826],[116,849],[104,868]],
'upper-receiving':[[174,679],[160,660],[149,650],[133,644],[119,641],[112,639],[110,635],[111,631],[117,629],[129,630],[143,634],[157,643],[170,654],[181,671]],
'upper-upright':[[181,687],[180,670],[175,657],[174,649],[173,644],[175,639],[178,641],[182,646],[185,650],[188,648],[191,651],[192,659],[195,660],[197,665],[196,672],[193,677],[191,688]],
'whole-hood':[[178,699],[171,693],[164,689],[156,687],[150,686],[147,690],[144,693],[140,691],[138,688],[136,693],[132,695],[128,693],[124,689],[123,685],[125,680],[130,676],[138,673],[148,672],[158,676],[168,683],[176,692]],
'upper-inward-leaf':[[180,741],[175,732],[168,723],[159,719],[151,717],[145,715],[141,711],[142,708],[148,707],[157,709],[166,714],[174,723],[182,733]],
'lower-inward-leaf':[[176,756],[173,745],[167,736],[159,732],[154,730],[152,727],[154,723],[159,723],[165,726],[171,732],[178,742],[181,751]],
'whole-lower-upright':[[140,815],[146,798],[147,786],[143,777],[140,772],[137,769],[138,765],[141,764],[145,768],[146,762],[143,755],[143,750],[147,746],[151,748],[154,752],[156,757],[160,755],[163,758],[165,765],[164,772],[159,779],[155,793],[150,805]],
'whole-lower-fan':[[142,817],[150,806],[156,797],[165,790],[175,786],[181,786],[183,789],[180,790],[188,791],[192,794],[192,798],[197,800],[199,805],[197,810],[193,813],[189,810],[185,808],[177,807],[168,811],[156,817],[148,823]],
'whole-lower-left-leaf':[[102,858],[95,849],[91,839],[91,829],[96,822],[103,818],[107,812],[107,807],[111,804],[115,805],[116,810],[113,818],[110,826],[109,838],[111,846]],
'whole-lower-continuation':[[104,858],[118,844],[132,834],[146,828],[158,826],[168,828],[174,833],[175,838],[172,842],[167,842],[163,837],[156,836],[147,838],[137,844],[122,854],[111,865]]}
polys=[]
for name,p in P.items():
 q=Polygon(p);assert q.is_valid,(name,'invalid source proposal');polys.append(q)
whole=unary_union(polys);assert whole.geom_type=='Polygon',whole.geom_type
# Independent whole front anatomical controls: complete broad transverse banks,
# gray descending faces, concave separations and changing common-root sections.
# Every value explicit author inference in mm. Source pixels only place features.
C=[]
def row(name,pts,zz):
 assert len(pts)==len(zz);C.extend({'group':name,'source_XY':p,'front_Z_mm':z}for p,z in zip(pts,zz))
row('root shared full section',[[96,861],[101,858],[107,858],[112,860]],[3.0,3.45,3.35,2.95])
row('lower root full face',[[103,842],[109,840],[115,841],[121,841]],[3.05,3.55,3.6,3.1])
row('lower shoulder full bank',[[121,819],[129,819],[136,820],[141,820]],[3.0,3.6,3.85,3.25])
row('receiving shared shoulder',[[142,796],[147,799],[152,802],[157,804]],[3.1,3.7,4.1,3.45])
row('lower S convex to concave',[[158,774],[164,778],[168,781],[173,782]],[3.10,3.95,4.25,3.45])
row('middle S whole gray turn',[[174,749],[179,750],[184,751],[190,752]],[3.25,4.15,4.35,3.5])
row('middle S changing bank',[[178,727],[183,727],[188,727],[194,727]],[3.25,4.10,4.4,3.6])
row('upper S shared hood shoulder',[[174,704],[179,701],[185,701],[190,701]],[3.4,4.15,4.5,3.6])
row('upper turn full bank',[[167,681],[173,678],[179,679],[184,684]],[3.65,4.55,4.7,3.7])
row('broad C right shoulder',[[149,672],[154,664],[158,660],[163,663]],[3.6,4.6,4.85,3.8])
row('broad C middle concave/convex',[[128,671],[131,665],[133,658],[133,651]],[3.75,4.10,4.8,4.1])
row('C inner broad descending lamina',[[108,680],[112,675],[117,668],[119,660],[120,650]],[3.65,4.05,4.6,4.85,3.9])
row('C inner turn complete',[[98,674],[100,668],[103,662],[106,653]],[3.8,4.2,4.75,3.8])
row('C left broad face',[[84,686],[81,684],[79,678],[84,667],[92,665]],[3.7,4.2,4.05,4.6,3.8])
row('C lower whole turn',[[81,697],[86,699],[91,704],[96,706]],[3.6,4.15,4.35,3.85])
row('C returning terminal',[[102,701],[103,697],[99,695],[96,697]],[4.05,4.3,4.4,4.1])
row('upper receiving full bank',[[114,632],[126,632],[140,636],[150,642],[164,654],[175,669]],[3.8,4.1,4.55,4.6,4.45,4.25])
row('upper receiving gray descent',[[117,638],[131,640],[145,646],[159,656]],[3.5,3.7,3.8,3.7])
row('upper upright complete lobe face',[[180,682],[187,677],[188,669],[188,661],[184,654],[177,643]],[3.9,4.5,4.7,4.65,4.6,4.35])
row('upper upright interior concave',[[181,669],[182,658],[189,652],[195,664]],[3.8,4.05,4.3,3.8])
row('hood whole upper bank',[[171,686],[160,679],[149,675],[137,676],[127,682]],[4.4,4.75,4.9,4.6,4.2])
row('hood middle full return banks',[[170,691],[161,686],[153,681],[146,679],[139,683],[133,687]],[4.0,4.5,4.7,4.85,4.55,4.6])
row('hood broad lower gray face',[[158,688],[150,686],[146,691],[140,689],[134,693],[128,691]],[3.9,4.0,3.9,3.9,3.75,3.7])
row('hood concave separators',[[161,682],[150,680],[143,684],[137,688]],[4.3,4.5,4.25,4.1])
row('upper inward full face',[[177,734],[169,723],[159,713],[148,709]],[4.2,4.55,4.6,4.35])
row('upper inward gray turn',[[172,729],[160,718],[147,715]],[3.65,3.75,3.8])
row('lower inward full face',[[176,748],[167,734],[157,725]],[4.15,4.55,4.3])
row('lower inward gray turn',[[171,741],[162,731],[155,729]],[3.7,3.75,3.8])
row('lower upright whole spine',[[148,803],[151,791],[153,779],[152,765],[148,751]],[3.9,4.4,4.65,4.75,4.45])
row('lower upright side banks',[[145,783],[141,769],[146,769],[159,763],[161,770],[155,785]],[3.6,4.1,3.85,4.55,4.25,3.65])
row('lower upright gray face',[[145,793],[151,777],[156,773]],[3.5,3.85,3.7])
row('lower fan full upper bank',[[151,806],[161,797],[173,791],[180,789],[188,795],[195,803]],[4.1,4.55,4.85,4.75,4.75,4.3])
row('lower fan concave separator',[[159,805],[171,798],[181,798],[189,802]],[3.85,4.15,4.35,4.0])
row('lower fan complete gray descent',[[154,815],[168,809],[179,805],[190,810]],[3.35,3.65,3.8,3.7])
row('lower left full lamina',[[106,850],[99,839],[99,829],[107,820],[111,809]],[3.5,3.9,4.15,4.1,3.8])
row('lower left gray turn',[[94,833],[95,824],[104,820]],[3.4,3.5,3.65])
row('lower continuation entire curved face',[[113,853],[130,839],[146,831],[161,830],[171,836]],[3.55,4.05,4.35,4.45,4.2])
row('lower continuation gray return',[[129,847],[144,838],[158,836],[169,841]],[3.35,3.55,3.75,3.7])
cp=np.array([c['source_XY']for c in C]);cz=np.array([c['front_Z_mm']for c in C]);assert len(np.unique(cp,axis=0))==len(cp)
# Whole domain triangulation includes all lobed material and interstices. No
# generic buffered masks, padded floor, source image scalar or old mesh loaded.
bounds=[np.array(whole.exterior.coords)[:-1]]+[np.array(r.coords)[:-1]for r in whole.interiors];verts=np.concatenate(bounds);segs=[];off=0
for b in bounds:
 segs.extend([[off+i,off+(i+1)%len(b)]for i in range(len(b))]);off+=len(b)
tin={'vertices':verts,'segments':np.array(segs)}
if whole.interiors:tin['holes']=np.array([Polygon(r).representative_point().coords[0]for r in whole.interiors])
tri=triangle.triangulate(tin,'pqa.12');xy=tri['vertices'];faces=tri['triangles'];bf=np.unique(tri['segments']);boundary=np.zeros(len(xy),bool);boundary[bf]=True
# Material chart preflight: an interior chord whose endpoints both lie on a
# free boundary would weld the front/reverse four times. Insert true interior
# chart nodes and retessellate the full affected 2D cells BEFORE evaluating Z.
# Nothing is deleted from an exported mesh or filtered by area/size.
all_edges=np.sort(np.r_[faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]],axis=1)
ue,ec=np.unique(all_edges,axis=0,return_counts=True)
bad=ue[(ec==2)&boundary[ue].all(1)]
xy=list(xy);midnodes={}
for e in bad:
 key=tuple(e);midnodes[key]=len(xy);xy.append((np.array(xy[e[0]])+np.array(xy[e[1]]))/2)
newfaces=[]
for f in faces:
 ring=[];changed=False
 for i in range(3):
  a=int(f[i]);b=int(f[(i+1)%3]);ring.append(a);key=tuple(sorted((a,b)))
  if key in midnodes:ring.append(midnodes[key]);changed=True
 if changed:
  center=len(xy);xy.append(np.mean(np.array(xy)[f],axis=0));newfaces.extend([[ring[i],ring[(i+1)%len(ring)],center]for i in range(len(ring))])
 else:newfaces.append(f.tolist())
xy=np.array(xy);faces=np.array(newfaces);boundary=np.r_[boundary,np.zeros(len(xy)-len(boundary),bool)]
front=RBFInterpolator(cp,cz,kernel='thin_plate_spline',smoothing=.02)(xy)
# A separately authored broad reverse field does NOT inherit the front relief.
# It turns through shared shoulder and changing source whole growing material.
bp=np.array([[100,862],[109,840],[130,820],[151,800],[170,775],[183,748],[186,720],[180,694],[164,670],[143,657],[120,658],[100,663],[83,684],[91,704],[100,698],[146,682],[159,715],[166,730],[151,770],[177,800],[103,832],[152,834],[139,635],[184,659]])
bz=np.array([2.6,2.7,2.9,3.0,3.1,3.2,3.25,3.25,3.3,3.35,3.25,3.25,3.0,3.0,3.15,3.2,3.15,3.15,3.1,3.05,2.8,2.9,3.0,3.2])
# Independent reverse controls moved .32mm back as a whole before meshing:
# the initial authored reverse crossed a low inner-S gray face near173,754.
# This changes whole reverse volume deliberately, not bad-face cleanup.
bz=bz-.32
back=RBFInterpolator(bp,bz,kernel='thin_plate_spline',smoothing=.2)(xy)
assert np.min(front-back)>.05,('authored surfaces cross',float(np.min(front-back)))
dist=np.array([whole.boundary.distance(Point(p))for p in xy])*F;rho=np.clip(dist/.13,0,1);rounding=np.sqrt(np.maximum(0,2*rho-rho*rho));mid=(front+back)/2;gap=(front-back)*rounding;fz=mid+gap/2;rz=mid-gap/2
world=np.c_[(xy[:,0]-627)*F,(628-xy[:,1])*F];fv=np.c_[world,fz];rv=np.c_[world,rz];fv[boundary]=rv[boundary]=(fv[boundary]+rv[boundary])/2
if np.median(tm.Trimesh(fv,faces,process=False).face_normals[:,2])<0:faces=faces[:,::-1]
rev=np.empty(len(xy),int);rev[boundary]=np.flatnonzero(boundary);rev[~boundary]=len(xy)+np.arange((~boundary).sum());v=np.r_[fv,rv[~boundary]];ff=np.r_[faces,rev[faces[:,::-1]]];m=tm.Trimesh(v,ff,process=False);assert m.is_watertight and m.is_winding_consistent and (m.area_faces>0).all()
np.savez_compressed(O/'LM8-whole-exact.npz',vertices=v,faces=ff);m.export(O/'LM8-whole.stl');np.savez_compressed(O/'whole-domain-raw-construction.npz',source_XY=xy,front_faces=faces,authored_front_mm=front,authored_reverse_mm=back,distance_to_whole_free_boundary_mm=dist,closure_rounding=rounding,actual_front_XYZ=fv,actual_reverse_XYZ=rv,boundary=boundary,front_control_source_XY=cp,front_control_Z_mm=cz,reverse_control_source_XY=bp,reverse_control_Z_mm=bz)
(O/'whole-source-and-depth-controls.json').write_text(json.dumps({'role':'AUTHOR LM8c whole new continuous source tissue; no self pass','source_domains_proposed':P,'front_controls':C,'reverse_controls':{'source_XY':bp.tolist(),'Z_mm':bz.tolist()},'new_construction':'One connected projected whole material domain. Independently authored full front and reverse thin-plate surfaces; full shared shoulder transitions, then half-elliptic .13mm rolled free edges. Source image brightness/height/normal maps, LM1–8b meshes and chair geometry NOT loaded. XY domain and all Z remain new art proposals.','source_hidden_unknown':'Single illustration does not prove 3D/back/count. Root overlap and all section depths are artist invention. Source contracts are locators, not approval authority.','geometry_inheritance':'None. Own rejected8/8b controls are comparison only; all candidate triangles are new whole triangulation.','known_method_limit':'Complete front/reverse are paired XY graphs. No actual overhanging returned front is modeled. If source/actual side reading needs that, this construction is insufficient. Smooth thin-plate surfaces may suppress medium hierarchy or become lumpy and require independent rejection. No source-field microtexture added.','projected_domain_area_px2':whole.area,'triangulation_source_area_target_px2':.12,'front_reverse_gap_before_closure_range_mm':[float(np.min(front-back)),float(np.max(front-back))],'native_vertices':len(v),'native_faces':len(ff)},indent=2)+'\n')
fig,axs=plt.subplots(2,4,figsize=(19,14),dpi=155)
for ax,(lab,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',24,-135,None),('right',24,-45,None),('low',6,-90,None),('reverse',-90,-90,None),('opposite low',10,90,None),('rake left',90,-90,[.94,0,.342]),('rake right',90,-90,[-.94,0,.342])]):render(ax,[(m,np.array([.6]*3))],e,a,width=1400,light_direction=l,relief_shadows=False);ax.set_title(lab)
fig.suptitle('AUTHOR LM8c complete connected growing material · new front/reverse inference · UNAPPROVED');fig.tight_layout();fig.savefig(O/'actual-eight-whole.png');plt.close(fig);print('WHOLE',len(v),len(ff),'gap',np.min(front-back),np.max(front-back),flush=True)
