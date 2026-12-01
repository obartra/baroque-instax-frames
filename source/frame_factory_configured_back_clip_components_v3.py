"""Explicit all-component exact-fan source clip, v3.

Retains every Polygon and hole from a Polygon/MultiPolygon source operand.
Reuses exercised v2 per-polygon exact topology preflight; additionally verifies
complete union caps, exact vertical sides and edge incidence. v2 and legacy
constructors remain unchanged. No automatic dispatch/fallback/repair/buffering.
"""
from pathlib import Path
from fractions import Fraction
import json
import numpy as np
import shapely
from shapely import wkt
from shapely.geometry import Point,box
from shapely.affinity import translate,rotate,scale
from shapely.ops import unary_union
from manifold3d import Manifold
import itertools
import frame_factory_configured_back_clip_v2 as v2
Geometry=v2.Geometry
validate=v2.validate
projection=v2.projection
make_cove=v2.make_cove
a=v2.a
invariants=v2.invariants
ADAPTER_VERSION='configured-back-all-component-exact-clip/v3'

def exact_components_clip(g,p,z,h,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    def bind(q):return {'path':str(q.resolve()),'sha256':a.sha(q)}
    report={'adapter_version':ADAPTER_VERSION,'scope':'ALL_COMPONENT_SOURCE_CLIP_OPERAND_ONLY_NOT_BODY_OR_PAIR_APPROVAL','components':[],'failures':[]}
    def cp():(out/'ALL-COMPONENT-CLIP-PREFLIGHT-PREFIX.json').write_text(json.dumps(report,indent=2)+'\n')
    q=out/'COMPLETE-UNCHANGED-SOURCE.wkb';q.write_bytes(p.wkb);report['complete_source']=bind(q);cp()
    if p.geom_type not in ['Polygon','MultiPolygon']or p.is_empty or not p.is_valid:raise a.ContractError('complete valid Polygon/MultiPolygon required; no repair or component filter')
    components=[p]if p.geom_type=='Polygon'else list(p.geoms)
    solids=[]
    for i,q in enumerate(components):
        src=out/(f'COMPONENT-{i:04d}-UNCHANGED-SOURCE.wkb');src.write_bytes(q.wkb)
        d=out/(f'component-{i:04d}')
        m=v2.exact_clip(g,q,z,h,d)
        report['components'].append({'component':i,'source':bind(src),'holes':len(q.interiors),'per_polygon_preflight':bind(d/'CLIP-PREFLIGHT.json')});solids.append(m);cp()
    clip=g.union(solids);v,f=g.tri(clip);q=out/'COMPLETE-ALL-COMPONENT-EXACT-CLIP.npz';np.savez_compressed(q,vertices=v,faces=f);report['complete_clip_arrays']=bind(q);report['vertices']=len(v);report['faces']=len(f);report['manifold_status']=str(clip.status());cp()
    t=v[f];top=np.all(t[:,:,2]==z+h,axis=1);bottom=np.all(t[:,:,2]==z,axis=1);side=~(top|bottom)
    ut=shapely.union_all(shapely.polygons(t[top,:,:2]));ub=shapely.union_all(shapely.polygons(t[bottom,:,:2]))
    for name,shape in [('COMPLETE-SOURCE-TOP-SYMDIFF',p.symmetric_difference(ut)),('COMPLETE-SOURCE-BOTTOM-SYMDIFF',p.symmetric_difference(ub)),('COMPLETE-CAP-SYMDIFF',ut.symmetric_difference(ub))]:
        q=out/(name+'.wkb');q.write_bytes(shape.wkb);report[name]={**bind(q),'empty':shape.is_empty,'area_mm2_descriptor':shape.area}
        if not shape.is_empty:report['failures'].append(name)
    determinants=[]
    for i in np.flatnonzero(side):
        aa,bb,cc=[[Fraction(float(x)),Fraction(float(y))]for x,y in t[i,:,:2]];d=(bb[0]-aa[0])*(cc[1]-aa[1])-(bb[1]-aa[1])*(cc[0]-aa[0]);determinants.append([int(i),str(d.numerator),str(d.denominator)])
    q=out/'COMPLETE-ALL-SIDE-EXACT-DETERMINANTS.json';q.write_text(json.dumps(determinants)+'\n');report['side_determinants']=bind(q);report['nonvertical_sides']=sum(int(d[1])!=0 for d in determinants)
    edges=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);ue,counts=np.unique(edges,axis=0,return_counts=True);q=out/'COMPLETE-ALL-EDGE-INCIDENCE.npz';np.savez_compressed(q,edges=ue,incidence=counts);report['edge_incidence']=bind(q);report['every_edge_incidence_two']=bool(np.all(counts==2));report['unique_z']=np.unique(v[:,2]).tolist();report['source_component_count']=len(components);report['dropped_components']=0;report['source_hole_counts']=[len(q.interiors)for q in components]
    if report['manifold_status']!='Error.NoError':report['failures'].append('manifold-status')
    if report['nonvertical_sides']or not report['every_edge_incidence_two']or not np.array_equal(np.unique(v[:,2]),[z,z+h]):report['failures'].append('topology-or-z')
    report['status']='ALL_COMPONENT_EXACT_CLIP_PREFLIGHT_FAILED'if report['failures']else'ALL_COMPONENT_EXACT_CLIP_PREFLIGHT_PASSED';cp();(out/'ALL-COMPONENT-CLIP-PREFLIGHT.json').write_text(json.dumps(report,indent=2)+'\n')
    if report['failures']:raise a.ContractError('complete all-component clip failed: '+repr(report['failures']))
    g.extrusions.append({'label':'complete-all-component-source-projection','kind':ADAPTER_VERSION,'components':len(components),'holes':[len(q.interiors)for q in components],'dropped_components':0,'preflight':bind(out/'ALL-COMPONENT-CLIP-PREFLIGHT.json')})
    return clip

def build(k,clip_evidence_dir):
    if k.get("clip_adapter_version")!=ADAPTER_VERSION:raise a.ContractError("explicit clip-v2 selector required")
    master=validate(k);g=Geometry();cx,cy=k['image_center_xy'];bk=k['back'];base=bk['rear_z_mm'];room=wkt.loads(k['room_wkt']);proj=projection(k)
    clip=exact_components_clip(g,proj,base-.1,12,clip_evidence_dir)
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

