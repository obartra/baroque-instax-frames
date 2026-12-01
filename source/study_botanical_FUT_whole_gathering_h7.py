"""AUTHOR FUT H7 new complete compact receptacle/growinggrain anatomy.
No A6/A9 shape inputs; BODY7 untouched. Selfcheck actual visible root."""
from pathlib import Path
import numpy as np,trimesh as tm,json,hashlib,shutil
from skimage.measure import marching_cubes
R=Path('/Users/os/repos/baroque-instax-frames');O=R/'build/botanical-FUT-whole-gathering-h7-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691;BODY=R/'build/botanical-FUT-combined-whole-v7-2026-11-23/body-exact-solid.npz';shutil.copy2(BODY,O/'body-exact-solid.npz');D=json.load(open(R/'quality/author-FUT-whole-gathering-h1-2026-11-23/study.json'));G=D['grain_parameters'];pitch=.025;C=np.array([(282-627)*F,(628-162)*F,3.61]);rad=np.array([2.55,2.14,.76]);lo=C-rad-[.45,.45,.85];hi=C+rad+.4;axes=[np.arange(lo[k],hi[k]+pitch*.5,pitch)for k in range(3)];X,Y,Z=np.meshgrid(*axes,indexing='ij')
# Full rounded pearlike receptacle: short organically changing neck/shoulder,
# not box, flatapron, verticalwall or imagegeneratedfloor. Wholeheadvolume
# is intentional; ownership render must show whether visible barecore remains.
w=(Z-3.40)/.44;lean=.10*w;qqx=(X-C[0])/(2.22*(1+.10*np.clip(w,-1,1)));qqy=(Y-C[1]-lean)/(1.78*(1+.11*np.clip(w,-1,1)));core=(1-np.sqrt(qqx*qqx+qqy*qqy+w*w))*.44;field=core.copy();params=[]
allG=[]
for g in G:allG.append((g['sourceXY'],g['source_halfwidth_px'],g['form'],'sourcefront'))
for i,(x,y,a,b)in enumerate([(281,174,3.1,2.9),(283,169,2.5,2.7),(290,165,2.5,2.9),(295,164,2.8,2.9),(293,178,2.6,2.7),(276,177,2.5,2.9),(274,167,2.7,3.0),(266,170,2.4,2.9),(296,154,2.3,2.3),(286,153,2.0,2.2),(278,159,2.7,2.6),(272,159,2.5,2.6)]):allG.append(([x,y],[a,b],i%4,'sourcefront'))
# Complete side/reverse interpretations under compact head, not visible sourcecount.
for j in range(24):
 z=-.10-.46*(j+.5)/24.;a=j*2.399963229728653;rr=np.sqrt(1-z*z);nx,ny=rr*np.cos(a),rr*np.sin(a);allG.append(([282+nx*27,162-ny*23],[3.5+[0,.4,-.3,.2][j%4],3.3+[.2,-.3,.4,0][j%4]],j%4,'authoredsideback'))
