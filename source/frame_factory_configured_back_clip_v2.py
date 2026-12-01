"""Explicit configured-back clip-v2 constructor.

Legacy constructor remains byte-immutable for historical replay. This version
reuses its geometry operations and validation. Its sole solid-set change is the
source-projection clip writer: exact-coordinate fan topology instead of default
processed extrusion. Mechanical constants, placement, cove, tails and order are
copied from the bound legacy build. Clip is preflighted before body construction.
No automatic dispatch, selection, legacy fallback, repair or tolerance is added.
"""
from pathlib import Path
from fractions import Fraction
import json
import numpy as np
import shapely
import trimesh
from shapely import wkt
from shapely.geometry import Polygon, Point, box
from shapely.affinity import rotate, translate, scale
from shapely.ops import unary_union
import itertools
from manifold3d import Manifold, Mesh64
import frame_factory_configured_back as legacy
import frame_exact_fan_prism as exact
Geometry=legacy.Geometry
validate=legacy.validate
projection=legacy.projection
make_cove=legacy.make_cove
a=legacy.a
invariants=legacy.invariants
ADAPTER_VERSION='configured-back-exact-clip/v2'

def exact_clip(g,p,z,h,out):
    """Save every boundary before checks; reject any changed cap or side set."""
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    report={'adapter_version':ADAPTER_VERSION,'source_polygon':{},'stages':{}}
    def bind(q):return {'path':str(q.resolve()),'sha256':a.sha(q)}
    def checkpoint():(out/'CLIP-PREFLIGHT-PREFIX.json').write_text(json.dumps(report,indent=2)+'\n')
    def save(name,v,f):
        q=out/(name+'.npz');np.savez_compressed(q,vertices=v,faces=f)
        report['stages'][name]={'arrays':bind(q),'vertices':len(v),'faces':len(f)};checkpoint()
    source=out/'EXACT-SOURCE-POLYGON.wkb';source.write_bytes(p.wkb);report['source_polygon']=bind(source);checkpoint()
    if p.geom_type!='Polygon' or not p.is_valid or p.is_empty:raise a.ContractError('exact clip requires complete valid source Polygon')
    v,f=trimesh.creation.triangulate_polygon(p,engine='earcut');save('01-UNCHANGED-EARCUT',v,f)
    rv,rf,meta=exact.extrude_exact_triangulation(v,f,z,h);save('02-RAW-EXACT-TOPOLOGY-PRISM',rv,rf)
    report['topology_metadata']=meta;checkpoint()
    m=Manifold(Mesh64(np.array(rv,dtype=np.float64,order='C'),np.array(rf,dtype=np.uint64,order='C')))
    q=m.to_mesh64();cv=np.asarray(q.vert_properties)[:,:3];cf=np.asarray(q.tri_verts,dtype=np.int64);save('03-MANIFOLD-CANONICAL',cv,cf)
    report['manifold_status']=str(m.status());checkpoint()
    failures=[]
    for name,v,f in [('02-RAW-EXACT-TOPOLOGY-PRISM',rv,rf),('03-MANIFOLD-CANONICAL',cv,cf)]:
        row=report['stages'][name];t=v[f];top=np.all(t[:,:,2]==z+h,axis=1);bottom=np.all(t[:,:,2]==z,axis=1);side=~(top|bottom)
        ut=shapely.union_all(shapely.polygons(t[top,:,:2]));ub=shapely.union_all(shapely.polygons(t[bottom,:,:2]))
        for label,shape in [('SOURCE-TOP-SYMDIFF',p.symmetric_difference(ut)),('SOURCE-BOTTOM-SYMDIFF',p.symmetric_difference(ub)),('CAP-SYMDIFF',ut.symmetric_difference(ub))]:
            file=out/(name+'-'+label+'.wkb');file.write_bytes(shape.wkb);row[label]={**bind(file),'empty':bool(shape.is_empty),'area_mm2_descriptor':shape.area}
            if not shape.is_empty:failures.append(name+'/'+label)
        det=[]
        for i in np.flatnonzero(side):
            aa,bb,cc=[[Fraction(float(x)),Fraction(float(y))]for x,y in t[i,:,:2]];d=(bb[0]-aa[0])*(cc[1]-aa[1])-(bb[1]-aa[1])*(cc[0]-aa[0]);det.append([int(i),str(d.numerator),str(d.denominator)])
        file=out/(name+'-ALL-SIDE-EXACT-DETERMINANTS.json');file.write_text(json.dumps(det)+'\n');row['side_determinants']=bind(file);row['nonvertical_sides']=sum(int(d[1])!=0 for d in det)
        edges=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);ue,counts=np.unique(edges,axis=0,return_counts=True)
        file=out/(name+'-ALL-EDGE-INCIDENCE.npz');np.savez_compressed(file,edges=ue,incidence=counts);row['edge_incidence']=bind(file);row['every_edge_incidence_two']=bool(np.all(counts==2));row['unique_z']=np.unique(v[:,2]).tolist();checkpoint()
        if row['nonvertical_sides'] or not row['every_edge_incidence_two'] or not np.array_equal(np.unique(v[:,2]),[z,z+h]):failures.append(name+'/topology-or-z')
    if str(m.status())!='Error.NoError':failures.append('manifold-status')
    report.update(status='EXACT_CLIP_PREFLIGHT_FAILED'if failures else'EXACT_CLIP_PREFLIGHT_PASSED',failures=failures,scope='Complete cap identity, exact vertical side determinants and integer edge incidence only; no pair approval')
    (out/'CLIP-PREFLIGHT.json').write_text(json.dumps(report,indent=2)+'\n')
    if failures:raise a.ContractError('exact clip preflight failed: '+repr(failures))
    g.extrusions.append({'label':'source-owned-complete-projection','kind':'exact_clip_v2','area_mm2':p.area,'holes':len(p.interiors),'dropped_components':0,'preflight':bind(out/'CLIP-PREFLIGHT.json')})
    return m

