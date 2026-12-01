"""AUTHOR CL21 complete end-volume replacements on retained CL19 mother/fans.
Own source sections/ownership, all hidden XYZ authored. No selfapproval.
Old wrong cap territories are replaced, not incised or textured to appear fixed.
"""
from pathlib import Path
import json,hashlib,shutil,numpy as np,trimesh as tm,shapely,manifold3d as mm
from scipy.interpolate import PchipInterpolator,CubicSpline
from shapely.ops import split
R=Path(__file__).resolve().parents[1];O=R/'build/botanical-CL-whole-ends-v21-2026-11-23';O.mkdir(exist_ok=True);F=.0944206008583691
P=R/'quality/author-CL-complete-faces-v19-2026-11-23/frozen-build/body-exact-solid.npz';SOURCE=R/'studies/period-catalog-six/16-Rocaille-Botanical-Garland-master-v1.png';d=np.load(P);old=tm.Trimesh(d['vertices'],d['faces'],process=False);v=old.vertices.copy();sx=v[:,0]/F+627;sy=628-v[:,1]/F
# Whole retained rear leaf pose only. Source~58-76/933-961 is behind the C,
# not the C free outside margin; make this distinction explicit in geometry.
q=lambda a:(lambda z:z*z*(3-2*z))(np.clip(a,0,1))
w=q((sx-52)/7)*q((84-sx)/8)*q((sy-927)/7)*q((970-sy)/7);rear_delta=-.75*w;v[:,2]+=rear_delta;posed=tm.Trimesh(v,old.faces,process=False);np.savez_compressed(O/'CL19-retained-with-rear-leaf-pose.npz',vertices=v,faces=old.faces,rear_leaf_delta_Z=rear_delta)
# Exact old native front/next reverse lookup in the retained actual root zone.
T=posed.triangles;cross=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);px=np.c_[T[:,:,0].min(1)/F+627,628-T[:,:,1].max(1)/F];py=np.c_[T[:,:,0].max(1)/F+627,628-T[:,:,1].min(1)/F];sel=(abs(cross[:,2])>1e-12)&(px[:,0]<180)&(py[:,0]>85)&(px[:,1]<1060)&(py[:,1]>1000);TR=T[sel];orient=np.sign(cross[sel,2]);native_ids=np.flatnonzero(sel);tree=shapely.STRtree(shapely.polygons(TR[:,:,:2]));np.savez_compressed(O/'retained-native-root-reference.npz',triangles=TR,orientation=orient,native_face_ids=native_ids)
def interval(xy,strict=True):
 pi,ti=tree.query(shapely.points(xy),predicate='intersects');t=TR[ti];a=t[:,0,:2];e=t[:,1,:2]-a;g=t[:,2,:2]-a;q0=xy[pi]-a;den=e[:,0]*g[:,1]-e[:,1]*g[:,0];u=(q0[:,0]*g[:,1]-q0[:,1]*g[:,0])/den;w0=(e[:,0]*q0[:,1]-e[:,1]*q0[:,0])/den;z=t[:,0,2]+u*(t[:,1,2]-t[:,0,2])+w0*(t[:,2,2]-t[:,0,2]);fr=np.full(len(xy),-np.inf);positive=orient[ti]>0;np.maximum.at(fr,pi[positive],z[positive]);br=np.full(len(xy),-np.inf);negative=(orient[ti]<0)&(z<fr[pi]-1e-7);np.maximum.at(br,pi[negative],z[negative]);valid=np.isfinite(fr)&np.isfinite(br)
 if strict:assert valid.all(),('Root outside retained actual body',np.c_[xy[~valid,0]/F+627,628-xy[~valid,1]/F][:8])
 return fr,br,valid
