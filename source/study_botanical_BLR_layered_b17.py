"""AUTHOR B17: whole BLR unequal broad wrapped solids, UNAPPROVED.
Fresh complete-body 3D control nets. No A5 mesh, raw source Z, P1--7 masks,
common heightfield mound, crease-delta tracks, or repeated annular rows.
"""
from pathlib import Path
import json,hashlib,sys
import numpy as np,trimesh as tm
from scipy.interpolate import PchipInterpolator
from PIL import Image
from critic_mesh_renderer import render
from render_utils import plt
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build/botanical-BLR-layered-b17-2026-11-23';OUT.mkdir(exist_ok=True)
F=.0944206008583691;SOURCE=ROOT/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png'
# Every array is an authored complete front 3D station curve, source XY + Zmm.
# Paths are qualitative source correspondences; depth and hidden continuations
# are INVENTED for this proposal. Body count is a modeling hypothesis only.
BODIES=[]
def add(id,role,rows,reverse_floor,reverse_retreat,observed,hidden):
 BODIES.append(dict(id=id,role=role,rows=rows,reverse_floor=reverse_floor,reverse_retreat=reverse_retreat,observed=observed,hidden=hidden))
add('rear-arched-bowl','Broad inward-looking rear body; complete source upper arch, lower shoulder hides beneath intervening wraps',[
 [[974,904,3.4],[982,891,4.3],[995,881,4.65],[1011,875,4.5],[1027,874,4.4],[1041,878,4.25],[1051,883,3.6]],
 [[976,909,3.2],[984,899,4.15],[997,889,4.15],[1012,883,3.85],[1027,883,3.8],[1042,886,3.9],[1052,891,3.1]],
 [[984,924,2.9],[991,913,3.4],[1002,902,3.4],[1015,899,3.1],[1028,900,3.0],[1040,907,3.2],[1053,913,2.8]],
 [[998,955,2.5],[1003,948,3.0],[1010,945,3.1],[1018,943,2.9],[1026,947,2.8],[1035,952,2.7],[1040,958,2.5]],
 [[1006,983,2.1],[1009,981,2.4],[1013,980,2.6],[1018,980,2.7],[1023,981,2.5],[1027,983,2.2],[1029,985,2.0]]],1.4,.15,'Upper arch/free edge x974–1051,y875–904; broad concave-looking rear face; right continuation meets FLR','Lower body, reverse and root paths are author inference')
add('intervening-arch-body','Unequal staggered broad returning body between rear arch and inner row; not a flower-wide circular tier',[
 [[982,915,3.9],[991,905,5.1],[1003,899,5.45],[1015,896,5.55],[1024,900,5.2],[1034,899,5.3],[1045,912,4.2]],
 [[985,921,3.5],[994,913,4.7],[1005,907,4.9],[1015,904,4.7],[1025,908,4.55],[1035,907,4.6],[1046,918,3.5]],
 [[991,935,3.0],[998,926,3.8],[1007,919,4.0],[1017,917,3.8],[1027,921,3.7],[1038,925,3.6],[1045,932,3.0]],
 [[1001,963,2.6],[1006,955,3.1],[1013,953,3.3],[1020,953,3.25],[1028,956,3.0],[1034,961,2.8],[1038,965,2.6]],
 [[1008,985,2.1],[1012,983,2.5],[1016,982,2.7],[1020,982,2.8],[1024,983,2.6],[1028,985,2.3],[1030,987,2.1]]],1.5,.13,'Upper unequal crest and face x982–1045,y896–923 interrupted by next wraps','Complete lower body/petal ownership unproved; station completion hidden')
