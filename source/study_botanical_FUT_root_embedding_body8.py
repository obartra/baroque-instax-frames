"""AUTHOR bounded full-root remodelling from BODY5; not an independent approval.

BODY6 nodal interpolation introduced a folded side patch. BODY8 reconstructs all
material branches from the un-crossed BODY5 reference, using a locally affine
vertical shear and a C2 radial blend into BODY7's existing nodal displacement.
This is a new local surface, not a same-surface diagonal change or a map of the
already crossed BODY7 boundary. All numeric depths/hidden anatomy are authored.
"""
from pathlib import Path
import json,hashlib,numpy as np,trimesh as tm
R=Path(__file__).resolve().parents[1];O=R/'build/botanical-FUT-root-embedding-body8-2026-11-23';O.mkdir(exist_ok=True)
P5=R/'build/botanical-FUT-full-gray-return-v5-2026-11-23/body-exact-solid.npz'
P6=R/'build/botanical-FUT-medium-left-pose-v6-2026-11-23/body-exact-solid.npz'
P7=R/'build/botanical-FUT-combined-whole-v7-2026-11-23/body-exact-solid.npz'
PC=R/'quality/author-FUT-whole-gathering-h7-2026-11-23/centre-exact-solid.npz'
F=.0944206008583691
b5=np.load(P5);b6=np.load(P6);b7=np.load(P7);a=b5['vertices'];v=b7['vertices'].copy();f=b7['faces'];assert np.array_equal(b5['faces'],f) and np.array_equal(b6['faces'],f) and np.array_equal(a[:,:2],v[:,:2])
p=np.c_[a[:,0]/F+627,628-a[:,1]/F];centre=np.array([233.76,213.]);rel=(p-centre)*F;radius=np.linalg.norm(rel,axis=1)
# Complete material patch, all front/back/rounded-side branches; no brightness
# mask, no face filter and no change to source XY/silhouette/topology.
inner=2.0*F;outer=6.0*F;fitradius=4.0*F
selected=radius<fitradius;mat=np.c_[np.ones(selected.sum()),rel[selected]];delta7=v[:,2]-a[:,2]
weights=np.exp(-.5*(radius[selected]/(2.5*F))**2)
coef=np.linalg.lstsq(mat*np.sqrt(weights[:,None]),delta7[selected]*np.sqrt(weights),rcond=None)[0]
affine=coef[0]+rel@coef[1:]
s=np.clip((radius-inner)/(outer-inner),0,1);blend=1-s*s*s*(10-15*s+6*s*s)
changed=blend>0;newdelta=delta7.copy();newdelta[changed]=delta7[changed]+blend[changed]*(affine[changed]-delta7[changed]);v[changed,2]=a[changed,2]+newdelta[changed]
assert np.array_equal(v[~changed],b7['vertices'][~changed]);assert np.array_equal(v[:,:2],b7['vertices'][:,:2]);assert np.array_equal(v[radius<=inner,2],a[radius<=inner,2]+affine[radius<=inner])
np.savez_compressed(O/'body-exact-solid.npz',vertices=v,faces=f)
np.savez_compressed(O/'full-root-operation.npz',source_xy=p,reference5_vertices=a,body7_vertices=b7['vertices'],delta7_z=delta7,new_delta_z=newdelta,blend=blend,affine_target_delta=affine,affine_coefficients=coef,changed_vertex_mask=changed,changed_face_mask=np.any(changed[f],axis=1))
# Required exact H7 remains unchanged, as a bound input/context; never rebuild it.
(O/'centre-exact-solid.npz').write_bytes(PC.read_bytes());tm.Trimesh(v,f,process=False).export(O/'FUT-body8.stl')
inputs=[P5,P6,P7,PC];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
D={'role':'AUTHOR unapproved bounded root surface remodelling; no own manufacturing/art pass','method':'Reference BODY5 whole patch, affine vertical shear core, quintic radial blend to unchanged BODY7 nodal displacement. Not a diffeomorphism of crossed BODY7. Analytic reference chart phi=(x,y,z+g(x,y)) has determinant1 wherever g differentiable; retained boundary triangulation is a PL approximation requiring actual embedding checks. No claim analytic det1 alone proves mesh. Same native source XY/faces/all branches; all components retained. No padding/cut/cavityfill/facefilter.','source_patch':{'centre_px':centre.tolist(),'inner_radius_px':2.,'outer_radius_px':6.,'fit_radius_px':4.,'ownership':'inferred hidden lower-left FUT material root behind FUL; source confirms overlap, not hidden depth; domain chosen around exact failed closure faces, not source brightness'},'affine_coefficients_mm':[float(x)for x in coef],'affine_input_coordinates':'world-mm relXY about source233.76,213; [constant,dX,dY]','changed_vertices':int(changed.sum()),'changed_faces':int(np.any(changed[f],axis=1).sum()),'correction_Z_range_mm':[float((v-b7['vertices'])[:,2].min()),float((v-b7['vertices'])[:,2].max())],'outside_bitwise_equal':True,'all_XY_and_faces_unchanged':True,'H7_centre_exact_unchanged':sha(PC),'inputs':[{'path':str(x.relative_to(R)),'sha256':sha(x)}for x in inputs],'outputs':{'body-exact-solid.npz':sha(O/'body-exact-solid.npz'),'FUT-body8.stl':sha(O/'FUT-body8.stl')},'printed':False}
(O/'study.json').write_text(json.dumps(D,indent=2)+'\n');(O/'generator.py').write_bytes(Path(__file__).read_bytes());print(json.dumps(D,indent=2))