# Five independent full-face rail coordinates per source station. Each row is
# inside/free or contact face -> scoop -> crest -> gray outside -> outside edge.
# They are not fixed-width offsets of a centreline or masks for isolated lips.
SPECS=[
{'id':'upper-C-complete-body','rows':[
[[137,1027,4.2],[145,1025,4.5],[153,1022,4.9],[162,1020,4.8],[170,1016,4.1]],
[[146,1010,3.7],[148,1006,4.0],[160,1001,5.1],[170,1004,4.8],[175,1009,4.05]],
[[143,994,3.65],[150,989,4.0],[160,984,5.12],[172,984,4.85],[178,987,4.0]],
[[134,977,3.6],[143,970,3.95],[155,965,5.15],[168,967,4.9],[175,972,4.0]],
[[119,969,3.65],[128,957,3.95],[144,947,5.1],[158,945,4.75],[166,948,3.95]],
[[111,965,3.7],[115,949,3.8],[127,934,4.95],[140,926,4.7],[148,925,3.95]],
[[106,960,3.8],[104,946,3.55],[105,932,4.8],[111,918,4.65],[116,915,4.05]],
[[101,960,3.8],[95,951,3.5],[88,942,4.65],[87,929,4.7],[93,923,4.1]],
[[100,964,3.9],[92,960,3.55],[83,953,4.5],[80,945,4.6],[81,939,4.1]],
[[100,968,4.15],[92,967,3.8],[85,963,4.35],[79,955,4.55],[75,948,4.2]],
[[103,966,4.55],[99,971,4.35],[92,972,4.35],[84,967,4.3],[78,961,4.1]],
[[104,961,4.8],[104,966,4.75],[100,970,4.6],[93,972,4.35],[87,970,4.05]],
[[102,958,4.6],[104,960,4.8],[103,964,4.7],[101,966,4.35],[98,965,4.15]]], 'terminal':[102,960,4.55],'root_match_rows':[0,1], 'gap_mm':[.40,.52,.62,.54,.38], 'cut_px':[[78,936],[90,921],[110,913],[150,913],[185,940],[187,985],[175,1009],[170,1004],[160,1001],[148,1006],[146,1010],[130,1020],[110,1005],[95,982],[80,978],[75,965],[73,948]],'source_note':'Main C gray outer sweep~75-106/940-975, separate rear leaf58-76/933-961 retained/posed behind. Upper inside gray lobe retained to969 instead of internal bright crest as cut.'},
{'id':'mid-left-C-complete-body','rows':[
[[133,1043,4.0],[127,1043,4.6],[121,1045,4.8],[115,1047,4.3],[109,1049,4.0]],
[[110,1034,3.65],[103,1025,3.95],[96,1014,4.7],[89,1009,4.35],[83,1010,3.7]],
[[98,1007,3.6],[88,1001,3.85],[76,992,4.7],[65,985,4.35],[58,977,3.7]],
[[78,1010,3.6],[68,1003,3.8],[56,996,4.55],[48,989,4.2],[42,986,3.6]],
[[64,1015,3.7],[54,1012,3.85],[46,1005,4.4],[40,999,4.1],[38,996,3.55]],
[[62,1019,3.9],[55,1020,3.95],[48,1018,4.25],[42,1013,4.1],[38,1006,3.6]],
[[64,1015,4.25],[62,1021,4.35],[57,1024,4.25],[50,1023,3.95],[45,1018,3.65]],
[[63,1011,4.2],[65,1014,4.4],[63,1019,4.3],[60,1021,4.0],[57,1018,3.7]]], 'terminal':[62,1014,4.12],'root_match_rows':[0], 'gap_mm':[.36,.48,.56,.48,.34], 'cut_px':[[32,969],[80,965],[104,982],[119,1008],[128,1028],[110,1034],[103,1025],[96,1014],[89,1009],[83,1010],[70,1029],[45,1034],[30,1010]],'source_note':'Whole mid-left folded C body/gray neck/returned end, not a detached knuckle or a groove in cap.'},
{'id':'lower-outside-folded-body','rows':[
[[118,1044,4.0],[111,1041,4.3],[104,1039,4.75],[98,1038,4.5],[92,1039,4.0]],
[[110,1053,3.8],[100,1052,4.05],[89,1054,4.7],[78,1057,4.4],[68,1060,3.8]],
[[86,1053,3.75],[81,1055,3.8],[74,1059,4.55],[66,1063,4.35],[61,1068,3.75]],
[[79,1065,3.65],[76,1072,3.8],[70,1078,4.4],[62,1081,4.2],[57,1082,3.7]],
[[83,1081,3.75],[78,1084,3.65],[70,1087,4.25],[64,1087,4.25],[59,1085,3.75]],
[[88,1089,3.9],[85,1092,3.9],[79,1097,4.3],[73,1098,4.15],[68,1095,3.7]],
[[97,1094,4.1],[95,1099,4.15],[89,1104,4.3],[81,1102,4.0],[74,1099,3.7]],
[[102,1097,4.3],[100,1102,4.35],[96,1105,4.2],[90,1104,3.95],[85,1101,3.7]]], 'terminal':[98,1101,4.1],'root_match_rows':[0], 'gap_mm':[.34,.46,.56,.48,.34],'cut_px':None,'source_note':'Own complete broad outside gray folded blade behind inner lower involute, not one blank shared cap. Separation/hidden root inference explicit.'},
{'id':'lower-nested-C-complete-body','rows':[
[[145,1054,4.0],[139,1051,4.35],[132,1050,4.8],[125,1050,4.5],[119,1053,4.0]],
[[145,1060,3.7],[137,1058,4.0],[126,1058,4.9],[116,1060,4.6],[107,1063,3.9]],
[[140,1078,3.65],[126,1072,3.85],[111,1068,4.85],[100,1069,4.5],[94,1073,3.9]],
[[131,1080,3.6],[117,1078,3.8],[107,1078,4.7],[99,1083,4.45],[94,1088,3.95]],
[[128,1089,3.75],[115,1085,3.75],[107,1088,4.55],[101,1095,4.4],[98,1100,3.95]],
[[124,1094,4.1],[116,1090,3.9],[111,1094,4.45],[107,1102,4.4],[103,1107,4.0]],
[[122,1089,4.55],[122,1094,4.55],[118,1100,4.5],[111,1106,4.3],[107,1107,3.95]],
[[117,1086,4.55],[122,1089,4.8],[123,1095,4.65],[119,1100,4.35],[113,1099,4.0]]], 'terminal':[118,1088,4.55],'root_match_rows':[0], 'gap_mm':[.36,.48,.58,.48,.34],'cut_px':[[55,1049],[82,1044],[114,1049],[133,1053],[143,1058],[143,1072],[134,1089],[121,1105],[104,1112],[83,1111],[62,1096],[53,1079]],'source_note':'Whole inner gray C sweep from mother to compact return, distinct in depth from outside folded blade; no claim exact hidden organ segmentation.'}
]
# Actual native cut profiles anchor full closed roots. Geometry beyond these
# is newly authored; cutplanes are ownership interfaces, not natural terminals.
for spec,root,tip,line in zip(SPECS,[[155,1014],[111,1035],[103,1053],[133,1064]],[[100,950],[54,1000],[75,1082],[118,1092]],[[138,1016,174,1011],[95,1043,124,1027],[90,1044,118,1061],[126,1054,143,1072]]):
 spec['actual_root_plane_source_center']=root;spec['removed_side_source_witness']=tip;spec['actual_root_plane_source_line']=line