add('inner-scalloped-body','Broad inward-facing lower row with unequal crest, terminating under inner-right/left-front bodies',[
 [[990,925,4.0],[996,915,5.45],[1007,909,5.8],[1018,906,5.85],[1027,910,5.5],[1036,908,5.6],[1044,916,4.4]],
 [[992,932,3.7],[999,923,4.85],[1009,917,4.8],[1018,914,4.6],[1028,918,4.7],[1037,917,4.9],[1045,925,3.8]],
 [[998,945,3.2],[1004,937,3.8],[1012,930,4.0],[1021,929,4.0],[1029,933,4.1],[1036,938,3.8],[1041,945,3.2]],
 [[1005,966,2.6],[1010,960,3.0],[1016,957,3.3],[1022,957,3.35],[1027,960,3.2],[1032,964,2.9],[1035,968,2.6]],
 [[1011,985,2.1],[1014,984,2.4],[1017,983,2.6],[1021,983,2.7],[1025,984,2.5],[1028,985,2.3],[1030,987,2.1]]],1.55,.12,'Lower unequal rim and broad face above centre locator, not a uniform row or full disk','Reverse and root concealed; number of complete source petals unknown')
add('inner-right-whole-turn','Broad upright right body plus substantial high returned hood; hidden lower continuation under foreground',[
 [[1026,920,4.7],[1028,910,5.65],[1034,902,6.0],[1039,901,6.1],[1044,908,5.8],[1049,918,5.4],[1053,929,4.4]],
 [[1027,926,4.6],[1029,917,5.7],[1035,910,5.6],[1040,909,5.35],[1045,916,5.2],[1050,925,5.15],[1053,935,4.3]],
 [[1027,934,4.5],[1031,926,6.15],[1036,922,6.6],[1041,922,6.7],[1046,927,6.4],[1050,934,5.6],[1052,944,4.3]],
 [[1030,945,4.0],[1034,939,5.6],[1038,936,6.4],[1043,937,6.6],[1047,942,5.95],[1050,949,5.0],[1050,955,3.9]],
 [[1033,958,3.1],[1036,955,3.7],[1040,954,4.1],[1043,955,4.3],[1046,958,3.9],[1048,961,3.5],[1048,964,3.0]]],2.25,.18,'Broad inner-right face x1027–1053,y913–948 and higher tongue/turn near1034–1044,898–910','Whether hood and lower face are one source petal is unknown; proposal joins them continuously')
add('outer-left-whole-wrap','Convex left outside shoulder changing into a broad inward-looking face; no narrow constant crescent',[
 [[958,939,3.1],[962,923,4.4],[973,910,5.1],[983,903,5.5],[994,901,5.4],[1003,906,4.9],[1007,915,3.8]],
 [[960,949,3.2],[965,935,4.8],[975,923,5.35],[985,918,5.1],[995,919,4.4],[1003,924,4.1],[1008,932,3.4]],
 [[965,963,3.0],[972,952,4.8],[982,942,5.35],[990,940,5.0],[999,942,4.5],[1007,948,3.9],[1013,957,3.1]],
 [[977,976,2.8],[985,968,4.5],[993,963,5.1],[1000,963,4.9],[1008,967,4.4],[1015,974,3.5],[1020,982,2.6]],
 [[997,986,2.3],[1002,986,3.1],[1007,986,3.6],[1012,987,3.8],[1017,988,3.4],[1021,989,2.8],[1024,990,2.2]]],1.5,.19,'Outside x958–1007,y901–986, side shoulder/inner face; lower source contact against neighbor','Hidden full ownership/outer left wrap backside/root inferred')
add('left-foreground-whole-wrap','Broad high foreground-left body with unequal upper lips, convex face and gathered lower turn',[
 [[972,942,4.0],[979,932,5.9],[986,927,6.6],[993,931,6.5],[1000,935,6.25],[1008,933,6.1],[1015,938,5.1]],
 [[974,954,4.0],[981,943,6.25],[989,936,6.85],[997,939,6.8],[1004,942,6.6],[1012,941,6.1],[1019,946,4.9]],
 [[981,969,3.6],[987,958,6.0],[995,950,7.1],[1002,950,7.25],[1009,954,7.0],[1016,961,5.7],[1021,970,3.8]],
 [[992,982,3.0],[998,975,5.0],[1005,970,6.2],[1011,973,6.1],[1017,978,5.1],[1022,983,3.8],[1025,987,2.8]],
 [[1007,990,2.4],[1011,989,3.1],[1015,988,3.65],[1019,988,3.8],[1023,989,3.3],[1026,990,2.8],[1028,990,2.3]]],1.65,.16,'High left-front lip source972–1015,927–942 and broad face to basal gather; real local overlaps','Source P2/P6 whole ownership uncertain; this proposes two broad connected-looking source-facing bodies with local overlap')
