"""Source-stage solid-ground preview. Does not fit a photo or create a print job."""
from pathlib import Path
import argparse,hashlib,json,sys,time
import numpy as np,trimesh as tm
from manifold3d import Manifold
from solid_frame_ground import build_ground,manifold,triangle_mesh
from critic_mesh_renderer import render
from render_utils import plt,camera

def run(slug,carving_path=None):
 root=Path(__file__).resolve().parents[1];d=root/'studies/frame-renewal'/slug/'r01';out=d/'solid-ground-source-r01';out.mkdir(exist_ok=True)
 if (out/'BUILD-REPORT.json').exists():raise ValueError('Immutable trial exists; inspect rather than overwrite')
 rawfiles=list((d/'raw').glob('*.stl'));assert len(rawfiles)==1
 raw=rawfiles[0];pose=json.loads((d/'raw-previews/POSE.json').read_text())
 if carving_path is None:
  m=tm.load(raw,force='mesh',process=True);m.apply_transform(pose['transform'])
 else:
  data=np.load(carving_path);m=tm.Trimesh(data['vertices'],data['faces'],process=False)
 zshift=.36-float(m.bounds[0,2]);m.apply_translation((0,0,zshift))
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 contract={'status':'FROZEN_SOURCE_STAGE_GROUND_PREVIEW_NOT_FITTED_NOT_PRINT_APPROVED','source_stl':str(raw),'source_stl_sha256':sha(raw),'source_pose':pose,'extra_z_translation_mm':zshift,'source_illustrative_height_mm':120,'source_change':'Uniform/rigid pose only; upper sculpture unchanged. No root cutting, smoothing or warp from rejected trials.','bed_z_mm':0,'ground_method':'Existing source underside reached by supplemental solid_frame_ground.py terrain; exact original outer positive projection; central aperture retained; deliberate hidden decorative gap closure.','builder_sha256':sha(root/'source/solid_frame_ground.py'),'critical_limits':['No mat or matchingback engineered. This source-stage120mm pose is not a selected final size.','Solid rear must preserve cups, lower returns and visible continuous rim in actual matched views.','No native path audit or print authorization.']}
 if carving_path is not None:
  contract['input_open_carving_npz']=str(Path(carving_path).resolve())
  contract['input_open_carving_sha256']=sha(Path(carving_path))
  contract['source_change']='Only rigid bed translation of separately frozen source-specific open-centre trial. Raw centre correction has its own contract and review limits; no additional upper sculpture subtraction/smoothing/warp here.'
 (out/'PRE-CONVERSION-CONTRACT.json').write_text(json.dumps(contract,indent=2)+'\n');np.savez_compressed(out/'Original-Posed-Carving.npz',vertices=m.vertices,faces=m.faces)
 start=time.monotonic();g,report=build_ground(m,0.,field_mm=float(np.ceil(max(m.extents[:2])+8)),aperture_xy=(0,0));np.savez_compressed(out/'Supplemental-Ground.npz',vertices=g.vertices,faces=g.faces)
 original=manifold(m);combined=original+manifold(g);v=triangle_mesh(combined);np.savez_compressed(out/'Source-and-Solid-Ground.npz',vertices=v.vertices,faces=v.faces)
 # Source remains mathematically present; new ground can still hide it visually.
 # Keep original carving as its own exact mesh part. Repeated coplanar
 # Boolean subtraction can return negative-volume numerical shells; that
 # signed residue is not physical lost source material or a proof of zero
 # loss. Inspect the additive parts, retain the diagnostic, and audit any
 # eventual native union separately.
 lost=(original-combined).volume()
 comps=combined.decompose();signed=[float(c.volume()) for c in comps]
 report.update(status='MAKER_SOURCE_STAGE_REAR_GROUND_UNAPPROVED_NO_PHOTO_FIT',source_sha256=sha(raw),contract_sha256=sha(out/'PRE-CONVERSION-CONTRACT.json'),ground_sha256=sha(out/'Supplemental-Ground.npz'),combined_sha256=sha(out/'Source-and-Solid-Ground.npz'),union_self_difference_signed_residual_mm3=lost,source_preservation_basis='Original-Posed-Carving is an unchanged independent additive mesh part. Signed Boolean residue is not used as physical lost-volume evidence; native union needs separate audit.',combined_positive_shells=sum(x>1e-9 for x in signed),combined_negative_cavity_shells=sum(x< -1e-9 for x in signed),combined_volume_mm3=combined.volume(),dimensions_mm=v.extents.tolist(),seconds=time.monotonic()-start,print_started=False)
 (out/'BUILD-REPORT.json').write_text(json.dumps(report,indent=2)+'\n')
 fig,axs=plt.subplots(4,2,figsize=(14,20),dpi=130)
 for i,(name,e,a) in enumerate([('front',90,-90),('left',38,-120),('right',38,-60),('bottom-low',15,-90)]):
  coords=m.vertices@camera(e,a)[3];lim=(coords[:,:2].min(0)-2,coords[:,:2].max(0)+2)
  for j,(parts,label) in enumerate([([m],'source only'),([m,g],'bed-reaching ground')]):
   render(axs[i,j],[(mm,np.array([.62]*3)) for mm in parts],e,a,limits=lim,width=850,relief_shadows=False);axs[i,j].set_title(name+' · '+label,fontsize=11)
  print(slug,name,flush=True)
 fig.suptitle(slug.replace('-',' ').title()+' · actual sculpture / solid-rear source study · NOT PRINT READY',fontsize=15);fig.text(.5,.015,'Illustrative120mm source height; no mat/back or final photo-fit. Equal cameras/light/scale. New lower ground may close undercuts; review required.',ha='center',fontsize=9);fig.tight_layout(rect=[0,.03,1,.97]);fig.savefig(out/'BEFORE-AFTER-ACTUAL.png');plt.close(fig)
 print(json.dumps({k:report[k] for k in ['combined_sha256','union_self_difference_signed_residual_mm3','combined_positive_shells','combined_negative_cavity_shells','dimensions_mm','seconds']}),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('design',choices=['segmental-arch','botanical-garland','acanthus-gallery','cushion-cartouche','portrait-oval','landscape-oval','canted-octagon']);p.add_argument('--carving',type=Path);args=p.parse_args();run(args.design,args.carving)
