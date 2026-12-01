"""Explicit complete-original-module X-pose invariant adapter v2.
Legacy invariants are unchanged; necessary planar checks are not fit approval.
"""
"""Fail-closed planar/effective-recipe invariants for the original snap back.

No CSG or mesh creation. These necessary construction invariants do not certify
post-kernel 3D membership, native cavities, strength or mating fit.
"""
import itertools,json
import numpy as np
from shapely import wkt
from shapely.geometry import box,Point,LineString,MultiPoint
from shapely.affinity import translate,rotate,scale
from shapely.ops import unary_union
import frame_factory_configured_assembly as a

def module_offsets(k):
    """Only complete original modules may receive one longitudinal X translation."""
    layout=json.loads(a.binding(k['full_module_layout']).read_text())
    poses=k['full_spring_module_poses_4x4']
    if poses!=layout['full_spring_module_poses_4x4'] or len(poses)!=4:raise a.ContractError('frozen complete four-module pose layout required')
    offsets=[]
    for pose in poses:
        t=a.matrix(pose,hardware=True); expected=np.eye(4);expected[0,3]=t[0,3]
        if not np.array_equal(t,expected):raise a.ContractError('complete module X translation only; Y/Z/profile unchanged')
        offsets.append(float(t[0,3]))
    return offsets


class InvariantError(a.ContractError):
    def __init__(self,report):
        self.report=report
        super().__init__('back invariant failures: '+', '.join(x['id']for x in report['failures']))

def polygon(p,label,allow_empty=False):
    if allow_empty and p.is_empty and p.is_valid and p.geom_type in ['Polygon','MultiPolygon']:return p
    if p.geom_type not in ['Polygon','MultiPolygon']or p.has_z or not p.is_valid or p.is_empty or not np.isfinite(p.bounds).all():
        raise a.ContractError('valid nonempty polygonal intake required: '+label)
    for q in ([p]if p.geom_type=='Polygon'else p.geoms):
        if q.area<=0 or not np.isfinite(np.asarray(q.exterior.coords)).all()or any(not np.isfinite(np.asarray(h.coords)).all()for h in q.interiors):raise a.ContractError('invalid planar component: '+label)
    return p

def projection(k):
    p=k['clip_projection']
    if 'binding'in p:
        j=json.loads(a.binding(p['binding']).read_text())
        parts=[polygon(wkt.loads(j[x]),'projection/'+x,allow_empty=True)for x in p['keys']]
        if not parts:raise a.ContractError('empty projection intake')
        return polygon(unary_union(parts),'complete projection')
    return polygon(wkt.loads(p['wkt']),'projection')

