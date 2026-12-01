"""Experimental configured current-source pair wrapper; no approvals or dispatch.

Uses the bound original profile helper and declared thin-open-back adapter directly.
Frame-specific choices live in explicit configuration; qualified only per exercise.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,resource,sys,time
import numpy as np
import trimesh as tm
from shapely import wkt
from shapely.geometry import box as rect,Point
from shapely.affinity import affine_transform
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R/'source'),str(R/'studies/frame-renewal/author-toolkit-r06')]
import pair_geometry as g
from frame_local_tapered_rooted_ramp import make_tapered_ramp
from shapely.geometry import Polygon,LineString
import math
B=lambda p:dict(path=str(Path(p).resolve()),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())

def checked(q):
    p=Path(q['path']);assert B(p)==q,'Changed bound input';return p

def local_gray_plans(k):
    """Opt-in exact low stock only; empty default leaves legacy construction intact."""
    plans=[]
    projection=wkt.loads(k['front_projection_world_wkt'])
    room=rect(*k['room_xy_bounds_mm'])
    rows=k.get('local_gray_descents',[])
    if not isinstance(rows,list):raise ValueError('local_gray_descents must be a list')
    names=set()
    for row in rows:
        if set(row)!={'id','plan_wkt','z0_mm','top_z_mm'}:raise ValueError('Explicit exact local Gray schema required')
        if not isinstance(row['id'],str) or not row['id'] or row['id'] in names:raise ValueError('Unique local Gray id required')
        names.add(row['id'])
        if isinstance(row['z0_mm'],bool) or isinstance(row['top_z_mm'],bool) or row['z0_mm']!=0 or row['top_z_mm']!=.36:raise ValueError('Local Gray stock is exactly bed0 throughTOP.36')
        p=wkt.loads(row['plan_wkt'])
        if p.geom_type!='Polygon' or p.is_empty or not p.is_valid or p.has_z or not np.isfinite(np.asarray(p.bounds)).all() or p.area<=0:raise ValueError('Finite nonempty valid2D whole-owner Polygon required')
        if not np.isfinite(np.asarray(p.exterior.coords)).all() or any(not np.isfinite(np.asarray(r.coords)).all()for r in p.interiors):raise ValueError('Nonfinite local Gray coordinates')
        if not p.difference(projection).is_empty:raise ValueError('Local Gray must stay within declared actual front projection')
        if not p.intersection(room).is_empty:raise ValueError('Local Gray may not meet working photo-room plan')
        plans.append((row,p))
    return plans

def run(config_path):
    config_path=Path(config_path).resolve();D=config_path.parent
    start=time.monotonic();k=json.load(open(config_path));assert B(__file__)==k['producer']
    for q in k['bindings']:checked(q)
    O=Path(k['output_directory']);O.mkdir(exist_ok=False)
    progress=[]
    def mark(s):
        row=dict(stage=s,elapsed_seconds=time.monotonic()-start,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);progress.append(row)
        (O/'PROGRESS.json').write_text(json.dumps(progress,indent=2)+'\n');print(json.dumps(row),flush=True)
    arts={};residuals={}
    def save(name,M):
        a=g.save(O,name,M);arts[name]=a;return a
    def residue(name,M):
        row=dict(empty=bool(M.is_empty()),volume_mm3=float(M.volume()),triangles=int(M.num_tri()))
        if not M.is_empty():row['raw']=g.save(O,'RAW-'+name,M)
        residuals[name]=row;return row
    source=g.mf(g.load(checked(k['source'])));assert str(source.status())=='Error.NoError';mark('source-import')
    P=g.profiles();sites=k['sites'];walls=g.union([g.pose(P['wall'],s)for s in sites]);sockets=g.union([g.pose(P['socket'],s)for s in sites])
    mask=json.load(open(checked(k['planar_mask_contract'])))['exact_proposal']
    matplan=wkt.loads(mask['front_mat_plan_wkt']).union(wkt.loads(mask['photo_room_perimeter_mask_wkt']))
    source_contact=g.ex(wkt.loads(k['source_contact_section_wkt']),0,.3601)
    mat=g.ex(matplan,0,.36)
    ringk=k['quiet_rail_ring'];ring=g.ex(wkt.loads(ringk['ring_plan_wkt']),0,ringk['top_z_mm'])
    # Separate exact mat top from the source-contact underlap. No Black wafer.
    ground=source_contact+mat+ring
    local_plans=local_gray_plans(k)
    for row,plan in local_plans:
        descent=g.ex(plan,row['z0_mm'],row['top_z_mm']-row['z0_mm'])
        if not (descent^sockets).is_empty():raise ValueError('Local Gray intersects full original socket cutter')
        save('Declared-Local-Gray-Descent-'+row['id'],descent)
        ground=ground+descent
    # Opt-in grouped original low-ground completion plus fixed narrow anatomical returns.
    # Earlier producer/configs remain byte-unchanged; every new owner/route is explicit.
    completion=k.get('source_anatomical_ground_completion')
    if completion:
        if completion['z0_mm']!=0 or not math.isfinite(completion['top_z_mm']) or completion['top_z_mm']<=.36:raise ValueError('Explicit bed-rooted finite completion top required')
        early=wkt.loads(completion['whole_source_underface_plan_wkt'])
        if early.is_empty or early.has_z or not np.isfinite(early.bounds).all():raise ValueError('Finite complete low-ground plan required')
        parts=list(early.geoms)if hasattr(early,'geoms')else[early]
        if any(p.geom_type!='Polygon'or not p.is_valid or p.area<=0 for p in parts):raise ValueError('Whole valid positive low-ground components required')
        heel=g.union([g.ex(p,0,completion['top_z_mm'])for p in parts])
        save('Grouped-Whole-Source-Early-Ground-Completion',heel)
        ground=ground+heel
        base_anchor=source+ground
        returns=[];return_rows=[];declared_names=set()
        for row in k.get('anatomical_rooted_returns',[]):
            if not row['id'] or row['id'] in declared_names:raise ValueError('Distinct explicit source-owned return identifiers required')
            declared_names.add(row['id'])
            mesh,rr=make_tapered_ramp(**row['ramp'])
            ramp=g.mf(mesh);save('Anatomical-Return-'+row['id'],ramp)
            # Complete finite end-cap prisms, fixed .08mm along route, not sampled cap points.
            root=np.array(row['ramp']['root_xy']);target=np.array(row['ramp']['target_xy']);L=np.linalg.norm(target-root);u=(target-root)/L;v=np.array([-u[1],u[0]])
            def cap_probe(center,width,z0,height):
                plan=Polygon([center-.04*u-width/2*v,center+.04*u-width/2*v,center+.04*u+width/2*v,center-.04*u+width/2*v])
                return g.ex(plan,z0,height)
            terminal=cap_probe(target-.04*u,row['ramp']['target_width_mm'],row['ramp']['target_top_z_mm']-row['ramp']['target_thickness_mm'],row['ramp']['target_thickness_mm'])
            residue('return-'+row['id']+'-complete-terminal-cap-outside-source',terminal-source)
            if rr['root_bottom_mm']>0:
                anchor=cap_probe(root+.04*u,row['ramp']['width_mm'],rr['root_bottom_mm'],row['ramp']['thickness_mm'])
                residue('return-'+row['id']+'-raised-root-cap-outside-existing-anchor',anchor-base_anchor)
            else:
                if rr['bed_contact_area_mm2']<=0:raise ValueError('No positive bed foot or raised anchor')
            return_rows.append(dict(id=row['id'],owner_family=row['owner_family'],parent=row['parent'],helper_report=rr))
            returns.append(ramp)
        if returns:ground=ground+g.union(returns)
        (O/'GROUPED-ANATOMICAL-RETURN-READBACK.json').write_text(json.dumps(return_rows,indent=2)+'\n')
    stock=ground+walls
    save('Exact-Gray-Mat-And-Perimeter-Mask-Stock',mat)
    save('Exact-Existing-Source-Contact-Descent',source_contact)
    save('Declared-Quiet-Rail-Bed-Contact-Ring',ring)
    guard=g.ex(wkt.loads(ringk['complete_contact_band_plan_wkt']),*ringk['complete_contact_guard_z_and_thickness_mm'])
    residue('whole-finite-quiet-rail-contact-band-missing-from-source',guard-source)
    save('Actual-Complete-Ring-Source-Positive-Contact',ring^source)
    save('Declared-Ground-And-Canonical-Wall-Stock',stock);mark('small-stock-built')
    front0=source+stock;mark('source-stock-union')
    front=front0-sockets;mark('full-original-sockets-cut')
    save('Front-Current-Original-Blind-Sockets-UNAPPROVED',front)
    save('All-Full-Original-Socket-Cutters',sockets)
    # Exact current 3D residues, with no area/volume deletion or tolerance waiver.
    for i,s in enumerate(sites):
        residue(f'socket-{i}-complete-wall-missing',g.pose(P['wall'],s)-front)
        residue(f'socket-{i}-complete-roof-missing',g.pose(P['roof'],s)-front)
        residue(f'socket-{i}-cavity-refill',g.pose(P['socket'],s)^front)
    room=rect(*k['room_xy_bounds_mm']);room3=g.ex(room,-1.2,1.2)
    residue('front-photo-room-intrusion',front^room3)
    # Exact source carving outside socket cuts must remain present; new mass explicit.
    residue('source-outside-declared-sockets-lost',(source-sockets)-front)
    save('Useful-Added-Material-vs-Source',front-source)
    mark('front-complete-guarded')
    # Thin open back is constructed in canonical landscape coordinates, then the
    # complete original springs/pegs/carrier transform rigidly to portrait.
    adapter=checked(k['back_adapter']);spec=importlib.util.spec_from_file_location('segmental_current_open_back',adapter);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    canonical=json.loads(json.dumps(k['canonical_back_config']))
    projection=wkt.loads(k['front_projection_world_wkt']);ix,iy=k['image_center_xy_mm']
    canonical_projection=affine_transform(projection,[0,-1,1,0,iy,-ix])
    BM=mod.back_geometry(canonical,P,canonical_projection);mark('canonical-thin-open-back-built')
    def world(M):return M.rotate([0,0,-90]).translate([ix,iy,0])
    BB={name:world(M)for name,M in BM.items()if hasattr(M,'to_mesh64')}
    back=BB['back'];body=BB['body'];pegs=BB['pegs'];reliefs=BB['reliefs'];save('Matching-Back-Assembled-UNAPPROVED',back)
    save('Matching-Back-Print-Pose-UNAPPROVED',back.translate([0,0,3.6]))
    for name in ['body','pegs','reliefs','roots','springs','loaded_springs','guard','tabs']:save('Back-'+name+'-DIAGNOSTIC',BB[name])
    residue('front-back-intersection',front^back);residue('rigid-back-room-intrusion',body^room3)
    residue('full-original-pegs-lost',pegs-back);residue('active-fork-slots-refilled',(back^reliefs)-pegs)
    residue('whole-back-outside-front-plan',back-g.ex(projection,-3.7,12))
    for i,(x,y)in enumerate(k['magnet_centers']):
        roof=g.cyl(x,y,3.15,-.5,.5);wall=g.cyl(x,y,4.15,-3.6,3.6)-g.cyl(x,y,3.15,-3.61,3.62);bore=g.cyl(x,y,3.15,-3.62,3.12)
        residue(f'magnet-{i}-complete-roof-missing',roof-back);residue(f'magnet-{i}-complete-wall-missing',wall-back);residue(f'magnet-{i}-bore-refill',bore^back)
    # Complete original active moats / loaded springs / declared insertion sweep.
    full_sweep=g.ex(rect(k['room_center_xy_mm'][0]-27.1,k['room_center_xy_mm'][1]-43.1,k['room_center_xy_mm'][0]+27.1,k['room_center_xy_mm'][1]+43.1),-1.16,9.16)
    residue('rigid-back-film-front-drop-intersection',body^full_sweep)
    residue('loaded-back-film-front-drop-intersection',BB['loaded']^full_sweep)
    save('Exact-Working-Portrait-Photo-Room',room3);save('Film-Insertion-Sweep-DIAGNOSTIC',full_sweep)
    # Display partitions only. Native prospect remains the single exact whole normal;
    # native preparation/color/readback require their own current contracted stage.
    gray=front.trim_by_plane([0,0,-1],-.360009);black=front.trim_by_plane([0,0,1],.360009)
    save('Display-Gray-Below-Mat-Plane',gray);save('Display-Black-Above-Mat-Plane',black)
    mark('all-final-pair-guards-recorded')
    report=dict(status='ACTUAL_CURRENT_PAIR_PROSPECT_NO_NATIVE_OR_INDEPENDENT_APPROVAL',config=B(config_path),producer=B(__file__),source=k['source'],
        artifacts=arts,raw_residuals=residuals,
        front_bounds_mm=g.tri(front).bounds.tolist(),back_bounds_mm=g.tri(back).bounds.tolist(),
        front_positive_component_volumes_mm3=[float(q.volume())for q in front.decompose()],back_signed_component_volumes_mm3=[float(q.volume())for q in back.decompose()],
        canonical_to_installed_4x4=k['canonical_to_installed_4x4'],
        nominal_mat_mm=mask['even_nominal_border_mm'],working_photo_room_mm=[54.3,86.3,1.2],original_pegs_mm=8,gray_TOP=.36,black_first_TOP=.44,
        retained_raw_failures=[name for name,q in residuals.items()if not q['empty']],
        geometry_kernel_component_policy='All input faces submitted unchanged to Mesh64, no component/area/volume cutoff; every Boolean output saved. Full raw guard residues retained, numeric emptiness does not grant visual/native approval.',
        limits=['Author geometry prospect only; actual whole/low/section/material views and current independent review still required.',
            'Nominal CAD0 seating only; native pair must derive actual installed seat. No inherited−.04 allowance.',
            'No support-free actual paths, all-angle/stock masking, insertion force, snap fatigue or physical finish validation.',
            'Display Gray/Black partitions are evidence views, not a sliced/native material equivalence claim.'],
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,elapsed_seconds=time.monotonic()-start,progress=progress,
        native_executed=False,print_authorized=False,publication_authorized=False,
        local_gray_descents=k.get('local_gray_descents',[]),
        source_anatomical_ground_completion=k.get('source_anatomical_ground_completion'),
        anatomical_rooted_returns=k.get('anatomical_rooted_returns',[]),
        grouped_change_required_guards='Every raised root and complete terminal-cap residue must be empty for this proposed contact, or remains a located failure. Body creation is not approval; inherited raw residues remain distinct.',
        front_positive_components_count=len([q for q in front.decompose()if q.volume()>0]),
        mat_stock_exact_top_mm=.36,quiet_rail_ring=k['quiet_rail_ring'],
        source_ring_whole_contact_guard=k['quiet_rail_ring']['complete_contact_guard_z_and_thickness_mm'])
    p=O/'AUTHOR-ACTUAL-PAIR-HANDOFF.json';p.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(json.dumps(dict(handoff=B(p),residuals=report['retained_raw_failures'],peak_rss_bytes=report['peak_rss_bytes'],elapsed_seconds=report['elapsed_seconds'])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',required=True,type=Path);a=p.parse_args();run(a.config)