# Broaden only replacement ownership of wrong old cap material; no new visible
# outline is generated from these operation polygons.
SPECS[0]['cut_px']=[[74,943],[85,931],[110,916],[151,911],[188,938],[188,995],[180,1028],[127,1042],[105,1005],[80,978],[72,965]]
SPECS[1]['cut_px']=[[28,968],[82,963],[108,980],[133,1010],[138,1048],[104,1054],[69,1035],[39,1033],[27,1013]]
SPECS[2]['cut_px']=[[53,1041],[116,1034],[139,1050],[143,1090],[115,1114],[82,1113],[52,1094]]
SPECS[3]['cut_px']=[[83,1044],[143,1040],[153,1058],[151,1094],[128,1114],[95,1115],[76,1096]]
# Fresh source whole-body correction: old inner gray face locator was not
# the mid-left free terminal. Its whole C descends to x49-53/y1020-1027.
SPECS[1]['rows']=[
[[109,1055,3.75],[115,1054,4.05],[121,1053,4.75],[127,1052,4.35],[133,1051,3.85]],
[[85,1049,3.70],[92,1047,3.95],[100,1044,4.75],[108,1043,4.40],[114,1039,3.80]],
[[86,1027,3.70],[94,1030,3.95],[100,1032,4.80],[105,1034,4.45],[110,1036,3.80]],
[[85,1016,3.65],[92,1018,3.95],[99,1020,4.85],[105,1020,4.45],[110,1020,3.80]],
[[89,1013,3.60],[90,1010,3.90],[90,1004,4.85],[90,999,4.45],[89,994,3.75]],
[[74,1005,3.65],[74,1002,3.90],[74,995,4.80],[74,990,4.40],[73,986,3.75]],
[[60,1008,3.70],[59,1004,3.90],[56,996,4.75],[54,991,4.40],[52,989,3.80]],
[[51,1012,3.75],[49,1010,3.95],[43,1004,4.65],[38,1001,4.30],[35,1000,3.85]],
[[51,1015,3.85],[49,1016,3.95],[43,1017,4.60],[38,1018,4.25],[35,1019,3.90]],
[[54,1019,4.10],[52,1020,4.10],[48,1023,4.55],[44,1025,4.25],[41,1025,3.95]],
[[54,1018,4.45],[54,1021,4.55],[51,1024,4.60],[47,1027,4.30],[44,1027,4.00]],
[[53,1015,4.60],[55,1018,4.75],[54,1021,4.65],[51,1023,4.30],[48,1023,4.05]]]
SPECS[1]['actual_root_plane_source_center']=[111,1045]
SPECS[1]['actual_root_plane_source_line']=[106,1056,116,1034]
SPECS[1]['source_note']='Fresh complete C free terminal around49-53/1020-1027, not old inner-face62/1014 locator. Broad bent shoulder passes100/1032,100/1020,74/995. Rear top companion is distinct/occluded; unknown back authored.'
# Source lower gray turning body is occupied carved face, not an automatic
# background hole between isolated bright fold traces. Broaden this full face
# beneath foreground nested return; the inferred shared contact is declared.
for row in SPECS[2]['rows'][2:6]:
 row[0][0]+=14;row[1][0]+=7