add('principal-foreground-whole-body','Broad complete foreground crown flows into convex lower body; upper crown is real body edge, not an incised arch',[
 [[991,958,4.6],[998,949,6.6],[1007,943,7.05],[1016,938,7.25],[1023,940,7.3],[1030,948,6.95],[1035,957,4.8]],
 [[990,966,4.5],[998,956,6.9],[1008,949,7.5],[1017,946,7.7],[1026,949,7.5],[1035,957,6.8],[1041,966,4.5]],
 [[993,978,3.9],[1000,967,6.5],[1010,960,7.85],[1019,960,8.05],[1029,964,7.6],[1039,971,6.0],[1046,979,3.7]],
 [[1001,986,3.1],[1007,980,4.9],[1016,975,6.1],[1024,976,6.0],[1033,980,5.2],[1040,984,4.1],[1045,985,2.9]],
 [[1011,991,2.5],[1016,990,3.0],[1021,989,3.4],[1026,989,3.5],[1031,989,3.2],[1036,987,2.8],[1040,986,2.4]]],1.7,.15,'Broad convex foreground body x991–1046,y938–991, crown masks pocket locally; side continuation overlaps right flank','Full hidden reverse/count/root remains invented; crown is complete body proposal, not old P7 mask')
add('outer-right-whole-flank','Upper inward-looking shoulder becomes full convex lower wrapping flank, gathered behind foreground edge',[
 [[1053,929,3.6],[1056,918,4.4],[1062,916,4.8],[1069,921,4.7],[1074,927,4.3],[1077,935,3.9],[1078,944,3.0]],
 [[1050,942,3.7],[1056,932,4.9],[1063,930,5.0],[1069,935,4.7],[1074,942,4.3],[1075,950,3.8],[1073,958,2.8]],
 [[1041,962,3.5],[1048,951,5.8],[1056,944,6.35],[1064,947,6.0],[1070,954,4.9],[1069,965,3.7],[1064,973,2.8]],
 [[1029,980,2.8],[1038,971,4.7],[1047,965,5.75],[1055,968,5.6],[1060,973,4.5],[1054,980,3.5],[1045,985,2.6]],
 [[1019,990,2.3],[1025,988,3.0],[1031,986,3.6],[1037,985,3.8],[1041,985,3.25],[1044,985,2.8],[1046,984,2.3]]],1.6,.18,'Outer right source contour1073–1078,918–958 and broad flank toward1031–1046,989','Upper continuation under FLR and calyx/root unknown; no source-exterior added root')

# Author B3 whole-body integration, after raw B1/B2 actual views: concealed
# reverse XY stays aligned rather than shearing into the front at the root.
# Broad rolled shoulders are part of each complete front control net, not an
# added scalar crest or common flower mound.
for b in BODIES:b['reverse_retreat']=0.0
for b in BODIES:
 if b['id'] in ['rear-arched-bowl','intervening-arch-body','inner-scalloped-body']:
  r0=np.array(b['rows'][0],float);r1=np.array(b['rows'][1],float)
  q=.80*r0+.20*r1
  bumps={'rear-arched-bowl':[0,.10,.25,.30,.23,.12,0], 'intervening-arch-body':[0,.12,.25,.28,.18,.10,0], 'inner-scalloped-body':[0,.12,.22,.23,.17,.12,0]}[b['id']]
  q[:,2]=r0[:,2]+np.array(bumps);b['rows'].insert(1,q.tolist())
# Retain a rounded full basal mass. These hidden/basal numerical poses are
# author inference and are not an invented collar or a source Z assertion.
for b in BODIES:
 if b['id'] in ['outer-left-whole-wrap','left-foreground-whole-wrap','principal-foreground-whole-body','outer-right-whole-flank']:
  for row in b['rows']:
   for xyz in row:
    if xyz[1]>974:xyz[2]+=min((xyz[1]-974)/17,1)*1.15
