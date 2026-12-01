"""Alternative concept study: whole modeled rose-like bud, not source restoration.

The illustrated bud's hidden topology is not known. This explicitly offers a
new coherent botanical carving for concept review, not false source recovery.
No source-mask shell, original field, basal filler or texture is imported.
"""
import json,hashlib
from pathlib import Path
import numpy as np,trimesh as tm
from scipy.interpolate import PchipInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt
O=ROOT/'build/botanical-BLR-rose-concept-r1-2026-11-23';O.mkdir(exist_ok=True)
F=.0944206008583691
axis=np.array([0,.83,.56]);axis/=np.linalg.norm(axis);ex=np.array([1,0,0]);ey=np.cross(axis,ex)
# Each complete petal has its own overall pose, free-edge width/height, whole
# radial swelling and return. Counts/axes are authorship, not measured anatomy.
specs=[
 ('rear-left',145,9.2,4.45,.72,.26,.17,-.12),
 ('rear-crown',91,10.0,4.15,.88,.18,.23,.15),
 ('rear-right',39,9.25,4.55,.75,.31,.15,.10),
 ('left-outer',195,7.5,5.10,.70,.40,.25,-.16),
 ('right-outer',347,7.85,5.05,.69,.32,.22,.18),
 ('left-front',231,6.45,5.05,.62,.34,.16,.12),
 ('principal-front',274,6.10,5.30,.74,.32,.30,-.10),
 ('right-front',313,6.80,4.85,.61,.38,.19,.16),
 ('rear-inner-left',130,9.20,2.95,.79,.12,.10,.15),
 ('rear-inner-right',66,9.50,2.60,.86,.15,.12,-.18),
 ('inner-right-return',360,8.60,2.85,.61,.36,.18,-.12),
 ('inner-left',184,8.65,2.70,.65,.28,.14,.16),
 ('inner-fold-a',100,8.85,1.55,1.12,.12,.10,-.11),
 ('inner-fold-b',268,8.50,1.35,1.14,.16,.13,.14)]

def make_petal(spec):
 name,angle,H,R,spread,roll,notch,twist=spec
 us=np.linspace(-1,1,57);vs=np.linspace(0,1,81);u,v=np.meshgrid(us,vs)
 # Whole section: narrow gathered root -> swelling shoulder -> free returned
 # crown. The far end differs from the body, rather than an oval extruded slab.
 radial=PchipInterpolator([0,.22,.48,.72,.88,1],[.85,1.6,.76*R,1.035*R,1.02*R,.94*R])(v)
 width=spread*(.43+.57*np.sin(np.pi*v/2))
 a=np.deg2rad(angle)+u*width+twist*np.sin(np.pi*v)
 radial*=1-.11*u*u+.035*np.sin(2.5*u+.6)*np.sin(np.pi*v)
 turn=np.clip((v-.80)/.20,0,1);turn=turn*turn*(3-2*turn)
 radial+=roll*turn*(1-.35*u*u)
 h=H*v-.22*np.sin(np.pi*v)**2-notch*(1-u*u)**2*v**5
 h+=.16*np.sin(3*u+np.deg2rad(angle))*v**4-.20*turn*(1-.25*u*u)
 # Unequal crown cant changes complete face direction, not a crease overlay.
 h+=.12*u*np.sin(np.pi*v/2)
 middle=axis[None,None,:]*h[:,:,None]+ex[None,None,:]*(radial*np.cos(a))[:,:,None]+ey[None,None,:]*(radial*np.sin(a))[:,:,None]
 du=np.gradient(middle,axis=1);dv=np.gradient(middle,axis=0);normal=np.cross(du,dv);normal/=np.maximum(np.linalg.norm(normal,axis=2,keepdims=True),1e-12)
 thick=.25+.12*np.sin(np.pi*v)**2+.06*(1-v);front=middle+normal*thick[:,:,None]/2;back=middle-normal*thick[:,:,None]/2
 nv,nu=u.shape;N=nu*nv;verts=[front.reshape(-1,3),back.reshape(-1,3)];idx=np.arange(N).reshape(nv,nu);faces=[]
 for j in range(nv-1):
  for i in range(nu-1):
   aa,bb,cc,dd=idx[j,i],idx[j,i+1],idx[j+1,i],idx[j+1,i+1]
   faces.extend([[aa,bb,cc],[bb,dd,cc],[aa+N,cc+N,bb+N],[bb+N,cc+N,dd+N]])
 boundary=np.r_[idx[0,:],idx[1:,-1],idx[-1,-2::-1],idx[-2:0:-1,0]];p=middle.reshape(-1,3)[boundary];n=normal.reshape(-1,3)[boundary];radius=thick.ravel()[boundary]/2
 tangent=np.roll(p,-1,axis=0)-np.roll(p,1,axis=0);tangent/=np.maximum(np.linalg.norm(tangent,axis=1,keepdims=True),1e-12);outward=np.cross(tangent,n);outward/=np.maximum(np.linalg.norm(outward,axis=1,keepdims=True),1e-12)
 prev=boundary
 for k in range(1,9):
  theta=np.pi*k/9;ring=p+np.cos(theta)*n*radius[:,None]+np.sin(theta)*outward*radius[:,None];offset=sum(map(len,verts));ids=np.arange(offset,offset+len(p));verts.append(ring)
  for i in range(len(p)):
   j=(i+1)%len(p);faces.extend([[prev[i],ids[i],ids[j]],[prev[i],ids[j],prev[j]]])
  prev=ids
 ids=boundary+N
 for i in range(len(p)):
  j=(i+1)%len(p);faces.extend([[prev[i],ids[i],ids[j]],[prev[i],ids[j],prev[j]]])
 m=tm.Trimesh(np.vstack(verts),np.array(faces),process=False);m.fix_normals();assert m.is_watertight and m.is_winding_consistent
 return m,{'id':name,'angle_deg':angle,'growth_height_mm':H,'swelling_radius_mm':R,'spread_halfangle_rad':spread,'free_crown_roll_mm':roll,'crown_notch_mm':notch,'whole_twist_rad':twist}

