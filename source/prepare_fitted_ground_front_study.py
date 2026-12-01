"""Unapproved uniformly fitted front previews; no native slicing or back design."""
from pathlib import Path
import argparse, hashlib, json, time
import numpy as np
import trimesh as tm
from shapely.geometry import Polygon, Point, box
from shapely import affinity, union_all
from manifold3d import Manifold, CrossSection, FillRule
from solid_frame_ground import build_ground, manifold, triangle_mesh

R=Path(__file__).resolve().parents[1]
FIT=R/'studies/collection-uniform-fit-study-2026-11-25/FIT-STUDIES.json'
BASE=R/'source/designs-current.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(m,p):np.savez_compressed(p,vertices=m.vertices,faces=m.faces)
def section(poly):
    if poly.geom_type=='MultiPolygon':
        loops=[]
        for g in poly.geoms:loops += [np.asarray(g.exterior.coords)[:-1]]+[np.asarray(x.coords)[:-1]for x in g.interiors]
    else:loops=[np.asarray(poly.exterior.coords)[:-1]]+[np.asarray(x.coords)[:-1]for x in poly.interiors]
    return CrossSection(loops,FillRule.NonZero)
def baseline_window(shape,wh,ic):
    w,h=wh;a,b=w/2,h/2
    if shape=='oval':p=affinity.scale(Point(0,0).buffer(1,quad_segs=192),a,b)
    elif shape=='cushion':p=box(-a+7,-b+7,a-7,b-7).buffer(7,quad_segs=24)
    elif shape=='octagon':
        c=5;p=Polygon([(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)])
    elif shape=='arch':
        rise=3.5;rad=(a*a+rise*rise)/(2*rise);yc=b-rad;xs=np.linspace(a,-a,257);ys=yc+np.sqrt(rad*rad-xs*xs)
        p=Polygon([(-a,-b),(a,-b),(a,b-rise)]+list(zip(xs,ys))+[(-a,b-rise)])
    else:p=box(-a,-b,a,b)
    return affinity.translate(p,*ic)