SPECS[2]['source_note']+=' Full inner gray face extended source82-102/1065-1100 beneath overlapping foreground nested C; bright fold was not a free boundary. Shared hidden overlap and XYZ authored.'
# Complete shared lower gray body: internal bright C faces are not separate
# free cutouts. This full broad nine-rail chart is new sculpture, no raw H.
LOWER_FULL={'id':'lower-whole-shared-return-body','direct_sections':True,'root_native':False,'blend_actual_root':True,'root_match_rows':[0],
'gap_mm':[.36,.43,.54,.66,.77,.68,.58,.46,.36],
'actual_root_plane_source_center':[110,1055], 'actual_root_plane_source_line':[55,1055,160,1055],'removed_side_source_witness':[95,1090],
'cut_px':[[52,1052],[80,1044],[115,1044],[134,1058],[132,1078],[145,1083],[145,1106],[116,1113],[110,1113],[81,1112],[53,1094]],
'rows':[
[[70,1047,3.8],[80,1047,4.3],[91,1047,4.7],[102,1047,4.6],[113,1047,4.8],[124,1047,5.0],[135,1047,4.8],[145,1047,4.4],[155,1047,3.9]],
[[61,1057,3.8],[66,1057,4.3],[74,1057,4.75],[83,1057,4.3],[94,1057,3.85],[108,1057,4.75],[122,1057,4.85],[134,1057,4.3],[145,1057,3.8]],
[[55,1068,3.85],[61,1068,4.4],[69,1068,4.8],[79,1068,4.2],[90,1068,3.85],[102,1068,4.7],[115,1068,4.85],[127,1068,4.1],[138,1068,3.8]],
[[55,1078,3.9],[61,1078,4.35],[70,1078,4.65],[80,1078,4.0],[91,1078,3.9],[101,1078,4.5],[111,1078,4.3],[134,1078,3.8],[145,1078,3.85]],
[[56,1085,3.95],[62,1085,4.3],[71,1085,4.4],[80,1085,3.95],[90,1085,4.05],[100,1085,4.7],[109,1085,4.85],[118,1085,4.3],[125,1085,3.9]],
[[61,1095,4.0],[67,1095,4.25],[75,1095,4.4],[84,1095,4.0],[93,1095,4.05],[102,1095,4.5],[110,1095,4.7],[117,1095,4.2],[121,1095,3.95]],
[[72,1104,4.0],[77,1104,4.2],[83,1104,4.4],[89,1104,4.35],[95,1104,4.4],[101,1104,4.45],[106,1104,4.3],[111,1104,4.1],[114,1104,3.95]],
[[89,1108,4.1],[91,1108,4.25],[93,1108,4.4],[95,1108,4.5],[98,1108,4.5],[100,1108,4.4],[102,1108,4.3],[104,1108,4.2],[106,1108,4.1]],
[[91,1109,4.2],[92.5,1109,4.3],[94,1109,4.4],[95.5,1109,4.45],[97,1109,4.5],[98.5,1109,4.45],[100,1109,4.4],[101.5,1109,4.3],[103,1109,4.2]]],
'source_note':'Full connected lower visible gray/carved body, not two isolated C masks. Outer black edge source55/1080→74/1105→91-103/1109, right boundary125/1085→121/1095→114/1104 source-visible; upper/right shoulder joins common mother/fan, reaches145/1078 at source-visible neighbor contact; old oversized inner cap removal ownership extends beyond new sculptural boundary into source-black area, not removal by component count. Two broad changing banks and shared gray descending faces authored with full independent reverse thickness; source-hidden turning topology and all Z inferred. Source boundary illumination is used only for XY ownership, no brightness→Z.'}
SPECS=[SPECS[0],SPECS[1],LOWER_FULL]
# New complete source-rail face and lower involution proposal, not tipcaps.
# Retain actual authored sourceXYrails of full upper/middleface instead of
# replacing them with perpendicular offsets of one centralcrest.
for spec in SPECS[:2]:
 spec['direct_sections']=True;raw=np.array(spec['rows'],float);old_u=np.array([-1,-.55,0,.55,1]);new_u=np.linspace(-1,1,9);rows=[]
 for k,row in enumerate(raw):
  t=k/(len(raw)-1);r=PchipInterpolator(old_u,row,axis=0)(new_u);edge=np.interp(new_u,[-1,1],[row[0,2],row[-1,2]])
  centers=[-.58+.09*np.sin(np.pi*t),-.02+.12*t,.55-.13*np.sin(np.pi*t)];width=[.22,.26,.20];amps=[.23,.31,.19]if spec['id'].startswith('upper')else[.19,.26,.22]
  bank=sum(a*np.exp(-((new_u-c)/w)**2)for a,c,w in zip(amps,centers,width))
  r[:,2]=.52*r[:,2]+.48*(edge+.12*(1-new_u*new_u))+bank*(.55+.45*np.sin(np.pi*t));rows.append(r.tolist())
 spec['rows']=rows;spec['gap_mm']=[.36,.42,.48,.54,.60,.54,.48,.42,.36];spec['source_note']+=' CL21 direct completeXYrails and independentlychanging threebank transverseheights. Sourcehiddenback/Z moderninference, no imposedcommonCwidth/quietcanoe.'