def plans(k,master):
    """Resolve exactly the existing represented planar recipe, no repair."""
    datums=np.asarray([k['image_center_xy'],k['room_center_xy']],float)
    if datums.shape!=(2,2)or not np.isfinite(datums).all():raise a.ContractError('finite installed XY datums required')
    cx,cy=k['image_center_xy'];b=k['back']
    def rel(q):
        q=np.asarray(q,float)
        if q.shape!=(4,)or not np.isfinite(q).all()or not np.all(q[2:]>q[:2]):raise a.ContractError('finite ordered relative rectangle required')
        return box(cx+q[0],cy+q[1],cx+q[2],cy+q[3])
    room=polygon(wkt.loads(k['room_wkt']),'room');proj=projection(k)
    carrier=polygon(wkt.loads(k['carrier']['wkt'])if'wkt'in k['carrier']else rel(k['carrier']['relative_to_image_rectangle']),'carrier')
    channel=rel(b['channel_relative_image_bounds']);lip=carrier.difference(rel(b['lip_inner_cut_relative_image_bounds']));wall=carrier.difference(channel)
    tabs=[translate(rotate(box(-2.1,-2.3,2.1,2.3).buffer(1.5,resolution=24),s['rotation_deg'],origin=(0,0)),*s['xy'])for s in k['sites']]
    springs=[];moats=[];attachments=[];offsets=module_offsets(k)
    for sx,sy in itertools.product([-1,1],[-1,1]):
        moat=box(sx*18.25-7.55+.85,sy*28.1-1.9+.85,sx*18.25+7.55-.85,sy*28.1+1.9-.85).buffer(.85,resolution=24)
        moats.append(translate(moat,cx,cy));tip=scale(Point(cx+sx*11.5,cy+sy*27.65).buffer(1,resolution=32),1.15,.8,origin=(cx+sx*11.5,cy+sy*27.65))
        springs.append(box(cx+sx*18.5-7.5,cy+sy*27.9-.475,cx+sx*18.5+7.5,cy+sy*27.9+.475).union(tip))
        attachments.append(box(cx+sx*26-1.2,cy+sy*27.9-2,cx+sx*26+1.2,cy+sy*27.9+2))
        dx=offsets[len(springs)-1]
        springs[-1]=translate(springs[-1],dx,0);moats[-1]=translate(moats[-1],dx,0);attachments[-1]=translate(attachments[-1],dx,0)
    magnets=[Point(x,y).buffer(b['magnet_outer_radius_mm'],resolution=48)for x,y in k['magnet_centers']]
    bores=[Point(x,y).buffer(3.15,resolution=24)for x,y in k['magnet_centers']]
    x0,y0,x1,y1=room.bounds;w=b['left_wall_mm'];guard=box(x0-w,y0-w,x0+w,y1+w).difference(room)
    roots=[polygon(wkt.loads(r['capsule_wkt']),'root/'+r.get('id',str(i)))for i,r in enumerate(k['root_attachment_routes'])]
    v,_=a.arrays(a.binding(master['peg']));socket_v,_=a.arrays(a.binding(master['socket']));pegs=[];cavities=[];reliefs=[]
    for site in k['sites']:
        hull=MultiPoint(v[:,:2]).convex_hull;pegs.append(translate(rotate(hull,site['rotation_deg'],origin=(0,0)),*site['xy']))
        cavity_hull=MultiPoint(socket_v[:,:2]).convex_hull;cavities.append(translate(rotate(cavity_hull,site['rotation_deg'],origin=(0,0)),*site['xy']))
        reliefs.append(translate(rotate(box(-2.8,-1.625,2.8,1.625),site['rotation_deg'],origin=(0,0)),*site['xy']))
    return dict(room=room,projection=proj,carrier=carrier,channel=channel,lip=lip,wall=wall,tabs=tabs,springs=springs,moats=moats,attachments=attachments,magnets=magnets,bores=bores,guard=guard,roots=roots,peg_conservative_plans=pegs,cavity_conservative_plans=cavities,reliefs=reliefs)

def has_areal(g):
    # Classify dimension, never discard a polygon by a numeric area cutoff.
    return not g.is_empty and (g.geom_type in ['Polygon','MultiPolygon']or g.geom_type=='GeometryCollection'and any(has_areal(q)for q in g.geoms))