meshes=[];records=[]
for spec in specs:
 m,r=make_petal(spec);meshes.append(m);records.append(r)
raw=tm.util.concatenate(meshes);lo,hi=raw.bounds
# New composition placement only. It shares the approximate original bud
# territory; its silhouette is explicitly NOT claimed identical to illustration.
targetlo=np.array([(958-627)*F,(628-991)*F,1.4]);targethi=np.array([(1078-627)*F,(628-874)*F,7.7]);scale=(targethi-targetlo)/(hi-lo)
for m,r in zip(meshes,records):
 m.vertices=(m.vertices-lo)*scale+targetlo;m.export(O/(r['id']+'.stl'));np.savez_compressed(O/(r['id']+'-exact.npz'),vertices=m.vertices,faces=m.faces)
raw=tm.util.concatenate(meshes);np.savez_compressed(O/'whole-rose-raw-exact.npz',vertices=raw.vertices,faces=raw.faces);raw.export(O/'whole-rose-raw.stl')
try:
 whole=tm.boolean.union(meshes,engine='manifold');operation='Manifold union of complete petals, no sculptural postprocessing'
except Exception as e:whole=raw;operation='UNION FAILED '+repr(e)+'; raw overlapping assembly, no accepted solid'
np.savez_compressed(O/'whole-rose-exact.npz',vertices=whole.vertices,faces=whole.faces);whole.export(O/'whole-rose-concept-r1.stl')
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=160)
for ax,(title,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):render(ax,[(whole,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('ALTERNATIVE CONCEPT R1 · modeled rose-like whole bud · NOT source restoration/approved');fig.tight_layout();fig.savefig(O/'actual-views.png');plt.close(fig)
(O/'study.json').write_text(json.dumps({'status':'UNAPPROVED ALTERNATIVE CONCEPT, not a source-restoration candidate or printablemaster','reason':'Repeated source-fitting construction routes failed to give coherent complete bud. This new sculpture is offered openly as a concept alternative; it cannot inherit originalconcept/geometry approvals or sourceownership contract. User must review a concrete wholeframe conceptual change before anyprint.','regional_period_intent':'Contemporary French1730–45inspired floral frame, not reproductionofidentifiedobject. Explicit historicalconcept gate/newreferencefeaturecomparison stillrequired; botanicalplausibilityaloneisnotperiodauthentication.','construction':'14 complete independently posed cupped/twisted petal bodies about tiltedgrowthaxis, unequal whole swelling/crownreturn sections, curved normalreverse and rounded3Dboundary. No scalarfield/masksourcepanels/commonmound/core/groundfloor/engravedanatomy imported. Bodycount is a new authorchoice notsourceclaim.','whole_petal_records':records,'affine_composition_placement':{'old_model_bounds':np.array([lo,hi]).tolist(),'new_bounds':whole.bounds.tolist(),'axis_scale':scale.tolist()},'union_operation':operation,'basic_inventory_only':{'vertices':len(whole.vertices),'faces':len(whole.faces),'watertight':bool(whole.is_watertight),'components':len(whole.split(only_watertight=False))},'not_claimed':['source silhouette preservation','source hidden anatomy','period realism review','sculptural pass','embedding/global intersections','toolpath/minwall/fit','print or publicationapproval'],'printed':False},indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print(operation,whole.bounds,flush=True)