# Entire final growth continues around the lower common fan into its returned
# source endpoint; not a lastvertex hook on the closed20pouch. New whole faces.
LOWER_FULL['rows']=LOWER_FULL['rows'][:7]+[
[[84,1107,4.05],[88,1107,4.25],[92,1108,4.50],[96,1108,4.48],[100,1108,4.55],[104,1108,4.70],[109,1107,4.58],[114,1106,4.30],[118,1104,4.08]],
[[97,1106,4.10],[100,1106,4.35],[104,1107,4.60],[108,1107,4.55],[112,1106,4.65],[116,1104,4.88],[120,1102,4.73],[124,1099,4.40],[126,1097,4.15]],
[[105,1101,4.18],[108,1102,4.40],[111,1103,4.65],[114,1103,4.70],[117,1102,4.85],[120,1100,5.05],[123,1097,4.90],[125,1094,4.58],[127,1092,4.30]],
[[112,1094,4.30],[114,1095,4.50],[116,1096,4.78],[118,1096,4.95],[120,1094,5.10],[122,1092,5.08],[124,1090,4.88],[125,1088,4.60],[126,1087,4.38]],
[[115,1089,4.55],[116,1090,4.68],[117,1091,4.85],[118,1091,5.02],[119,1090,5.12],[120,1089,5.05],[121,1088,4.90],[122,1087,4.72],[123,1087,4.60]],
[[117,1087,4.75],[117.7,1087.7,4.82],[118.5,1088.3,4.95],[119.2,1088.4,5.02],[120,1088.2,5.05],[120.7,1087.8,5.00],[121.4,1087.2,4.94],[122,1087,4.86],[122.5,1087.1,4.80]]]
LOWER_FULL['source_note']+=' CL21 complete lowergrowth continues via new9rail XYZsections through lower commonfan and upperturnedend near118/1088; volume/medium changes needfreshactualsource review, notexacthiddenanatomyclaim.'

def plane_data(spec):
 x,y=spec['actual_root_plane_source_center'];root=np.array([(x-627)*F,(628-y)*F,0.]);a,b,c,d=spec['actual_root_plane_source_line'];along=np.array([(c-a)*F,-(d-b)*F,0.]);normal=np.array([-along[1],along[0],0.]);normal/=np.linalg.norm(normal);tip=np.array([(spec['removed_side_source_witness'][0]-627)*F,(628-spec['removed_side_source_witness'][1])*F,0.]);normal*=1 if (tip-root)@normal>0 else-1;return root,normal,along/np.linalg.norm(along)
def exact_root_ring(spec,template,offset):
 root,normal,along=plane_data(spec);section=posed.section(plane_origin=root+offset*normal,plane_normal=normal);assert section is not None,spec['id'];loops=section.discrete;loop=min(loops,key=lambda a:np.linalg.norm(a.mean(0)[:2]-root[:2]));loop=loop[:-1]if np.linalg.norm(loop[0]-loop[-1])<1e-8 else loop;loop=np.vstack([loop,loop[0]]);arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(loop,axis=0),axis=1))];arc/=arc[-1];a0=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([template,template[0]]),axis=0),axis=1))];fractions=a0[:-1]/a0[-1];best=None
 for direction in[1,-1]:
  for phase in np.linspace(0,1,256,endpoint=False):
   u=(phase+direction*fractions)%1;pts=np.stack([np.interp(u,arc,loop[:,j])for j in range(3)],axis=1);cost=np.mean(np.sum(((pts-pts.mean(0))-(template-template.mean(0)))**2,axis=1))
   if best is None or cost<best[0]:best=(cost,pts)
 return best[1]
