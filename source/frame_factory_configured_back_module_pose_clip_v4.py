"""Explicit v4 all-component exact clip with full original module X poses.
Old constructors remain immutable. Only a complete beam/tip/moat/attachment
module is transported; cove and tail restoration use the same effective module.
"""
from pathlib import Path
import json,itertools
import numpy as np
from shapely import wkt
from shapely.geometry import Point,box
from shapely.affinity import translate,rotate,scale
from shapely.ops import unary_union
from manifold3d import Manifold
import frame_factory_configured_back as original
import frame_factory_configured_back_clip_components_v3 as clip_v3
import frame_factory_back_invariants_module_pose_v2 as invariants
Geometry=clip_v3.Geometry
projection=invariants.projection
make_cove=clip_v3.make_cove
exact_components_clip=clip_v3.exact_components_clip
a=clip_v3.a
SPRING=original.SPRING
ADAPTER_VERSION='configured-back-all-component-exact-clip-module-pose/v4'

def validate(k):
    if k.get('schema')!='frame-configured-original-snap-back-module-pose/v2':raise a.ContractError('unknown back schema')
    base=json.loads(a.binding(k['unposed_base_config']).read_text())
    effective=dict(k)
    for key in ['unposed_base_config','full_module_layout','full_spring_module_poses_4x4']:effective.pop(key)
    effective['schema']=base['schema'];effective['clip_adapter_version']=base['clip_adapter_version']
    if effective!=base:raise a.ContractError('module adapter may change only complete module poses, not base recipe')
    invariants.module_offsets(k)
    if k.get('claim') not in ['period_inspired','identified_object_reproduction','original_design']:raise a.ContractError('explicit claim required')
    if k['platform']['room_mm']!=[86.3,54.3,1.2] or k['platform']['hardware_scale']!=1 or k['platform']['peg_height_mm']!=8:raise a.ContractError('unqualified photo room or scaled/truncated original hardware')
    if not np.array_equal(a.matrix(k['platform']['to_installed_4x4'],hardware=True),np.eye(4)):raise a.ContractError('rotated platform needs separately qualified adapter')
    if k['spring_platform']!=SPRING:raise a.ContractError('changed spring geometry needs qualification')
    if len(k['sites'])!=3 or len(k['magnet_centers'])!=3:raise a.ContractError('three complete connector and magnet sites required')
    for site in k['sites']:
        if len(site['xy'])!=2 or not np.isfinite([*site['xy'],site['rotation_deg']]).all():raise a.ContractError('finite XY sites only')
    if not np.isfinite(k['magnet_centers']).all() or np.asarray(k['magnet_centers']).shape!=(3,2):raise a.ContractError('invalid magnet sites')
    for rec in k['dependencies']:a.binding(rec)
    master=json.loads(a.binding(k['platform']['canonical_profile_manifest']).read_text())
    if master['profile_id']!='original-instax-split-snap-8mm-v1':raise a.ContractError('unqualified hardware profile')
    for rec in master['source_helpers']+[master['peg'],master['socket']]:a.binding(rec)
    # Geometric dimensions complement, rather than replace, exact master binding.
    v,_=a.arrays(a.binding(master['peg']))
    if np.ptp(v[:,2])!=8:raise a.ContractError('full original peg height lost')
    room=wkt.loads(k['room_wkt'])
    if room.geom_type!='Polygon' or not room.is_valid:raise a.ContractError('invalid room polygon')
    if not np.allclose(np.array(room.bounds)[2:]-np.array(room.bounds)[:2],[86.3,54.3],rtol=0,atol=1e-12):raise a.ContractError('room envelope differs from qualified platform')
    if k['back']['rear_z_mm']!=-3.6 or k['back']['left_wall_mm']!=.45 or k['back']['magnet_outer_radius_mm']!=4.15:raise a.ContractError('changed bearing/magnet platform needs qualification')
    c=k['cove']
    if not np.isfinite([c[x]for x in ['rear_z_mm','skin_mm','reach_mm','pitch_mm','protected_extrusion_height_mm']]).all() or min(c[x]for x in ['skin_mm','reach_mm','pitch_mm','protected_extrusion_height_mm'])<=0:raise a.ContractError('invalid cove parameters')
    for patch in k.get('tail_patches',[]):
        if patch['operation']=='subtract_named_frozen_solid':a.binding(patch['source'])
        elif patch['operation']=='room_cut_restore_full_springs':
            if patch['sidewall_allowance_mm']!=.03 or patch['cut_z']!=[-1.2,.02]:raise a.ContractError('unqualified room allowance patch')
        else:raise a.ContractError('unknown tail operation')
    if k.get('expected_arrays'):a.binding(k['expected_arrays'])
    invariants.resolve(k,master)
    return master

