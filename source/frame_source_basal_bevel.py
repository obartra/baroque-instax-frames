#!/usr/bin/env python3
"""Configured source-only basal-bevel intake and conditional single subtraction.

No functional frame, vertex warp, first-upward-facet protection, or approval.
All owner and protected plans are explicit in a bound source-specific contract.
"""
from pathlib import Path
import argparse,hashlib,json,math,time,resource
import numpy as np
import shapely
from shapely import wkt
from shapely.geometry import Polygon,LineString
from manifold3d import Manifold,Mesh64,OpType
import trimesh

def binding(p):
    p=Path(p).resolve();return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def checked(q):
    assert binding(q['path'])==q,'Changed input';return Path(q['path'])
def info(p):return dict(empty=bool(p.is_empty),area_mm2=float(p.area),bounds=list(p.bounds)if not p.is_empty else None,wkt=p.wkt)
def polygons(p):return list(p.geoms)if hasattr(p,'geoms')else([]if p.is_empty else[p])
def ex(p,z,h):
    ms=[]
    for q in polygons(p):
        if q.is_empty:continue
        assert q.geom_type=='Polygon'and q.is_valid
        m=trimesh.creation.extrude_polygon(q,h,engine='earcut');v=np.array(m.vertices);v[:,2]+=z
        ms.append(Manifold(Mesh64(v,np.asarray(m.faces,dtype=np.uint64))))
    return Manifold.batch_boolean(ms,OpType.Add)if ms else Manifold()
def plan(cs):
    raw=[np.asarray(c)for c in cs.to_polygons()];p=Polygon()
    assert all(Polygon(c).is_valid for c in raw),'Invalid exact projected/section contour; no repair allowed'
    for c in raw:p=p.symmetric_difference(Polygon(c))
    assert p.is_valid
    return p
def triangulate(domain,max_edge):
    vs=[];fs=[]
    for p in polygons(domain):
        xy,tri=trimesh.creation.triangulate_polygon(p,engine='earcut');off=len(vs);vs.extend(xy.tolist());fs.extend((tri+off).tolist())
    v=np.asarray(vs,float);f=np.asarray(fs,dtype=np.int64);boundary=np.ones(len(v),bool);history=[]
    signed=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    assert not np.any(signed==0),'Literal zero planar triangle retained as construction failure'
    flip=signed<0;f[flip]=f[flip][:,[0,2,1]]
    # Conforming shared-edge refinement: one fixed edge-length criterion, not
    # a geometry/angle/skin search. Each split edge has one shared midpoint.
    for iteration in range(20):
        es=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
        edges,inv,counts=np.unique(es,axis=0,return_inverse=True,return_counts=True)
        lengths=np.linalg.norm(v[edges[:,1]]-v[edges[:,0]],axis=1);selected=np.flatnonzero(lengths>max_edge)
        history.append(dict(iteration=iteration,vertices=len(v),faces=len(f),max_edge_mm=float(lengths.max()),split_edges=len(selected)))
        if not len(selected):return v,f,boundary,history
        mids=(v[edges[selected,0]]+v[edges[selected,1]])/2
        midid=np.full(len(edges),-1,dtype=np.int64);midid[selected]=np.arange(len(v),len(v)+len(selected));v=np.vstack([v,mids]);boundary=np.r_[boundary,counts[selected]==1]
        byface=midid[inv.reshape(3,len(f)).T];out=[]
        for (a,b,c),(ab,bc,ca)in zip(f,byface):
            flags=(ab>=0,bc>=0,ca>=0);n=sum(flags)
            if n==0:out.append([a,b,c])
            elif n==3:out.extend([[a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]])
            elif n==1:
                if flags[0]:out.extend([[a,ab,c],[ab,b,c]])
                elif flags[1]:out.extend([[b,bc,a],[bc,c,a]])
                else:out.extend([[c,ca,b],[ca,a,b]])
            else:
                if not flags[2]:out.extend([[ab,b,bc],[a,ab,bc],[a,bc,c]])
                elif not flags[0]:out.extend([[bc,c,ca],[b,bc,ca],[b,ca,a]])
                else:out.extend([[ca,a,ab],[c,ca,ab],[c,ab,b]])
        f=np.asarray(out,dtype=np.int64)
        if len(f)>3000000:raise RuntimeError('Fixed planar refinement exceeds3M face cap; no retry')
    raise RuntimeError('Conforming refinement cap reached; no retry')
def closed_field(xy,f,z,bottom):
    n=len(xy);vertices=np.vstack([np.c_[xy,z],np.c_[xy,np.full(n,bottom)]])
    top=f;bottomfaces=f[:,[0,2,1]]+n
    es=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);canonical=np.sort(es,axis=1);u,inv,counts=np.unique(canonical,axis=0,return_inverse=True,return_counts=True);outer=es[counts[inv]==1]
    side=np.vstack([np.c_[outer[:,0],outer[:,0]+n,outer[:,1]+n],np.c_[outer[:,0],outer[:,1]+n,outer[:,1]]])
    return Manifold(Mesh64(vertices,np.asarray(np.vstack([top,bottomfaces,side]),dtype=np.uint64)))