# The high inner body disappears into an actual broad right foreground overlap,
# rather than closing a missing wedge with a hidden image/heightfield floor.
add('right-foreground-whole-overlap','Unequal high right lip and broad lower wrapping body, interleaving principal crown and outer flank',[
 [[1034,956,4.8],[1041,949,6.1],[1048,942,6.45],[1053,939,6.5],[1057,946,6.25],[1059,954,5.5],[1060,958,4.4]],
 [[1030,969,4.4],[1037,961,6.1],[1045,954,6.55],[1051,950,6.8],[1057,955,6.4],[1058,964,5.4],[1057,972,3.9]],
 [[1026,983,3.7],[1033,974,5.5],[1041,969,6.15],[1048,968,6.2],[1053,972,5.4],[1052,979,4.3],[1046,985,3.6]],
 [[1016,990,3.0],[1020,990,3.6],[1025,990,4.2],[1029,989,4.45],[1034,989,4.1],[1038,987,3.6],[1040,986,3.1]]],1.8,0.0,'Separate source-right high overlap at1034–1057,939–956 and curved full flank to gathered base; not a source count assertion','Whole ownership relative to outer right body is an explicit author split; hidden reverse/root inferred')


# B17 actual-source exterior recheck: the B10 upper-right gap was omitted
# visible outer-wall material, not a demonstrated open flower gap.
for b in BODIES:
 if b['id']=='outer-right-whole-flank':
  topxy=[[1050,882],[1053,890],[1053,899],[1059,905],[1067,910],[1073,918],[1078,934]]
  for xyz,xy in zip(b['rows'][0],topxy):xyz[:2]=xy
# B8 source-owned full-body charts: independently authored inferred root routes
# replace crossed intermediate XY paths in the local B1--B3 drafts. Visible
# upper crest remains explicit; side widening differs by anatomical body.
CHARTS={
 'left-foreground-whole-wrap':(1005,1028,989,3.5),
 'principal-foreground-whole-body':(1013,1020,991,7.0),
 'outer-right-whole-flank':(1023,1057,973,0.0),
 'right-foreground-whole-overlap':(1016,1040,989,2.0)}
for b in BODIES:
 if b['id'] in CHARTS:
  xl,xr,yr,bulge=CHARTS[b['id']];net=np.array(b['rows'],float);top=net[0,:,:2].copy();u=np.linspace(0,1,7);rootx=xl+(xr-xl)*u
  tvals=np.linspace(0,1,len(net))
  for j,tval in enumerate(tvals):
   net[j,:,0]=(1-tval)*top[:,0]+tval*rootx+bulge*np.sin(np.pi*tval)*(2*u-1)
   net[j,:,1]=(1-tval)*top[:,1]+tval*yr
  b['rows']=net.tolist();b['b8_chart_inference']={'root_x_range_px':[xl,xr],'root_y_px':yr,'side_bulge_px':bulge,'depth_stations':'independently authored existing B3 Z stations retained; no source depth'}
 if b['id']=='outer-left-whole-wrap':b['rows'][-1][-1][1]=988.5

# B9 roots turn INTO the compact carved bud material. They do not terminate as
# a visible fan of thin U-ended shells. These are hidden authored continuations.
for b in BODIES:
 for xyz in b['rows'][-1]:xyz[2]=3.1
 b['b9_hidden_root_depth_mm']=3.1

for b in BODIES:
 if b['id']=='rear-arched-bowl':
  edge=np.array([[974,904],[980,900],[983,894],[988,888],[996,883],[1005,879],[1015,875],[1025,874],[1035,876],[1044,879],[1050,882]],float)
  net=np.array(b['rows']);u0=np.linspace(0,1,net.shape[1]);u=np.linspace(0,1,len(edge));net=PchipInterpolator(u0,net,axis=1)(u)
  for j,tval in enumerate(np.linspace(0,1,len(net))):
   net[j,:,0]=(1-tval)*edge[:,0]+tval*np.linspace(1006,1029,len(edge))
   net[j,:,1]=(1-tval)*edge[:,1]+tval*985
  b['rows']=net.tolist();b['b11_external_boundary_recheck']='Observed source arch whole edge,11stations; intermediate/root route inferred, no clipping/mask fill'