def run(slug,study='fitted-front-study-r01',protected_profile_width=None,exact_aperture_trim=False):
    rec=next(x for x in json.loads(FIT.read_text())['studies']if x['design']==slug)
    cfg=next(x for x in json.loads(BASE.read_text())if slug in x['id'].lower())
    d=R/'studies/frame-renewal'/slug/'r01';out=d/study;out.mkdir(exist_ok=True)
    src=Path(rec['source_path']);assert sha(src)==rec['source_sha256']
    posepath=d/'raw-previews/POSE.json';pose=json.loads(posepath.read_text())
    if src.suffix=='.npz':
        a=np.load(src);m=tm.Trimesh(a['vertices'],a['faces'],process=False);raw_transform_applied=False
    else:m=tm.load(src,force='mesh',process=True);m.apply_transform(pose['transform']);raw_transform_applied=True
    original_bounds=m.bounds.copy();scale=rec['uniform_scale_from120mm_pose'];zshift=.36-m.bounds[0,2]*scale
    m.apply_scale(scale);m.apply_translation((0,0,zshift))
    assert np.allclose(m.extents[:2],rec['outline_dimensions_mm'],atol=1e-8)
    ic=np.array(rec['image_center_xy_mm']);fc=np.array(rec['room_center_xy_mm']);room=np.array(rec['room_dimensions_mm'][:2]);extra=np.array(rec['additional_xy_mask_budget_mm'])
    contract={'status':'FIT_STUDY_SIZE_NOT_USER_SELECTED_NOT_APPROVED','design':slug,'fit_study_sha256':sha(FIT),'source_path':str(src),'source_sha256':sha(src),'source_pose_path':str(posepath),'source_pose_sha256':sha(posepath),'source_120mm_pose':pose,'raw_transform_applied_here':raw_transform_applied,'uniform_scale_from120mm_pose':scale,'uniform_z_translation_mm':float(zshift),'native_carving_min_z_mm':.36,'outline_mm':rec['outline_dimensions_mm'],'image_center_xy_mm':ic.tolist(),'film_room_center_xy_mm':fc.tolist(),'working_room_mm':room.tolist()+[1.2],'working_room_ceiling_z_mm':0,'working_room_floor_z_mm':-1.2,'window':{'source':str(BASE),'source_sha256':sha(BASE),'shape':cfg['shape'],'bounding_dimensions_mm':rec['baseline_window_bbox_mm'],'crop_change':False,'baseline_parameters':'Cushion radius 7; arch rise 3.5; octagon corner 5; oval ellipse, per existing aperture_for definition.'},'source_operations':'Only uniform scale + rigid pose. No source subtraction, deformation, smoothing or low-cavity pruning. Supplemental ground/mat may bury hidden lower boundaries and need fresh actual-mesh sculpture review.','mat_native_z_mm':[0,.36],'ground':{'builder_sha256':sha(R/'source/solid_frame_ground.py'),'pitch_mm':.125,'bed_z_mm':0,'exact_original_exterior_projection':True,'max_backed_decorative_gap_mm2':120},'color_intent':'Gray through .36, black above; native change .44 only after later slicing.','holds':['Size is a necessary-XY-fit candidate, not a final user selection.','No full-back integration or inherited receiver positions.','1.2 mm room preserved, but no reachable film seating/preload or all-angle white-border hiding claim.','Original full baseline window retained; Floral even-mat crop does not transfer.','Fresh historian/sculpture/manufacturing review and actual unsupported-path audit pending.','No native slicing, print, paid action or publication.']}
    if protected_profile_width is not None:
        contract['protected_profile_hypothesis']={'source_120mm_band_width_mm':protected_profile_width,'physical_band_width_mm':protected_profile_width*scale,'method':'Actual main-aperture boundary buffered outward; source-critical lower moulding lies about 1–2 mm outside this boundary. Supplemental ground only uses lowest rear+.15 there. This is a representative hypothesis, not a universal dimension or approval.','native_path_hold':'May restore rim undercut at expense of unsupported upper lips. No supports-off claim.'}
    contract['exact_aperture_ground_trim']=exact_aperture_trim
    (out/'PRE-CONVERSION-CONTRACT.json').write_text(json.dumps(contract,indent=2)+'\n');save(m,out/'Carving-Uniform-Fit.npz');print(slug,'contract frozen',flush=True)
    started=time.monotonic();s=manifold(m);polys=s.project().to_polygons();positive=[];holes=[]
    for xy in polys:
        area=.5*np.sum(xy[:,0]*np.roll(xy[:,1],-1)-xy[:,1]*np.roll(xy[:,0],-1));p=Polygon(xy)
        (positive if area>0 else holes).append(p)
    outer=union_all(positive);assert outer.geom_type=='Polygon';outer=Polygon(outer.exterior.coords)
    central=[p for p in holes if p.covers(Point(*ic))];assert len(central)==1,(slug,'no unique actual open aperture')
    np.savez_compressed(out/'Main-Aperture-Exact-XY.npz',xy=np.asarray(central[0].exterior.coords))
    cut=src.parent/'CUT-FOOTPRINT.npz'
    opening=affinity.scale(Polygon(np.load(cut)['xy']),scale,scale,origin=(0,0))if cut.exists()else central[0]
    maskouter=opening.buffer(.6,join_style=2).union(box(*(fc-room/2-extra),*(fc+room/2+extra))).intersection(outer)
    win=baseline_window(cfg['shape'],np.array(rec['baseline_window_bbox_mm']),ic)
    ring=maskouter.difference(win);mat=section(ring).extrude(.36);save(triangle_mesh(mat),out/'Mat-Only.npz')
    np.savez_compressed(out/'Window-Exact-XY.npz',xy=np.asarray(win.exterior.coords))
    profile=None if protected_profile_width is None else central[0].buffer(protected_profile_width*scale).difference(central[0])
    if profile is not None:
        np.savez_compressed(out/'Protected-Profile-Outer-XY.npz',xy=np.asarray(profile.exterior.coords))
    cutter=triangle_mesh(section(central[0]).extrude(float(m.bounds[1,2]+2)).translate((0,0,-1)))if exact_aperture_trim else None
    ground,ginfo=build_ground(m,0,pitch=.125,aperture_xy=ic,cutters=cutter,protected_profile_xy=profile);save(ground,out/'Solid-Rear-Ground.npz');print(slug,'ground built',len(ground.faces),flush=True)
    g=manifold(ground);combined=s+g+mat;vols=[float(x.volume())for x in combined.decompose()]
    report={'status':'ACTUAL_SOURCE_MAT_GROUND_PREVIEW_PENDING_REVIEW_NO_BACK','design':slug,'contract_sha256':sha(out/'PRE-CONVERSION-CONTRACT.json'),'source_sha256':sha(src),'posed_source_sha256':sha(out/'Carving-Uniform-Fit.npz'),'ground_sha256':sha(out/'Solid-Rear-Ground.npz'),'mat_sha256':sha(out/'Mat-Only.npz'),'ground_report':ginfo,'actual_source_bounds_mm':m.bounds.tolist(),'photo_room_preserved_by_front_min_z_ge0':True,'mat_outside_original_outline_area_mm2':ring.difference(outer).area,'mat_ring_area_mm2':ring.area,'window_bounds_mm':list(win.bounds),'projected_source_over_window_area_mm2':win.difference(central[0]).area,'source_volume_mm3':float(s.volume()),'combined_union_volume_mm3':float(combined.volume()),'combined_signed_shell_summary':{'count':len(vols),'positive':sum(v>1e-9 for v in vols),'negative_cavities':sum(v< -1e-9 for v in vols),'negative_volume_sum_mm3':sum(v for v in vols if v<0),'largest_positive_volumes_mm3':sorted([v for v in vols if v>0],reverse=True)[:12]},'sealed_cavities_filled':False,'seconds':time.monotonic()-started,'review_hold':contract['holds']}
    (out/'BUILD-REPORT.json').write_text(json.dumps(report,indent=2)+'\n');print(slug,'complete',report['seconds'],flush=True)
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('designs',nargs='+');p.add_argument('--study',default='fitted-front-study-r01');p.add_argument('--protected-profile-width',type=float);p.add_argument('--exact-aperture-trim',action='store_true');args=p.parse_args()
    for slug in args.designs:run(slug,args.study,args.protected_profile_width,args.exact_aperture_trim)