for i,(xy,ab,typ,role)in enumerate(allG):
 if role=='authoredsideback' and xy[1]<156:ab=[ab[0]*.66,ab[1]*.63]
 sx,sy=xy;nx=(sx-282)/29.;ny=(162-sy)/25.;r=nx*nx+ny*ny
 if role=='sourcefront':
  if r>.99:nx*=np.sqrt(.99/r);ny*=np.sqrt(.99/r)
  nz=np.sqrt(max(.01,1-nx*nx-ny*ny))
 else:
  nz=-.1-.46*(i-len(G)-12+.5)/24.
 n=np.array([nx,ny,nz]);n/=np.linalg.norm(n);outer=C+rad*n;normal=n/rad;normal/=np.linalg.norm(normal);tan=np.array([1.,0,0]);tan-=normal*(normal@tan);tan/=np.linalg.norm(tan);v=np.cross(normal,tan);angle=np.deg2rad([14,-22,28,-12][typ]);u=np.cos(angle)*tan+np.sin(angle)*v;v=np.cross(normal,u);rot=np.stack([u,v,normal],1)
 # Broad complete body normal/thickness follows its own head, NOT corolla
 # localnormal. Rootshort/broad, so compactside rather than longcolumns.
 aa=ab[0]*F*[1.29,1.34,1.27,1.35][typ];bb=ab[1]*F*[1.35,1.28,1.37,1.30][typ];height=.08+.65*np.sqrt(aa*bb);lower=1.65
 c=outer-normal*.055
 # Individual complete upper bodies: lower outward crown, unequal tangential
 # crowding and transverse return. All foreground and receptacle formulas fixed.
 ident=i+1
 upper_back={68:(.82,.91,.63,.12),70:(.78,.86,.58,.15),73:(.80,.72,.53,.19),75:(.86,.89,.70,.09),76:(.88,.84,.66,.11),78:(.76,.87,.50,.20),81:(.84,.74,.59,.16),83:(.83,.90,.65,.12),86:(.74,.82,.56,.16),89:(.89,.86,.68,.10)}
 if ident in upper_back:
  au,bv,hh,inward=upper_back[ident];aa*=au;bb*=bv;height*=hh
  c-=normal*inward;c[1]-=[.08,.11,.06,.10][typ]
  c[0]+=(C[0]-c[0])*.035
 if ident in [29,30,31,32,33,34,35]:
  height*=[.80,.73,.76,.70][typ]
  c-=normal*[.025,.04,.02,.035][typ]
 ext=np.abs(rot)@np.array([aa*1.5,bb*1.5,height*lower*1.5]);idx=[np.flatnonzero((ax>=c[k]-ext[k]-.08)&(ax<=c[k]+ext[k]+.08))for k,ax in enumerate(axes)];ix=np.ix_(*idx);q=np.stack([X[ix]-c[0],Y[ix]-c[1],Z[ix]-c[2]],-1)@rot;uu=q[...,0]/aa;vv=q[...,1]/bb;ww=q[...,2]/height;uu=(uu-[.11,-.13,.08,-.10][typ]*vv*vv)/np.maximum(.7,1+[.12,-.09,.10,-.13][typ]*vv);ww=ww+[.12,-.10,.09,-.13][typ]*np.tanh(2*(uu+.12))*np.exp(-((vv+.08)/.9)**2)*np.clip(ww+.3,0,1)+.045*uu*vv
 # Source-guided complete principal grain section, not a tiny added detail.
 # Crowns, full shoulders, side turns and lower roots remain one material body.
 face_sections={1:('slant',.28,2.75,2.60),2:('longturn',-.30,2.65,2.75),3:('openreturn',.29,2.85,2.60),4:('broadfold',.37,2.75,2.85),5:('slant',-.34,2.95,2.75),6:('partialreturn',.30,2.65,2.70),7:('longturn',.28,2.75,2.55),8:('broadfold',-.31,2.85,2.70),9:('openreturn',.38,2.95,2.80),10:('slant',.31,2.70,2.65),11:('partialreturn',-.29,2.85,2.60),12:('longturn',.27,2.75,2.70),13:('broadfold',.26,2.80,2.65),14:('slant',-.29,2.85,2.75),52:('partialreturn',.27,2.75,2.60),53:('longturn',-.28,2.85,2.65),54:('slant',.26,2.70,2.75),55:('openreturn',-.25,2.80,2.60),57:('broadfold',.28,2.75,2.65),59:('longturn',.25,2.85,2.70),60:('slant',-.26,2.75,2.60),61:('partialreturn',.29,2.85,2.70)}
 npower=[2.2,2.5,2.3,2.65][typ];section_power=[2.15,2.5,2.3,2.65][typ]
 if ident in face_sections:
  shape,amp,npower,section_power=face_sections[ident]
  top=np.clip((ww+.18)/.62,0,1);top=top*top*(3-2*top)
  envelope=np.exp(-((uu+.13)/.83)**2-((vv-.11)/.81)**2)
  if shape=='longturn':turn=envelope*(.64+.36*uu)
  elif shape=='openreturn':turn=envelope*(.34+.66/(1+np.exp(-4.2*(vv+.12))))
  elif shape=='partialreturn':turn=envelope*(.30+.70/(1+np.exp(4.0*(uu-.08))))
  elif shape=='broadfold':turn=np.tanh(2.5*(uu+.10))*np.exp(-((vv+.11)/.86)**2)
  else:turn=.68*uu+.29*vv+.18*np.maximum(0,uu+.08)**2
  ww+=amp*turn*top
 ww=ww/np.where(ww<0,lower,1);p=section_power;norm=(abs(uu)**p+abs(vv)**p+abs(ww)**npower)**(1/p);val=(1-norm)*min(aa,bb,height);old=field[ix];k=.045;h=np.clip(.5+.5*(old-val)/k,0,1);field[ix]=val*(1-h)+old*h+k*h*(1-h)
 params.append({'id':i+1,'role':role,'sourceXY_proposal':xy,'centre_mm':c.tolist(),'rotation_columns':rot.tolist(),'radii_mm':[aa,bb,height],'lowerextent':lower,'form':typ,'h7_complete_face':face_sections.get(ident)})