def build(k,clip_evidence_dir):
    if k.get("clip_adapter_version")!=ADAPTER_VERSION:raise a.ContractError("explicit clip-v2 selector required")
    master=validate(k);g=Geometry();cx,cy=k['image_center_xy'];bk=k['back'];base=bk['rear_z_mm'];room=wkt.loads(k['room_wkt']);proj=projection(k)
    clip=exact_components_clip(g,proj,base-.1,12,clip_evidence_dir)
    rel=lambda q:box(cx+q[0],cy+q[1],cx+q[2],cy+q[3])
    carrier=wkt.loads(k['carrier']['wkt'])if'wkt'in k['carrier']else rel(k['carrier']['relative_to_image_rectangle'])
    channel=rel(bk['channel_relative_image_bounds']);lip=carrier.difference(rel(bk['lip_inner_cut_relative_image_bounds']));wall=carrier.difference(channel)
    tabs=[translate(rotate(box(-2.1,-2.3,2.1,2.3).buffer(1.5,resolution=24),s['rotation_deg'],origin=(0,0)),*s['xy'])for s in k['sites']]
    body=g.ex(lip,base,2.4,'carrier-lip')+g.ex(wall,base,3.6,'carrier-wall')+g.union(g.ex(t,base,3.6,f'canonical-land-{i}')for i,t in enumerate(tabs))
    moats=[];springs=[];springplans=[];attachment=[];offsets=invariants.module_offsets(k)
    for sx,sy in itertools.product([-1,1],[-1,1]):
        area=box(sx*18.25-7.55+.85,sy*28.1-1.9+.85,sx*18.25+7.55-.85,sy*28.1+1.9-.85).buffer(.85,resolution=24)
        moats.append(g.ex(translate(area,cx,cy),base-.02,3.65,'original-spring-moat'))
        beam=g.box(15,.95,3.4,base,(cx+sx*18.5,cy+sy*27.9));tip=scale(Point(cx+sx*11.5,cy+sy*27.65).buffer(1,resolution=32),1.15,.8,origin=(cx+sx*11.5,cy+sy*27.65))
        springs.append(beam+g.ex(tip,base,3.4,'original-spring-tip'))
        springplans.append(box(cx+sx*18.5-7.5,cy+sy*27.9-.475,cx+sx*18.5+7.5,cy+sy*27.9+.475).union(tip))
        attachment.append(box(cx+sx*26-1.2,cy+sy*27.9-2,cx+sx*26+1.2,cy+sy*27.9+2))
        dx=offsets[len(springs)-1]
        moats[-1]=moats[-1].translate([dx,0,0]);springs[-1]=springs[-1].translate([dx,0,0])
        springplans[-1]=translate(springplans[-1],dx,0);attachment[-1]=translate(attachment[-1],dx,0)
    roots=g.union(g.ex(wkt.loads(r['capsule_wkt']),base,1.2,'declared-root-'+r['id'])for r in k['root_attachment_routes']);body=body+roots
    body=body-g.union(moats)
    for x,y in k['magnet_centers']:body=body+g.ex(Point(x,y).buffer(bk['magnet_outer_radius_mm'],resolution=48),base,3.6,'magnet-land')
    bores=g.union(g.cyl(x,y,3.15,base-.02,3.12)for x,y in k['magnet_centers'])
    reliefs=g.union(g.pose(g.box(5.6,3.25,2.700002,-2.600001),s)for s in k['sites'])
    body=body-bores-reliefs-g.ex(channel,-1.2,1.21,'photo-channel')
    # Save complete original spring solids before clip. Validation proves their
    # whole plans and attachments are inside the clip; tails restore these raw
    # originals rather than calling clipped springs 'full'.
    original_springs=list(springs)
    preclip_body=body;body=body^clip;springs=[s^clip for s in springs]
    peg=g.load(master['peg']);pegs=g.union(g.pose(peg,s,-3.6)for s in k['sites'])
    K=unary_union([room.buffer(.45,join_style=2),*tabs,*springplans,*attachment,*[Point(x,y).buffer(bk['magnet_outer_radius_mm'],resolution=48)for x,y in k['magnet_centers']]])
    vv,_=g.tri(body+g.union(springs)+pegs);bounds=np.array([vv.min(0),vv.max(0)]);keep=make_cove(g,K,bounds,k['cove']);body=body^keep
    x0,y0,x1,y1=room.bounds;w=bk['left_wall_mm'];guardshape=box(x0-w,y0-w,x0+w,y1+w).difference(room)
    if not guardshape.difference(proj).is_empty:raise a.ContractError('complete left enclosure leaves declared source-owned projection')
    body=body+g.ex(guardshape,base,3.6,'left-film-enclosure');full_springs=g.union(springs)
    for patch in k.get('tail_patches',[]):
        # Subtractive tails never run after immutable original hardware. A
        # mandatory regional guard also protects functional rigid stock/routes.
        if patch['operation']=='subtract_named_frozen_solid':body=body-g.load(patch['source'])
        else:
            cutter=g.ex(box(*patch['room_bounds']).buffer(patch['sidewall_allowance_mm'],join_style='mitre'),patch['cut_z'][0],patch['cut_z'][1]-patch['cut_z'][0],'declared-continuous-room-allowance')
            body=body-cutter;full_springs=g.union(original_springs)
    back=body+full_springs+pegs
    _,invariant_report=invariants.resolve(k,master)
    return g,{'back':back,'body':body,'pegs':pegs,'springs':full_springs,'moats':g.union(moats),'reliefs':reliefs,'roots':roots,'bores':bores,'clip':clip,'preclip_body':preclip_body,'cove_keep':keep,'original_springs':g.union(original_springs),'invariant_report':invariant_report}