# B17 complete outer-right body carries the observed full free flank, not only
# the upper shoulder. Four boundary roles determine one broad continuous chart:
# upper FLR/contact edge; actual outer side; basal gather; inferred inner edge.
for b in BODIES:
 if b['id']=='outer-right-whole-flank':
  net=np.array(b['rows']);u=np.linspace(0,1,7);v=np.linspace(0,1,len(net));top=net[0,:,:2].copy()
  bottom=np.c_[np.linspace(1016,1031,7),np.full(7,989.)]
  left=np.array([[1050,882],[1042,910],[1032,935],[1020,958],[1016,989]],float)
  right=np.array([[1078,934],[1073,958],[1058,977],[1045,984],[1031,989]],float)
  for j,t in enumerate(v):
   for i,su in enumerate(u):
    bil=(1-su)*(1-t)*top[0]+su*(1-t)*top[-1]+(1-su)*t*bottom[0]+su*t*bottom[-1]
    net[j,i,:2]=(1-t)*top[i]+t*bottom[i]+(1-su)*left[j]+su*right[j]-bil
  b['rows']=net.tolist();b['b13_source_boundary_roles']={'upper':top.tolist(),'outer_free_edge':right.tolist(),'basal_gather':bottom.tolist(),'inferred_inner_contact':left.tolist(),'construction':'Complete 4-boundary Coons chart in sourceXY; independent authored Z stations retained, no source brightness depth, padding or fill panel'}

def interp_net(net,nu=61,nv=65):
 net=np.asarray(net,float);u0=np.linspace(0,1,net.shape[1]);v0=np.linspace(0,1,net.shape[0]);u=np.linspace(0,1,nu);v=np.linspace(0,1,nv)
 along=PchipInterpolator(u0,net,axis=1)(u);out=PchipInterpolator(v0,along,axis=0)(v)
 return out,u,v

# B17 AUTHOR: all front station Z reposed about the buried root, not flat-clipped.
# Retain actual unequal broad chart curvature. This is a new whole proposal.
for b in BODIES:
 for row in b['rows']:
  for xyz in row:xyz[2]=1.4+.83*(xyz[2]-1.4)

def bodymesh(b):
 front,u,v=interp_net(b['rows']);nv,nu=front.shape[:2];uu,vv=np.meshgrid(u,v)
 # New explicit inferred volume: a full broad reverse, retreating toward an
 # authored internal root. Front/reverse meet at a rounded elliptic body edge.
 # This is NOT a constant offset skin or padding an old locator polygon.
 edgeweight=(np.maximum(np.sin(np.pi*uu)*np.sin(np.pi*vv),0))**.52
 edgeweight[[0,-1],:]=0;edgeweight[:,[0,-1]]=0
 # Reverse core Z is independently authored per body; thickness changes across
 # the full volume and vanishes only at its mathematical perimeter.
 back=front.copy()
 # Complete varied reverse follows each curved face. Free shoulders remain
 # comparatively thin; buried roots gather more material, without a deep
 # block under every visible lobe. All numerical dimensions are new artist
 # inference, not calibrated printing limits or source depth.
 thickness=(.38+.62*vv+.12*np.sin(np.pi*uu)**2+.10*vv*np.cos(2*np.pi*uu))
 back[:,:,2]=front[:,:,2]-thickness*edgeweight
 root=np.array(b['rows'][-1][3][:2]);back[:,:,:2]+=b['reverse_retreat']*edgeweight[:,:,None]*(root-front[:,:,:2])
 # The author control surface receives a gentle *primary* asymmetric broad-face
 # crown, independent of raw source brightness or scalar-detail residual.
 # Already explicit front Z stations carry the principal whole-body curvature.
 fp=front.reshape(-1,3);bp=back.reshape(-1,3);xyz=np.vstack([fp,bp]);xyz[:,0]=(xyz[:,0]-627)*F;xyz[:,1]=(628-xyz[:,1])*F
 idx=np.arange(nu*nv).reshape(nv,nu);faces=[]
 for j in range(nv-1):
  for i in range(nu-1):
   a=idx[j,i];bb=idx[j,i+1];c=idx[j+1,i];d=idx[j+1,i+1]
   if (j==0 and i==0) or (j==nv-2 and i==nu-2):
    # Avoid a doubled zero-volume triangle containing only perimeter vertices.
    faces.extend([[a,c,d],[a,d,bb],[a+nu*nv,d+nu*nv,c+nu*nv],[a+nu*nv,bb+nu*nv,d+nu*nv]])
   else:faces.extend([[a,c,bb],[bb,c,d],[a+nu*nv,bb+nu*nv,c+nu*nv],[bb+nu*nv,d+nu*nv,c+nu*nv]])
 m=tm.Trimesh(xyz,np.array(faces),process=True);m.update_faces(m.nondegenerate_faces());m.remove_unreferenced_vertices();m.fix_normals()
 du=np.gradient(front[:,:,:2],axis=1);dv=np.gradient(front[:,:,:2],axis=0);jac=du[:,:,0]*dv[:,:,1]-du[:,:,1]*dv[:,:,0]
 b['b8_front_projected_jacobian']={'minimum':float(jac.min()),'nonpositive_samples':int(np.count_nonzero(jac<=0))}
 return m,front,back