def mesh_chart(spec):
 rows=np.asarray(spec['rows'],float);raw=rows.copy()
 if not spec.get("direct_sections",False):
  cc=rows[:,2,:2];tangent=np.gradient(cc,axis=0);nn=np.c_[-tangent[:,1],tangent[:,0]];nn/=np.linalg.norm(nn,axis=1)[:,None];nn*=np.sign((nn[0]*(rows[0,-1,:2]-cc[0])).sum());widths=np.abs(np.sum((rows[:,:,:2]-cc[:,None,:])*nn[:,None,:],axis=2));widths[:,0]=np.maximum(widths[:,0],2.2);widths[:,-1]=np.maximum(widths[:,-1],2.2);profile=np.array([-1,-.55,0,.55,1]);left=widths[:,0];right=widths[:,-1];offset=np.where(profile[None,:]<0,left[:,None]*profile[None,:],right[:,None]*profile[None,:]);rows[1:,:,:2]=cc[1:,None,:]+offset[1:,:,None]*nn[1:,None,:];spec['whole_transverse_chart']='Authored source-inspired crest path and unequal widths; continuous consistent transverse orientation, asymmetric five-height face, no source exactoutline claim'
 xy=np.c_[(rows[0,:,0]-627)*F,(628-rows[0,:,1])*F];gaps=np.tile(np.array(spec['gap_mm']), (len(rows),1))
 if spec.get('root_native',True):
  fz,bz,_=interval(xy);rows[0,:,2]=fz;gaps[0]=fz-bz
 if spec['id']=='upper-C-complete-body':
  gaps[5:9]+=np.interp(np.linspace(-1,1,gaps.shape[1]),[-1,-.55,0,.55,1],[.12,.30,.38,.34,.16])
 for k in spec['root_match_rows'][1:]:
  xy=np.c_[(rows[k,:,0]-627)*F,(628-rows[k,:,1])*F];ff,bb,valid=interval(xy,False)
  if valid.all():rows[k,:,2]=ff;gaps[k]=ff-bb
  else:spec['root_row_match_limit']='Only first whole root row exactly matched; row1 is own anatomical transition because proposed XY extends outside retainedbody.'
 center=rows[:,len(rows[0])//2,:2];ts=np.r_[0,np.cumsum(np.linalg.norm(np.diff(center,axis=0),axis=1))];ts/=ts[-1];tt=np.linspace(0,1,max(140,int(ts[-1]*160)));uv=np.linspace(-1,1,45);ss=np.array([-1,-.55,0,.55,1]) if len(rows[0])==5 else np.linspace(-1,1,len(rows[0]));grid=CubicSpline(ts,rows,axis=0,bc_type="natural")(tt);gapgrid=CubicSpline(ts,gaps,axis=0,bc_type="natural")(tt);rings=[]
 for i,(row,gap)in enumerate(zip(grid,gapgrid)):
  row=row.copy();row[:,:2]=np.c_[(row[:,0]-627)*F,(628-row[:,1])*F];fr=CubicSpline(ss,row,axis=0,bc_type="natural")(uv);ga=CubicSpline(ss,gap,axis=0,bc_type="natural")(uv);back=fr.copy();back[:,2]-=ga
  root,normal,along=plane_data(spec);dist=(np.c_[fr[:,:2],np.zeros(len(fr))]-root)@normal;wt=1-q((dist+.15)/.65);use=wt>0
  if use.any() and spec.get('blend_actual_root',spec.get('root_native',True)):
   oldfr,oldbr,valid=interval(fr[use,:2],False);ii=np.flatnonzero(use)[valid];ww=wt[ii];fr[ii,2]=(1-ww)*fr[ii,2]+ww*(oldfr[valid]+.012);back[ii,2]=(1-ww)*back[ii,2]+ww*(oldbr[valid]-.012);ga[ii]=fr[ii,2]-back[ii,2]
  # Rounded free boundary is retracted into proposed full body extent.
  # .08mm is authored contour construction, not wall/print tolerance.
  for side,sval in[(0,-1),(-1,1)]:
   out=row[side,:2]-row[len(row)//2,:2];out/=np.linalg.norm(out);edgeweight=q((abs(uv)-.77)/.23);which=uv<0 if side==0 else uv>=0;fr[which,:2]-=.08*edgeweight[which,None]*out;back[which,:2]-=.08*edgeweight[which,None]*out
  ring=list(fr)
  right=row[-1,:2]-row[len(row)//2,:2];right/=np.linalg.norm(right);center0=(fr[-1]+back[-1])*.5
  for angle in np.linspace(0,np.pi,13)[1:-1]:ring.append(np.r_[center0[:2]+.08*np.sin(angle)*right,center0[2]+ga[-1]*.5*np.cos(angle)])
  ring.extend(back[::-1]);left=row[0,:2]-row[len(row)//2,:2];left/=np.linalg.norm(left);center0=(fr[0]+back[0])*.5
  for angle in np.linspace(np.pi,0,13)[1:-1]:ring.append(np.r_[center0[:2]+.08*np.sin(angle)*left,center0[2]+ga[0]*.5*np.cos(angle)])
  rings.append(np.array(ring))
 # Full end section continues along its actual own tangent while narrowing;
 # the closure does not pinch back toward an interior source face locator.
 last=rings[-1];cc=last.mean(0);axis=cc-rings[-2].mean(0);axis/=np.linalg.norm(axis);length=.16;terminal=cc+length*axis
 for scale in[.75,.42,.16]:rings.append(cc+length*np.sqrt(1-scale*scale)*axis+scale*(last-cc))
 spec['terminal_closure']='Whole section tangent continuation .16mm while narrowing; former source point was interior locator, not cap pole.'
 spec['actual_closed_root_profile']='Own full section inside retained shoulder; local actual front/reverse contact blend over signed distance -.15 to +.50mm, not whole cross-section correspondence.'
 np.savez_compressed(O/(spec['id']+'-root-profile.npz'),first_root_ring=rings[0])
 n=len(rings[0]);vv=np.concatenate(rings);ff=[]
 for j in range(len(rings)-1):
  for k in range(n):a=j*n+k;b=j*n+(k+1)%n;c=(j+1)*n+k;d=(j+1)*n+(k+1)%n;ff.extend([[a,b,d],[a,d,c]])
 rootpole=vv[:n].mean(0);a=len(vv);b=a+1;vv=np.vstack([vv,rootpole,terminal])
 for k in range(n):ff.append([a,(k+1)%n,k]);ff.append([b,(len(rings)-1)*n+k,(len(rings)-1)*n+(k+1)%n])
 m=tm.Trimesh(vv,np.array(ff),process=False);m.fix_normals(multibody=False)
 if m.volume<0:m.invert()
 np.savez_compressed(O/(spec['id']+'-raw-exact.npz'),vertices=m.vertices,faces=m.faces,front_rows_source_XY_artist_Z=rows,raw_authored_rows=raw,reverse_gap_rows=gaps);spec['actual_root_front_Z']=rows[0,:,2].tolist();spec['actual_root_reverse_Z']=(rows[0,:,2]-gaps[0]).tolist();spec['raw_inventory']={'closed':bool(m.is_watertight),'winding':bool(m.is_winding_consistent),'volume':float(m.volume),'faces':len(m.faces)};return m
INNER={'id':'upper-inner-returned-fan-body','root_native':False,'root_match_rows':[0], 'gap_mm':[.40,.48,.60,.50,.38],
'actual_root_plane_source_center':[155,978], 'removed_side_source_witness':[118,962], 'actual_root_plane_source_line':[145,982,168,978],
'rows':[
[[145,985,3.90],[150,981,4.15],[157,977,4.60],[164,979,4.55],[168,983,4.05]],
[[136,977,3.65],[141,971,3.80],[149,964,4.70],[156,963,4.80],[160,968,4.00]],
[[123,970,3.65],[128,964,3.80],[137,957,4.65],[144,956,4.80],[148,961,4.00]],
[[113,967,3.75],[117,962,3.85],[125,956,4.55],[132,954,4.75],[136,958,4.00]],
[[109,965,4.00],[111,961,4.05],[116,958,4.60],[122,957,4.65],[126,960,4.10]],
[[111,970,4.25],[109,967,4.40],[111,963,4.65],[116,960,4.60],[120,962,4.15]],
[[116,972,4.25],[113,971,4.40],[112,968,4.70],[114,965,4.60],[118,965,4.10]]],
'source_note':'Source-visible full inner gray returned fan~109-149/954-977; independent broad face joins beneath mainC shoulder. Hidden segmentation/count/XYZ authored, no source proof. No cutter: its old territory is already owned by mainC replacement.'}
parts=[mesh_chart(s)for s in SPECS];print('charts constructed',flush=True)
def manifold(m):return mm.Manifold(mm.Mesh64(vert_properties=np.array(m.vertices,dtype='f8'),tri_verts=np.array(m.faces,dtype='u8')))
def fromman(m):
 a=m.to_mesh64();return tm.Trimesh(a.vert_properties[:,:3],a.tri_verts,process=False)
base=manifold(posed);status={'input':str(base.status()),'parts':[]};assert str(base.status())=='Error.NoError',str(base.status())
cutpolys=[]
for spec in SPECS:
 poly=shapely.Polygon(spec['cut_px']);root,normal,along=plane_data(spec);rpx=np.array([root[0]/F+627,628-root[1]/F]);apx=np.array([along[0],-along[1]]);line=shapely.LineString([rpx-10000*apx,rpx+10000*apx]);pieces=shapely.get_parts(split(shapely.box(-100,-100,1400,1400),line));assert len(pieces)==2,('cutplane did not split reference box',spec['id']);half=next(p for p in pieces if p.covers(shapely.Point(spec['removed_side_source_witness'])));npx=np.array([normal[0],-normal[1]]);assert not half.covers(shapely.Point(rpx-5*npx)),('retained side erroneously cut',spec['id']);cutpolys.append(poly.intersection(half));spec['verified_cutplane_halves']=True
cuts=shapely.union_all(cutpolys)
for j,p in enumerate(shapely.get_parts(cuts)):
 p=shapely.transform(p,lambda xy:np.c_[(xy[:,0]-627)*F,(628-xy[:,1])*F]);cutter=tm.creation.extrude_polygon(p,12.,engine='triangle');cutter.vertices[:,2]-=2;np.savez_compressed(O/f'replacement-ownership-cutter-{j}.npz',vertices=cutter.vertices,faces=cutter.faces);base=base-manifold(cutter)
np.savez_compressed(O/'retained-mother-after-ownership-removal.npz',vertices=fromman(base).vertices,faces=fromman(base).faces)
for spec,p in zip(SPECS,parts):
 pm=manifold(p);status['parts'].append({'id':spec['id'],'input_manifold_status':str(pm.status())});assert str(pm.status())=='Error.NoError',(spec['id'],str(pm.status()));base=base+pm;print('union',spec['id'],base.num_tri(),flush=True)
inner=mesh_chart(INNER);ip=manifold(inner);assert str(ip.status())=='Error.NoError';base=base+ip;SPECS.append(INNER)
new=fromman(base);np.savez_compressed(O/'body-exact-solid.npz',vertices=new.vertices,faces=new.faces);new.export(O/'CL-whole-ends-v21.stl');shutil.copy2(__file__,O/'generator.py');v32=new.vertices.astype('f4').astype('f8');t=v32[new.faces];area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
meta={'role':'AUTHOR CL21 complete end replacement; no selfapproval','input':{'path':str(P),'sha256':hashlib.sha256(P.read_bytes()).hexdigest()},'source':{'path':str(SOURCE),'sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'numeric_Z':None},'specifications':SPECS,'method':'Retained exact CL19 mother/fan geometry outside explicit ownership cutters; separate retained rear leaf whole pose−.75mm in source-defined region. Five new full unequal multi-rail XYZ closed bodies with independently varying broad transverse faces/gray shoulder/neck/scoop/compact return, actual first root profile matched to retained native front/nextreverse. Rounded boundary retracted inside proposed full contour. Old wrongcap material removed by ownership boolean, not supplemented by engravedgrooves/ball/tube/filler; Mesh64 kernel cut/union archived with raw preboolean bodies and statuses. Source gray overlap ownership is author interpretation, not hidden segmentation proof.','manifold_status':status,'final_manifold_status':str(base.status()),'inventory':{'vertices':len(new.vertices),'faces':len(new.faces),'closed':bool(new.is_watertight),'winding':bool(new.is_winding_consistent),'volume_mm3':float(new.volume),'native_zeroarea_faces':int((new.area_faces==0).sum()),'float32_zeroarea_faces':int((area==0).sum()),'components':len(new.split(only_watertight=False))},'limits':['No author art/engineering pass','All new outline/Z/back/ownership/interface proposals require independent whole actual review','Mesh64 boolean changes topology, removes owned old capterritory and merges newvolumes; not byte-identicalwhole19claim or numericalrepair certificate','No globalselfintersection/normalwall/toolpath/physical/print/master/publication approval']};(O/'study.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps(meta['inventory'],indent=2),flush=True)