def build(k,clip_evidence_dir):
    if k.get("clip_adapter_version")!=ADAPTER_VERSION:raise a.ContractError("explicit clip-v2 selector required")
    master=validate(k);g=Geometry();cx,cy=k['image_center_xy'];bk=k['back'];base=bk['rear_z_mm'];room=wkt.loads(k['room_wkt']);proj=projection(k)
    clip=exact_clip(g,proj,base-.1,12,clip_evidence_dir)
    rel=lambda q:box(cx+q[0],cy+q[1],cx+q[2],cy+q[3])
    carrier=wkt.loads(k['carrier']['wkt'])if'wkt'in k['carrier']else rel(k['carrier']['relative_to_image_rectangle'])
    channel=rel(bk['channel_relative_image_bounds']);lip=carrier.difference(rel(bk['lip_inner_cut_relative_image_bounds']));wall=carrier.difference(channel)
    tabs=[translate(rotate(box(-2.1,-2.3,2.1,2.3).buffer(1.5,resolution=24),s['rotation_deg'],origin=(0,0)),*s['xy'])for s in k['sites']]
    body=g.ex(lip,base,2.4,'carrier-lip')+g.ex(wall,base,3.6,'carrier-wall')+g.union(g.ex(t,base,3.6,f'canonical-land-{i}')for i,t in enumerate(tabs))
    moats=[];springs=[];springplans=[];attachment=[]
    for sx,sy in itertools.product([-1,1],[-1,1]):
        area=box(sx*18.25-7.55+.85,sy*28.1-1.9+.85,sx*18.25+7.55-.85,sy*28.1+1.9-.85).buffer(.85,resolution=24)
        moats.append(g.ex(translate(area,cx,cy),base-.02,3.65,'original-spring-moat'))
        beam=g.box(15,.95,3.4,base,(cx+sx*18.5,cy+sy*27.9));tip=scale(Point(cx+sx*11.5,cy+sy*27.65).buffer(1,resolution=32),1.15,.8,origin=(cx+sx*11.5,cy+sy*27.65))
        springs.append(beam+g.ex(tip,base,3.4,'original-spring-tip'))
        springplans.append(box(cx+sx*18.5-7.5,cy+sy*27.9-.475,cx+sx*18.5+7.5,cy+sy*27.9+.475).union(tip))
        attachment.append(box(cx+sx*26-1.2,cy+sy*27.9-2,cx+sx*26+1.2,cy+sy*27.9+2))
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