meshes=[];records=[]
for b in BODIES:
 m,front,back=bodymesh(b);meshes.append(m);m.export(OUT/(b['id']+'.stl'));np.savez_compressed(OUT/(b['id']+'-exact.npz'),vertices=m.vertices,faces=m.faces,front_control=np.array(b['rows']),front_grid=front,reverse_grid=back)
 records.append({**b,'vertices':len(m.vertices),'faces':len(m.faces),'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'volume_mm3':float(m.volume)})
# B10 removes the B9 internal core: its exposed basal silhouette read as a collar.
# Constant hidden root endpoint heights are retained as direct author poses.
# Tiny source-located unequal centre-like volumes are partly embedded in the
# authored inner body's own front face, not suspended over a generic floor.
from scipy.interpolate import LinearNDInterpolator
inner=np.load(OUT/'inner-scalloped-body-exact.npz')['front_grid'].reshape(-1,3)
centrebase=LinearNDInterpolator(inner[:,:2],inner[:,2])
CENTRES=[(997.5,925,1.9,1.7,.28),(1002,922.5,2.3,1.8,.32),(1006.5,920.5,1.9,1.8,.30),(1011,919,2.2,1.7,.31),(1016,921,2.1,2.0,.34),(1021,923,2.2,1.9,.32),(1025,926,1.8,1.7,.28),(1001,927.5,2.0,1.4,.27),(1007,925.2,2.2,1.6,.29),(1013,925.6,2.1,1.7,.28),(1018.5,928,2.1,1.4,.26)]
for i,(x,y,rx,ry,rz) in enumerate(CENTRES):
 z=float(centrebase(x,y))+.07
 if not np.isfinite(z):raise ValueError('centre outside authored inner body')
 m=tm.creation.icosphere(subdivisions=2,radius=1);m.apply_scale([rx*F,ry*F,rz]);m.apply_translation([(x-627)*F,(628-y)*F,z]);meshes.append(m)
raw=tm.util.concatenate(meshes);raw.export(OUT/'whole-bud-raw-assembly.ply');np.savez_compressed(OUT/'whole-bud-raw-exact.npz',vertices=raw.vertices,faces=raw.faces)
# Exact boolean of complete authored volumes, not XY padding/mask fill. No
# smoothing, shrinkwrap or surface-height reapplication after this operation.
try:
 union=tm.boolean.union(meshes,engine='manifold');union.export(OUT/'whole-bud-union.stl');union.export(OUT/'whole-bud-union.ply');np.savez_compressed(OUT/'whole-bud-union-exact.npz',vertices=union.vertices,faces=union.faces);unionstatus='manifold boolean union; no post smoothing or sculptural repair'
except Exception as e:
 union=raw;unionstatus='FAILED '+repr(e)+'; raw assembly displayed, not a union'
views=[('front',90,-90,None),('left-oblique',30,-125,None),('right-oblique',30,-55,None),('bottom-low',10,-90,None),('rake-left',90,-90,[-.94,0,.342]),('rake-right',90,-90,[.94,0,.342]),('reverse',-90,-90,None)]
for name,e,a,light in views:
 fig,ax=plt.subplots(figsize=(7,7),dpi=140);render(ax,[(union,np.array([.60]*3))],e,a,width=1100,light_direction=light);ax.set_title('BLR whole broad layered B17 · AUTHOR / UNAPPROVED',fontsize=10);fig.tight_layout();fig.savefig(OUT/(name+'.png'));plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=150)
for ax,(name,*_) in zip(axs.flat,views):ax.imshow(Image.open(OUT/(name+'.png')));ax.axis('off');ax.set_title(name)
fig.tight_layout();fig.savefig(OUT/'actual-six-views.png');plt.close(fig)
# Distinct actual bodies shown separately in the same shared native coordinates.
fig,axs=plt.subplots(3,3,figsize=(15,14),dpi=140)
for ax,b,m in zip(axs.flat,BODIES,meshes):render(ax,[(m,np.array([.6]*3))],45,-100,width=650);ax.set_title(b['id'],fontsize=9)
fig.suptitle('Separate COMPLETE authored broad solids · no source petal count claim');fig.tight_layout();fig.savefig(OUT/'individual-complete-bodies.png');plt.close(fig)
im=Image.open(SOURCE).convert('RGB');box=(942,864,1106,1009);crop=im.crop(box);crop.resize((820,725)).save(OUT/'source-context-original.png')
limits=(((942-627)*F,(628-1009)*F),((1106-627)*F,(628-864)*F))
fig,axs=plt.subplots(1,2,figsize=(12,6),dpi=180);axs[0].imshow(crop,extent=(limits[0][0],limits[1][0],limits[0][1],limits[1][1]));axs[0].set_aspect('equal');axs[0].axis('off');axs[0].set_title('Original illustration · complete BLR + context');render(axs[1],[(union,np.array([.60]*3))],90,-90,limits=limits,width=1200);axs[1].set_title('Exact B17 actual triangles · isolated / UNAPPROVED');fig.suptitle('Same source/native XY scale and crop');fig.tight_layout();fig.savefig(OUT/'source-versus-actual-matched-front.png');plt.close(fig)
fig,ax=plt.subplots(figsize=(9,8),dpi=160);ax.imshow(im);colors=plt.cm.tab10(np.linspace(0,1,len(BODIES)))
for b,color in zip(BODIES,colors):
 p=np.array(b['rows']);ax.plot(p[0,:,0],p[0,:,1],c=color,lw=2,label=b['id']+' crest/free face interface');
 for row in p[1:]:ax.plot(row[:,0],row[:,1],c=color,lw=.6,ls='--',alpha=.6)
ax.set_xlim(946,1090);ax.set_ylim(1001,867);ax.legend(fontsize=5);ax.set_title('B17 AUTHOR whole-body station nets; dashed lower completions inferred');fig.tight_layout();fig.savefig(OUT/'source-authored-whole-body-stations.png');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(18,8),dpi=160);segments={}
for ax,(axis,pcoord) in zip(axs.flat,[(1,895),(1,905),(1,914),(1,938),(1,960),(0,1005),(0,1022),(0,1037)]):
 n=np.eye(3)[axis];origin=np.zeros(3);origin[axis]=(628-pcoord)*F if axis==1 else (pcoord-627)*F;sec=union.section(plane_normal=n,plane_origin=origin);runs=[]
 if sec is not None:
  for ent in sec.entities:
   r=ent.discrete(sec.vertices);runs.append(r);ax.plot((r[:,0]/F+627) if axis==1 else (628-r[:,1]/F),r[:,2],lw=.7)
 segments[f'{axis}-{pcoord}']=[r.tolist() for r in runs];ax.set_title(('source y=' if axis==1 else 'source x=')+str(pcoord));ax.set_ylabel('authored Z mm');ax.set_xlabel('source x px' if axis==1 else 'source y px');ax.set_aspect(1/F);ax.grid(alpha=.25)