# Preserve exact organicreceptacle alone as ownership diagnostic, not independent
# selectedsupportcomponent. No face deletion or maskfloor.
def mesh(f):
 raw=f.copy();f=f.copy();near=np.abs(f)<5e-6;f[near]=np.where(f[near]>=0,5e-6,-5e-6)
 ve,fa,_,_=marching_cubes(f,0,spacing=(pitch,)*3,allow_degenerate=False);ve=ve.astype('f8')+lo;m=tm.Trimesh(ve,fa,process=False)
 if m.volume<0:m.invert()
 return m
m=mesh(field);b=mesh(core);unposed=m.vertices.copy()
def pose(vertices):
 v=vertices.copy();sy=628-v[:,1]/F;a=np.clip((sy-172)/12,0,1);s=a*a*a*(10+a*(-15+6*a));v[:,1]+=2.5*F*s;v[:,2]+=.07+.35*s;return v
m.vertices=pose(m.vertices);b.vertices=pose(b.vertices)
np.savez_compressed(O/'centre-exact-solid.npz',vertices=m.vertices,faces=m.faces,unposed_vertices=unposed);m.export(O/'FUT-centre-h7.stl');np.savez_compressed(O/'receptacle-ownership-control.npz',vertices=b.vertices,faces=b.faces);np.savez_compressed(O/'raw-implicit-field.npz',field=field,receptacle_field=core,origin=lo,pitch=pitch)
meta={'role':'AUTHOR H7 whole compact head upper hierarchy proposal, no selfapproval','body_sha256':hashlib.sha256(BODY.read_bytes()).hexdigest(),'body_unchanged':True,'parent_h5_centre_sha256':'e6d3442e903ffad6116a06fbdf6968bca62c5ffa2d954983abd0b2ddbe92813e','h6_changes':'Ten individually selected complete upper side/back bodies have unequal full transverse widths, normal crown height and inward/downward crowding poses; seven original upper-edge sourcefront complete crowns have lower uneven outward sections. No grain deletion, global shrink or foreground/receptacle change. All surfaces newly sampled; no final triangles called unchanged. Sign-preserving5e-6 field floor before meshing, raw fields retained, epsilon not wall/motion bound.','construction':'Fresh wholeorganicroundedpearreceptacle+90completeunequalturnedgrainbodiesgrowaroundit; nobox/pad/floor,longcorollanormalcolumns,orA6/A9shapes. Receptacle shape/ownZ/root andwholegrainbacks/countareexplicitartistinference. Actualvisiblebarecore/roundedrootmustselfinspect; no assertionthatcoreisautomaticallyvalid.','parameters':params,'whole_pose':'Whole grain/receptacle body continuousY/Zpose atforeground: sourceYnew=y-2.5*smoothquintic((y-172)/12), Znew=Z+.07+.35*s. Compactfrontreturnclearscorollareverseratherthanflatfloor/cut/globalburial. SourceprojectionandZreinterpretationexplicit. Upperhiddenbackwholegrainwidthsreducedto.66/.63toretainfineruppercrowd.','pitch_mm':pitch,'numerical':{'vertices':len(m.vertices),'faces':len(m.faces),'closed':bool(m.is_watertight),'winding':bool(m.is_winding_consistent),'components':len(m.split(only_watertight=False)),'zero_area':int((m.area_faces==0).sum()),'volume':float(m.volume)}};(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n');shutil.copy2(__file__,O/'generator.py');print(meta['numerical'],flush=True)

meta=json.loads((O/'study.json').read_text());meta['h7_changes']='Twenty-two individually selected complete principal foreground/collar-neighbor grain crown/side cross-sections reauthored as unequal full longturn/slantedface/openreturn/partialreturn/broadfold bodies with own axial/transverse powers2.55–2.95 and amplitudes.25–.38axialradii; not separate caps/noise/engraving. H6upperfullposes and allothercontrols/core/body retained; finalunionall newlysampled. Whole anatomy/contacts require fresh review; no inheritedPASS.';(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n')