def emit(O,name,m):
    mm=m.to_mesh64();p=O/(name+'.npz');np.savez_compressed(p,vertices=np.asarray(mm.vert_properties)[:,:3],faces=np.asarray(mm.tri_verts))
    return dict(**binding(p),empty=bool(m.is_empty()),faces=m.num_tri(),volume_mm3=float(m.volume()),bounds_mm=m.bounding_box()if not m.is_empty()else None,component_signed_volumes_mm3=[float(q.volume())for q in m.decompose()])
def run(config):
    config=Path(config).resolve();k=json.load(open(config));assert binding(__file__)==k['producer'];O=Path(k['output_directory']);O.mkdir(exist_ok=False);start=time.monotonic();events=[]
    def mark(stage,**kw):
        events.append(dict(stage=stage,seconds=time.monotonic()-start,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,**kw));(O/'PROGRESS.json').write_text(json.dumps(events,indent=2)+'\n');print(json.dumps(events[-1]),flush=True)
    for q in k['bindings']:checked(q)
    decl=json.load(open(checked(k['anatomical_declaration'])));source=checked(k['source'])
    with np.load(source,allow_pickle=False)as data:v,f=np.asarray(data['vertices']),np.asarray(data['faces'])
    src=Manifold(Mesh64(v,np.asarray(f,dtype=np.uint64)));assert str(src.status())=='Error.NoError';bed=float(v[:,2].min());canonical=src.to_mesh64();mark('all-raw-source-faces-imported',raw_vertices=len(v),raw_faces=len(f),canonical_vertices=len(canonical.vert_properties),canonical_faces=len(canonical.tri_verts),bed_mm=bed)
    owners=shapely.union_all([Polygon(q)for q in decl['complete_peripheral_basal_retirement_owner_regions'].values()]);cores=shapely.union_all([Polygon(q)for q in decl['full_height_protected_anatomical_core_regions'].values()]);rail=wkt.loads(k['quiet_rail_plan_wkt']);routes={n:LineString(p).buffer(k['route_width_mm']/2,cap_style=1,join_style=1)for n,p in decl['routes'].items()};route_union=shapely.union_all(list(routes.values()))
    footprint=plan(src.slice(bed+k['basal_plane_offset_mm']));eroded=footprint.buffer(-k['basal_inset_mm']);protected=shapely.union_all([cores,rail,route_union,eroded]);domain=owners.difference(protected);assert domain.is_valid and not domain.is_empty
    (O/'EXACT-PLANAR-OWNERSHIP.json').write_text(json.dumps(dict(owners=info(owners),cores=info(cores),quiet_rail=info(rail),routes={n:info(p)for n,p in routes.items()},source_basal_footprint=info(footprint),eroded_basal_stock=info(eroded),retained_union=info(protected),actual_cutter_domain=info(domain)),indent=2)+'\n');mark('complete-source-owned-plans-frozen',domain_area_mm2=domain.area)
    xy,tri,boundary,refinements=triangulate(domain,k['field_max_edge_mm']);mark('conforming-cutter-plan-triangulated',vertices=len(xy),faces=len(tri))
    pts=shapely.points(xy);slope=math.tan(math.radians(k['angle_above_bed_deg']));distance=np.minimum.reduce([shapely.distance(pts,protected),shapely.distance(pts,owners.boundary),np.full(len(xy),k['basal_inset_mm'])]);height=slope*distance;height[boundary]=0
    e1=xy[tri[:,1]]-xy[tri[:,0]];e2=xy[tri[:,2]]-xy[tri[:,0]];d1=height[tri[:,1]]-height[tri[:,0]];d2=height[tri[:,2]]-height[tri[:,0]];det=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];assert np.all(det>0)
    gx=(d1*e2[:,1]-d2*e1[:,1])/det;gy=(e1[:,0]*d2-e2[:,0]*d1)/det;raw_gradient=np.hypot(gx,gy);scale=min(1.,slope/float(raw_gradient.max()))*(1-8*np.finfo(float).eps);height*=scale
    d1=height[tri[:,1]]-height[tri[:,0]];d2=height[tri[:,2]]-height[tri[:,0]];actual_gradient=np.hypot((d1*e2[:,1]-d2*e1[:,1])/det,(e1[:,0]*d2-e2[:,0]*d1)/det)
    np.savez_compressed(O/'EXACT-CUTTER-FIELD.npz',xy=xy,triangles=tri,boundary_vertices=boundary,cut_top_mm=bed+height,raw_continuous_height_mm=slope*distance,actual_triangle_gradient=actual_gradient)
    field=dict(continuous_angle_deg=k['angle_above_bed_deg'],raw_interpolated_max_gradient=float(raw_gradient.max()),deterministic_pre_guard_interpolation_scale=float(scale),actual_max_triangle_gradient=float(actual_gradient.max()),actual_max_triangle_angle_deg=math.degrees(math.atan(float(actual_gradient.max()))),max_cut_above_bed_mm=float(height.max()),upper_bound_mm=slope*k['basal_inset_mm'],all_domain_boundary_heights_exact_bed=bool(np.all(height[boundary]==0)),refinement_history=refinements,method='One analytic interpolation-normalization before source/skin outcomes; no trial, width, angle or skin search. All owner/protected boundary vertices exactlysourcebed.')
    cut=closed_field(xy,tri,bed+height,bed-.5);raise_cut=closed_field(xy,tri,bed+height+k['minimum_upper_skin_mm'],bed-.5);assert str(cut.status())=='Error.NoError'and str(raise_cut.status())=='Error.NoError'
    cutter=emit(O,'Literal-Complete-Peripheral-Basal-Cutter',cut);raised=emit(O,'Literal-Upper-Skin-Height-Test-Cutter',raise_cut);mark('one-closed-cutter-frozen',**field)
    removed=src^cut;assert str(removed.status())=='Error.NoError';removedref=emit(O,'Actual-Proposed-Removed-Basal-Stock',removed);mark('actual-proposed-source-removal-measured',volume_mm3=float(removed.volume()))
    above=src-raise_cut;assert str(above.status())=='Error.NoError';aboveplan=plan(above.project());removedplan=plan(removed.project());uncovered=removedplan.difference(aboveplan)
    skin=dict(minimum_skin_mm=k['minimum_upper_skin_mm'],actual_removed_projection=info(removedplan),actual_source_above_field_plus_skin_projection=info(aboveplan),complete_uncovered_projection=info(uncovered),passed=bool(uncovered.is_empty),proof='At every removedXY, source exists above the exact SAME piecewise-linear cuttertop+1.2. Raised testcutter bottom staysbelow source; its full subtraction/projection usesallsourcefaces. This tests true highest-source material, never first-upward/basal normals. Globaltop-envelope separation is not an anatomical taxonomy/appearanceapproval.')
    guards={}
    for name,p in [('full_named_flower_cores',cores),('whole_recognizable_moulding',rail),('all_fixed_width_anatomical_route_stocks',route_union)]:
        residue=removed^ex(p,bed-.5,20);guards[name]=emit(O,'RAW-guard-'+name,residue)
    outside=removed-ex(owners,bed-.5,20);guards['source_outside_complete_owner_union']=emit(O,'RAW-guard-source-outside-complete-owner-union',outside)
    passed=skin['passed']and all(q['empty']for q in guards.values())and field['actual_max_triangle_gradient']<=slope and field['max_cut_above_bed_mm']<=slope*k['basal_inset_mm']and field['all_domain_boundary_heights_exact_bed']
    report=dict(status='SOURCE_INTAKE_GUARDS_PASS_CONDITIONAL_SOURCE_ONLY_SUBTRACTION'if passed else'SOURCE_INTAKE_GUARD_FAILURE_STOP_NO_CANDIDATE',contract=binding(config),producer=binding(__file__),source=k['source'],source_import=dict(raw_vertices=len(v),raw_faces=len(f),canonical_vertices=len(canonical.vert_properties),canonical_faces=len(canonical.tri_verts),all_raw_faces_submitted=True,prior_literal_import_control=k['literal_import_control'],canonical_changes_not_called_cleanup=True),field=field,cutter=cutter,raised_skin_test_cutter=raised,proposed_removed_stock=removedref,upper_skin_guard=skin,all_complete_source_guards=guards,source_candidate=None,all_components_retained=True,no_area_or_volume_cutoff=True,limits=['Source-only prospect, nofunctionalpair,bedroot/native,snaps,film,material/heat orphysicalapproval','Fullactualneutral/opposedviews requiredifcandidatebuilt; smallerremovedvolume isnotvisualgain','Rawcanonicalimport/Booleanresidues retained; no literal identity claimed from signedvolume'],native_executed=False,print_authorized=False,publication_authorized=False)
    if passed:
        candidate=src-cut;assert str(candidate.status())=='Error.NoError';report['source_candidate']=emit(O,'Source-Only-Complete-Peripheral-Basal-Bevel-UNAPPROVED',candidate);report['literal_candidate_outside_source']=emit(O,'RAW-candidate-outside-source',candidate-src);mark('one-source-only-candidate-built',faces=candidate.num_tri())
    report.update(seconds=time.monotonic()-start,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,progress=events)
    p=O/'SOURCE-INTAKE-AND-CONDITIONAL-PROSPECT-REPORT.json';p.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(json.dumps(dict(report=binding(p),status=report['status'],candidate=report['source_candidate'],skin_uncovered_mm2=uncovered.area,guards={n:q['empty']for n,q in guards.items()},field=field),indent=2),flush=True)
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',required=True,type=Path);run(p.parse_args().config)