fig.suptitle('B17 actual whole union triangle sections · equal physical axes');fig.tight_layout();fig.savefig(OUT/'exact-sections-equal-mm.png');plt.close(fig);(OUT/'exact-section-polylines.json').write_text(json.dumps(segments))
inputs=[SOURCE,ROOT/'quality/source-full-organ-botanical-2026-11-23/frozen-full-organ-contract.json',ROOT/'quality/source-BLR-broad-turns-addendum-2026-11-23/report.txt',ROOT/'quality/sculptural-target-botanical-2026-11-22/BLR-A5-2026-11-23/REPORT.md',Path(__file__)]
meta={'b17_revision':'Front whole XYZ station pose scaled .83 about1.4mm. New complete varied reverse thickness .38+.62*v+.12*sin(pi*u)^2+.10*v*cos(2*pi*u), multiplied continuous edgeweight. No deep per-body reverse_floor carried into new reverse. Prior B13 statements are historical source code context, not B17 construction claim. No new core/field/fill. Primary/sourcecount/sideanatomy must be rejudged.', 'status':'AUTHOR B17 COMPLETE VISIBLE-BODY PROPOSAL, UNAPPROVED; cannot approve own geometry','change':'Fresh complete broad volumetric bodies from unequal independently authored XYZ control nets; A5 mound/crease-delta generator and geometry are not imported. No scalar source height/detail used.','source_vs_inference':'Source free/overlap edges qualitatively locate complete body proposals; numerical Z, hidden roots, reverses and body ownership/count invented explicitly. Fullorgan contract remains proposed, not cutting/loft authority.','basal_material':'NONE: B9 added basal core not carried into B10; no filler/pad/calyx/collar.','body_count':'Nine modeled broad bodies is an author hypothesis, not nine proved petals; no P1--7 face mask reused, no generic repeated annular/ribbon row. Each net is distinct complete front-to-root anatomy with nonconstant reverse.','operation_provenance':'PCHIP interpolation of complete unequal XYZ station nets, with B8 explicitly authored noncrossing XY/root routes for four whole-body charts and a corrected outer-left hidden endpoint. Independent Z stations; same XY reverse below front with varying depth to independent per-body cores. Exact perimeter merge and corner-diagonal topology; degenerate-face removal/winding; manifold union. No A5 common field, old masks, source brightness depth, scalar crease delta, post smoothing, reskin or generic added backing. B10: no added basal core. ConstantZ3.1 root endpoint poses replace varied arched terminal cutouts directly; no outer support/calyx/root collar. B11 rechecks actual source complete rear free boundary and outer-right FLR/contact wall; no silhouette fill/crop. B12 deliberately overlaps the outer-right whole-body inferred inner/root boundary with the rear body, closing an unsupported air gap without adding a fill panel. B17 complete outer-right chart follows observed outer free flank through the lower gathering; not an added fill panel or mask expansion. Local B1--B12 are superseded technical/art experiments.','union_operation':unionstatus,'source_path':str(SOURCE),'inputs':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in inputs],'bodies':records,'union':{'vertices':len(union.vertices),'faces':len(union.faces),'watertight':bool(union.is_watertight),'winding_consistent':bool(union.is_winding_consistent),'components':len(union.split(only_watertight=False)),'volume_mm3':float(union.volume),'bounds_mm':union.bounds.tolist()},'not_claimed':['independent approval','period authentication','source recovered depth','source count/species','hidden reverse/root/FLR installation','fine detail completed','manufacturing validity','printing/publication']}
(OUT/'study.json').write_text(json.dumps(meta,indent=2)+'\n');(OUT/'generator.py').write_bytes(Path(__file__).read_bytes());print(json.dumps({'union':meta['union'],'operation':unionstatus,'body_closed':[(b['id'],b['watertight']) for b in records]},indent=2))
