"""AUTHOR new inferred feeding-end continuation of the complete LU34 body.

No new tube, leaf, pad or filler: the existing spine keeps its whole changing
section and proceeds beneath the independently present lower leaf.
"""
from pathlib import Path
import json,hashlib
import numpy as np,trimesh as tm
from scipy.interpolate import LinearNDInterpolator
from paths import ROOT
from critic_mesh_renderer import render
from render_utils import plt,camera
O=ROOT/'build/botanical-LU-feeding-pose-v35-2026-11-23';O.mkdir(exist_ok=True)
P=ROOT/'quality/author-LU-side-embedding-v34-2026-11-23/frozen-build/body-exact-solid.npz'
S=ROOT/'build/botanical-whole-context-v7-2026-11-23/surroundings-open-exact.npz'
F=.0944206008583691;d=np.load(P);v=d['vertices'].copy();ff=d['faces'];px=np.c_[v[:,0]/F+627,628-v[:,1]/F]
t=np.clip((px[:,1]-605)/(631.69461809-605),0,1);w=t*t*t*(10+t*(-15+6*t))
# Numerical poses are author inference, not known source underside. A source
# occlusion seam is not treated as a visible physical endpoint.
shift=np.c_[w*1.0*F,-w*7.5*F,-w*.10];v+=shift
np.savez_compressed(O/'body-exact-solid.npz',vertices=v,faces=ff,front_face_mask=d['front_face_mask'])
np.savez_compressed(O/'feeding-pose-operation.npz',source_xy_before=px,source_y_weight=w,native_delta_xyz=shift)
m=tm.Trimesh(v,ff,process=False);old=tm.Trimesh(d['vertices'],ff,process=False);m.export(O/'LU-feeding-pose-v35.stl')
sur=np.load(S);sm=tm.Trimesh(sur['vertices'],np.vstack([sur['faces'],sur['faces'][:,::-1]]),process=False)
# Whole source-owned next fan/C remains untouched in the surroundings; a
# diagnostic crop exposes no invented new standalone narrow upper blade.
lo=np.array([(100-627)*F,(628-704)*F]);hi=np.array([(212-627)*F,(628-588)*F])
roi=(sur['vertices'][sur['faces'],0].max(1)>=lo[0])&(sur['vertices'][sur['faces'],0].min(1)<=hi[0])&(sur['vertices'][sur['faces'],1].max(1)>=lo[1])&(sur['vertices'][sur['faces'],1].min(1)<=hi[1])
rm=tm.Trimesh(sur['vertices'],np.vstack([sur['faces'][roi],sur['faces'][roi,::-1]]),process=False)
fig,axs=plt.subplots(3,2,figsize=(12,16),dpi=150)
for row,(title,e,a,l)in enumerate([('front',90,-90,None),('oblique',23,-118,None),('opposing low',12,-58,[.94,0,.342])]):
 _,_,_,T=camera(e,a);proj=np.vstack([v,rm.vertices[np.unique(rm.faces)]])@T;limits=(proj[:,:2].min(0)-.5,proj[:,:2].max(0)+.5)
 for ax,body,label in zip(axs[row],[old,m],['original34','new35']):
  render(ax,[(rm,np.array([.6]*3)),(body,np.array([.6]*3))],e,a,limits=limits,width=1100,light_direction=l);ax.set_title(label+' '+title)
fig.suptitle('Complete LU feeding end into unchanged next leaf · UNAPPROVED');fig.tight_layout();fig.savefig(O/'actual-installed-comparison.png');plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(15,10),dpi=150)
for ax,(title,e,a,l)in zip(axs.flat,[('front',90,-90,None),('left',25,-120,None),('right',25,-60,None),('opposite rake',90,-90,[.94,0,.342]),('under',-30,-65,None),('low',5,-90,None)]):
 render(ax,[(m,np.array([.6]*3))],e,a,width=1100,light_direction=l);ax.set_title(title)
fig.suptitle('LU35 complete existing body with inferred feeding-end pose · UNAPPROVED');fig.tight_layout();fig.savefig(O/'whole-actual-views.png');plt.close(fig)
op={'status':'UNAPPROVED new whole feeding-end pose, not an unchanged mesh or inherited art/embedding pass','construction':'SameLU34 vertices/faces except smooth changing XYZ translation of complete existing native body below sourcey605. Quintic weight reaches1 atoldnativeendpoint631.6946; proposedendshift +1sourceX,+7.5sourceY,−.10mmZ. Allfront/reverse/side branches move together; longitudinalsculpture/ridge section not replacedbygeneric tube. No neighbor, floor, leaf, supportmass or separate strap added. Presentnextleaf/Cfield unchanged. Wholeinferredroot nowcontinues towardobservedoccluder insteadendingatoldsourceproposal seam. Numericalposes are inference; sourcehiddenendpointunknown.','inputs':[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in[P,S]],'outside_support_vertices_bitwise_unchanged':bool(np.array_equal(v[w==0],d['vertices'][w==0])),'changed_vertices':int((w>0).sum()),'root_shift_source_px':[1,7.5],'root_shift_z_mm':-.1,'transition_source_y':[605,631.69461809],'source_observed_relationship':'Feeding spine disappears under next broad leaf, not exposedcap. Sourcefoldnotextractedasanindependentbanana/rod.','review_limits':'Art/actualcontact/sourceflow/globalembedding/hiddenback/normalwalls/supportpaths/master/physical stillrequired. Sourcegeometry is deliberately uncut; installedarraysOpenbackgroundnotmaster.','printed':False}
(O/'study.json').write_text(json.dumps(op,indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print('LU35 changed',op['changed_vertices'],flush=True)