def resolve(k,master):
    p=plans(k,master);failures=[];observations=[]
    def check(ok,id,detail=None,geometry=None):
        row={'id':id,'pass':bool(ok)}
        if detail is not None:row['detail']=detail
        if geometry is not None:row['raw_geometry_wkt']=geometry.wkt
        observations.append(row)
        if not ok:failures.append(row)
    def empty(g,id):check(g.is_empty,id,geometry=g)
    def no_interior(g,id):check(not has_areal(g),id,'Exact positive-area intrusion rejected; any shared boundary retained.',g)
    cx,cy=k['image_center_xy'];rx,ry=k['room_center_xy'];room=p['room'];proj=p['projection'];b=k['back'];c=k['cove']
    check(np.isfinite([cx,cy,rx,ry]).all(),'finite-installed-datums')
    qualified=box(rx-43.15,ry-27.15,rx+43.15,ry+27.15)
    check(room.equals(qualified),'qualified-rectangular-room-at-declared-datum',geometry=room.symmetric_difference(qualified))
    ch=p['channel'];rb=room.bounds;cb=ch.bounds
    check(cb[0]<=rb[0]and cb[1:]==rb[1:],'room-channel-registration','Channel may extend on insertion side only.')
    empty(room.difference(ch),'complete-room-inside-channel')
    fields={'rear_z_mm':-3.6,'photo_bearing_top_mm':-1.2,'mating_z_mm':0,'left_wall_mm':.45,'original_spring_beam_mm':[15,.95,3.4],'original_tip_ellipse_radii_mm':[1.15,.8],'original_root_relief_mm':[5.6,3.25,2.700002],'root_relief_z_mm':[-2.600001,.100001],'magnet_outer_radius_mm':4.15,'magnet_radial_wall_mm':1.,'magnet_strap_half_width_mm':1.5}
    for name,value in fields.items():check(b.get(name)==value,'effective-back-field/'+name)
    check(c['rear_z_mm']==b['rear_z_mm']and c['skin_mm']>=1.2 and c['protected_extrusion_height_mm']>=8.,'cove-preserves-basal-root-and-platform-height')
    if 'carrier_relative_image_bounds'in b:
        declared=np.asarray(b['carrier_relative_image_bounds'],float)+[cx,cy,cx,cy]
        check(np.array_equal(declared,p['carrier'].bounds),'carrier-duplicate-bounds-agree')
    for name in ['reference_cove','reference_left_enclosure']:
        if name in b:a.binding(b[name])
    for label in ['springs','attachments','magnets']:
        for i,g in enumerate(p[label]):empty(g.difference(proj),f'complete-{label}-{i}-inside-projection')
    # Physical centers, not dictionaries/rotations, count original features.
    check(len({tuple(site['xy'])for site in k['sites']})==3,'three-distinct-physical-connector-centers')
    check(len({tuple(xy)for xy in k['magnet_centers']})==3,'three-distinct-physical-magnet-centers')
    envelopes=[unary_union([peg,cavity])for peg,cavity in zip(p['peg_conservative_plans'],p['cavity_conservative_plans'])]
    for i,j in itertools.combinations(range(3),2):
        empty(envelopes[i].intersection(envelopes[j]),f'independent-complete-peg-cavity-plan-envelopes-{i}-{j}')
        empty(p['bores'][i].intersection(p['bores'][j]),f'independent-complete-magnet-bore-plans-{i}-{j}')
    for i,g in enumerate(p['moats']):
        for j,peg in enumerate(p['peg_conservative_plans']):empty(g.intersection(peg),f'complete-posed-moat-{i}-clear-full-peg-{j}')
    moat=unary_union(p['moats']);bores=unary_union(p['bores']);reliefs=unary_union(p['reliefs'])
    for i,g in enumerate(p['magnets']):
        empty(g.intersection(moat),f'late-magnet-{i}-cannot-refill-moats');no_interior(g.intersection(room),f'late-magnet-{i}-outside-photo-room')
    empty(p['guard'].difference(proj),'complete-left-guard-inside-projection')
    empty(p['guard'].intersection(moat),'late-left-guard-cannot-refill-moats')
    empty(p['guard'].intersection(bores),'late-left-guard-cannot-refill-bores')
    empty(p['guard'].intersection(reliefs),'late-left-guard-cannot-refill-root-reliefs')
    no_interior(p['guard'].intersection(room),'left-guard-outside-room-interior')
    for label in ['springs','peg_conservative_plans']:
        for i,g in enumerate(p[label]):empty(g.intersection(bores),f'final-{label}-{i}-outside-open-bores')
    for i,g in enumerate(p['peg_conservative_plans']):no_interior(g.intersection(room),f'final-peg-{i}-outside-room-interior')
    core=unary_union([p['lip'],p['wall']]).intersection(proj)
    for i,(r,g)in enumerate(zip(k['root_attachment_routes'],p['roots'])):
        label=r.get('id',str(i));points=np.asarray(r['centreline_xy'],float);width=r['width_mm']
        if points.shape!=(2,2)or not np.isfinite(points).all()or not np.isfinite(width)or width<3:raise a.ContractError('finite two-point root with declared minimum3mm width required: '+label)
        line=LineString(points);derived=line.buffer(width/2,resolution=48)
        check(g.equals(derived),'root-capsule-matches-centerline-width/'+label,geometry=g.symmetric_difference(derived))
        if 'z_bounds_mm'in r:check(r['z_bounds_mm']==[-3.6,-2.4],'root-z-matches-effective-extrusion/'+label)
        outside=g.difference(proj);empty(outside,'complete-root-inside-projection/'+label)
        if 'outside_actual_source_projection_mm2'in r:check(r['outside_actual_source_projection_mm2']==outside.area,'root-projection-metadata-agrees/'+label)
        empty(g.intersection(moat),'root-load-route-cannot-cross-moat/'+label)
        empty(g.intersection(bores),'root-load-route-cannot-cross-bore/'+label)
        check(g.geom_type=='Polygon'and has_areal(g.intersection(core)),'root-positive-carrier-contact/'+label,geometry=g.intersection(core))
        contacts=[j for j,t in enumerate(p['tabs'])if has_areal(g.intersection(t))]
        check(bool(contacts),'root-positive-canonical-land-contact/'+label,detail=contacts)
        if not np.array_equal(points[0],points[1]):
            check(any(Point(x).within(core)for x in points),'root-centerline-enters-carrier/'+label)
            check(any(Point(x).within(unary_union(p['tabs']))for x in points),'root-centerline-enters-canonical-land/'+label)
    # At the original rear datum through the lower relief face, this is the
    # represented basal stock: channel/relief cuts start above this layer,
    # cosine cove retains >=1.2mm, and full routes are 1.2mm high. These are
    # recipe invariants, not an assertion about post-kernel/native voxels.
    rim=room.buffer(.45,join_style=2).difference(room)
    basal=unary_union([core,*p['tabs'],*p['roots']]).difference(moat)
    basal=unary_union([basal,*p['magnets']]).difference(bores).intersection(proj).union(p['guard'])
    empty(rim.difference(moat).difference(basal),'complete-basal-bearing-rim-except-canonical-functional-moats-present')
    components=list(basal.geoms)if basal.geom_type=='MultiPolygon'else[basal]
    rooted=unary_union([q for q in components if has_areal(q.intersection(rim))])
    for label in ['tabs','roots','magnets','springs']:
        for i,g in enumerate(p[label]):
            contact=g.intersection(rooted)
            check(has_areal(contact),f'basal-load-route-{label}-{i}-connected-to-room-bearing',geometry=contact)
    # Protect every rooted functional carrier component, not an arbitrary
    # caller label. A genuinely isolated nonfunctional island can be retired.
    required=unary_union([room.buffer(.45,join_style=2),*p['tabs'],*p['springs'],*p['attachments'],*p['magnets'],*p['roots'],*p['peg_conservative_plans']])
    protected=unary_union([required,rooted])
    for patch in k.get('tail_patches',[]):
        operation=patch['operation']
        if operation=='room_cut_restore_full_springs':
            check(patch.get('purpose')=='continuous_room_allowance','tail-room-explicit-purpose')
            check(patch.get('room_bounds')==list(room.bounds),'tail-room-bound-to-qualified-installed-room')
            check(patch.get('sidewall_allowance_mm')==.03 and patch.get('cut_z')==[-1.2,.02],'tail-room-qualified-allowance-z')
        elif operation=='subtract_named_frozen_solid':
            check(patch.get('purpose')=='retire_nonfunctional_stock','tail-regional-purpose')
            if 'region_wkt'not in patch:check(False,'tail-explicit-regional-bound-required');continue
            region=polygon(wkt.loads(patch['region_wkt']),'tail region');v,f=a.arrays(a.binding(patch['source']))
            if not len(v)or not len(f):raise a.ContractError('nonempty named tail arrays required')
            bounds=box(*v.min(0)[:2],*v.max(0)[:2]);z=patch.get('region_z_mm',[])
            if np.asarray(z).shape!=(2,)or not np.isfinite(z).all()or not(-3.6<=z[0]<z[1]<=0):check(False,'tail-explicit-rigid-stock-only-z-region')
            else:check(v[:,2].min()>=z[0]and v[:,2].max()<=z[1],'tail-entire-source-within-declared-z-region')
            empty(bounds.difference(region),'tail-entire-cutter-bounds-within-declared-region')
            empty(region.intersection(protected),'tail-region-disjoint-full-immutable-and-functional-carrier-plans')
        else:check(False,'unknown-tail-operation')
    report={'collision_guard_scope':'Three distinct physical centers; complete original peg/socket convex plan envelopes must be disjoint, as must actual96-sided bore plans. Conservatively forbids even boundary contact and XY envelope overlap at differing Z; this v1 restriction is not an arbitrary center-spacing/strength law. Outer magnet land stock may join.','recipe_basal_stock_interval_mm':[-3.6,-2.600001],'minimum_route_capsule_width_mm':3,'quantitative_root_contact_throat_strength_status':'NOT_PROVEN; positive planar contacts and declared complete capsule width are necessary invariants only.','empty_polygonal_projection_inputs_are_explicit_identity_sets':True,'historical_text_fields_not_effective_geometry':['back.load_route','back.magnet_corridor_scope','cove.profile','cove.slicing_limit'],'scope':'MANDATORY_EFFECTIVE_RECIPE_AND_PLANAR_CONSTRUCTION_INVARIANTS_ONLY','pass':not failures,'failures':failures,'observations':observations,'remaining_3d_scope':'Final CSG canonical positive/profile-slot membership, actual load-path connectivity, complete room/negative corridors and native mating remain separate unqualified guards. No planar check or construction claim approves those.','complete_module_X_offsets_mm':module_offsets(k),'no_csg':True,'no_mesh_constructed':True}
    if failures:raise InvariantError(report)
    return p,report
