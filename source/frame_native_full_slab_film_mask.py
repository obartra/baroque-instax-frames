#!/usr/bin/env python3
"""Finite orthographic white-stock coverage by ALL actual-native nominal slabs.

Every exact (TOP, HEIGHT) group uses the union of its complete Q12 command
capsules, extruded through its actual commanded slab. The polygon prism's
projection is a directed sweep of its two end sections and EVERY boundary
edge, including holes. No hull of a polyline, complete polygon or course.
Only whole slabs strictly above every tested stock point are eligible.
This is nominal commanded geometry, never calibrated physical opacity.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,math
import numpy as np
import shapely
from shapely.affinity import translate
from frame_native_oblique_film_mask import binding,checked,camera,project_plane,stock_white,validate_config
from frame_native_parent_contacts import validate as validate_paths


def polygon_rings(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':
        yield g.exterior
        yield from g.interiors
    elif g.geom_type in ('MultiPolygon','GeometryCollection'):
        for child in g.geoms:yield from polygon_rings(child)
    else:raise ValueError('Nominal capsule footprint must contain only polygons.')


def directed_sweep(poly,delta):
    """Exact set construction P+[0,d] by endcaps and complete boundary sweeps.

    Convex hull is used ONLY for each SINGLE straight boundary edge swept by
    d; that four-point set is a parallelogram (or a valid line/point). Its hull
    never contains a region outside that one edge's physical sweep. Holes and
    nonconvex bays are never globally hulled or closed.
    """
    d=np.asarray(delta,float)
    if d.shape!=(2,) or not np.isfinite(d).all() or not poly.is_valid:raise ValueError('Invalid sweep geometry.')
    if np.array_equal(d,[0.,0.]):return poly
    edge_sets=[]
    for ring in polygon_rings(poly):
        coords=np.asarray(ring.coords)
        a,b=coords[:-1],coords[1:]
        edge_sets.append(np.stack([a,b,b+d,a+d],axis=1))
    if not edge_sets:return poly
    quads=shapely.convex_hull(shapely.multipoints(np.concatenate(edge_sets,axis=0)))
    return shapely.union_all(np.concatenate([np.asarray([poly,translate(poly,xoff=d[0],yoff=d[1])],object),quads]))


def project_slab(poly,bottom,top,u,v,stock_top):
    if not all(math.isfinite(z) for z in (bottom,top,stock_top)) or not bottom<top:raise ValueError('Invalid actual slab.')
    if not bottom>stock_top:raise ValueError('Whole actual slab must be strictly above every stock point.')
    at_bottom=project_plane(poly,bottom,u,v)
    return directed_sweep(at_bottom,[(top-bottom)*u[2],(top-bottom)*v[2]])


def run(config,output):
    if output.exists():raise ValueError('Preserve earlier evidence.')
    k=json.loads(config.read_text());validate_config({**k,'declared_TOPs_mm':[.2]})
    if k['course_scope']!='ALL_ACTUAL_POSITIVE_TOP_HEIGHT_GROUPS':raise ValueError('All actual courses required.')
    items=('actual_paths','parse_audit','source_optical_config','coordinate_and_seat_evidence')
    for item in k['producer_dependencies']:checked(item)
    inputs={name:binding(checked(k[name])) for name in items}
    for i,item in enumerate(k.get('additional_evidence',[])):inputs['additional_'+str(i)]=binding(checked(item))
    source=json.loads(Path(inputs['source_optical_config']['path']).read_text())
    for key in ('room_mm','sheet_xy_mm','image_xy_mm','sheet_center_xy','image_center_xy','poses','views','thickness_probes_mm','epsilon_floor_controls_mm'):
        if source[key]!=k[key]:raise ValueError('Changed stock/view contract '+key)
    if source.get('floor_z_mm',source.get('floor_z'))!=k['floor_z_mm']:raise ValueError('Changed installed floor.')
    a=dict(np.load(inputs['actual_paths']['path'],allow_pickle=False));validate_paths(a);n=len(a['line'])
    for key in ('height','volume'):
        if key not in a or a[key].shape!=(n,) or not np.isfinite(a[key]).all() or np.any(a[key]<=0):raise ValueError('Actual positive '+key+' required.')
    audit=json.loads(Path(inputs['parse_audit']['path']).read_text());tr=np.asarray(k['native_to_installed_translation_mm'],float)
    # Include the declared positive floor-epsilon controls in depth eligibility.
    all_stock_tops=[k['floor_z_mm']+p[2]+t for p in k['poses'] for t in k['thickness_probes_mm']]
    all_stock_tops.extend(k['floor_z_mm']+eps+.0001 for eps in k['epsilon_floor_controls_mm'])
    max_stock_top=max(all_stock_tops)
    output.mkdir(parents=True,exist_ok=False)
    deps=[Path(__file__),Path(__file__).with_name('frame_native_oblique_film_mask.py'),Path(__file__).with_name('frame_native_parent_contacts.py')]
    provenance={'config':binding(config),'producers':[binding(p) for p in deps],'inputs':inputs}
    (output/'FROZEN-INPUTS.json').write_text(json.dumps(provenance,indent=2)+'\n')
    def savegeom(name,g):
        raw=shapely.to_wkb(g);p=output/(name+'.wkb.gz');p.write_bytes(gzip.compress(raw,mtime=0))
        return {**binding(p),'encoding':'gzip of exact WKB','uncompressed_WKB_sha256':hashlib.sha256(raw).hexdigest(),'geom_type':g.geom_type,'empty':bool(g.is_empty),'area_mm2':float(g.area),'bounds':list(g.bounds) if not g.is_empty else []}
    # Enumerate exact command TOP/HEIGHT pairs, preserving every positive row.
    keys=np.column_stack([a['z'],a['height']]);unique=np.unique(keys,axis=0)
    groups=[];geometries=[];seen=np.zeros(n,dtype=bool)
    for gi,(top,height) in enumerate(unique):
        ids=np.flatnonzero((a['z']==top)&(a['height']==height));seen[ids]=True
        bottom=float(top-height+tr[2]);installed_top=float(top+tr[2]);eligible=bottom>max_stock_top
        row={'group_id':gi,'TOP_native_mm':float(top),'HEIGHT_actual_mm':float(height),'bottom_installed_mm':bottom,'top_installed_mm':installed_top,'eligible_whole_slab':bool(eligible),'positive_commands':len(ids),'command_ids':ids.tolist(),'first_line':int(a['line'][ids[0]]),'last_line':int(a['line'][ids[-1]])}
        lines=[shapely.LineString(a['points'][a['offset'][i]:a['offset'][i+1]]+tr[:2]) for i in ids]
        ink=shapely.union_all(shapely.buffer(lines,a['width'][ids]/2,quad_segs=12))
        if not ink.is_valid:raise ValueError('Invalid whole group ink; no repair permitted.')
        row['full_footprint']=savegeom('GROUP-'+str(gi),ink);groups.append(row);geometries.append(ink)
        print('Group',gi,float(top),float(height),len(ids),'eligible',eligible,flush=True)
    if not seen.all() or sum(r['positive_commands'] for r in groups)!=n:raise AssertionError('Incomplete positive-command inventory.')
    cases=[];controls=[];views=[]
    for vi,(name,e,az) in enumerate(k['views']):
        eye,u,v=camera(e,az)
        projected=[]
        for row,ink in zip(groups,geometries):
            if row['eligible_whole_slab']:projected.append(project_slab(ink,row['bottom_installed_mm'],row['top_installed_mm'],u,v,max_stock_top))
        occ=shapely.union_all(projected)
        views.append({'name':name,'eye':eye.tolist(),'u':u.tolist(),'v':v.tolist(),'full_eligible_slab_projection':savegeom('VIEW-'+str(vi)+'-OCCLUDER',occ)})
        def evaluate(t,p,eps=0,control=None):
            white,image,_=stock_white(np.asarray(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2]+eps,t,u,v)
            missing=white.difference(occ);idx=len(cases) if control is None else len(controls);prefix=('CASE-' if control is None else 'CONTROL-')+str(vi)+'-'+str(idx)
            return {'view':name,'elevation':e,'azimuth':az,'thickness_mm':t,'pose_dx_dy_dz_mm':p,'epsilon_floor_mm':eps,'control':control,'white':savegeom(prefix+'-WHITE',white),'uncovered':savegeom(prefix+'-UNCOVERED',missing),'nominal_white_coverage_complete':bool(missing.is_empty),'image_projected_mm2':float(image.area),'image_occluded_mm2':float(image.intersection(occ).area),'image_unoccluded_mm2':float(image.difference(occ).area)}
        for t in k['thickness_probes_mm']:
            for p in k['poses']:cases.append(evaluate(t,p))
        for eps in k['epsilon_floor_controls_mm']:controls.append(evaluate(.0001,[0,0,0],eps,'positive_floor_epsilon'))
        white,_,_=stock_white(k['sheet_center_xy'],k['sheet_xy_mm'],k['image_center_xy'],k['image_xy_mm'],k['floor_z_mm'],k['thickness_probes_mm'][0],u,v)
        controls.append({'view':name,'control':'enclosure_removed_expected_exposure','exposure_detected':not white.is_empty,'white':savegeom('REMOVED-'+str(vi),white)})
        print('Complete view',name,flush=True)
    summaries=[]
    for thickness in k['thickness_probes_mm']:
        rows=[r for r in cases if r['thickness_mm']==thickness]
        summaries.append({'thickness_mm':thickness,'cases':len(rows),'cases_with_nonempty_uncovered':sum(not r['nominal_white_coverage_complete'] for r in rows),'all_empty':all(r['nominal_white_coverage_complete'] for r in rows),'scope_label':k['thickness_scope_labels'][str(thickness)]})
    success=all(r['nominal_white_coverage_complete'] for r in cases) and all(r.get('nominal_white_coverage_complete',r.get('exposure_detected',False)) for r in controls)
    report={'decision':'PASS_FULL_ELIGIBLE_FRONT_NOMINAL_SLAB_FINITE_MASK_ONLY' if success else 'INCOMPLETE_FULL_FRONT_NOMINAL_SLAB_MASK_PROOF',**provenance,'gcode_sha256':audit['gcode_sha256'],'actual_positive_commands':n,'actual_course_count':len(np.unique(a['z'])),'exact_TOP_HEIGHT_group_count':len(groups),'maximum_tested_stock_Z_mm':max_stock_top,'groups':groups,'views':views,'cases':cases,'controls':controls,'summary_by_thickness':summaries,'cases_total':len(cases),'all_positive_commands_inventoried':bool(seen.all()),'omitted_below_or_straddling_stock_group_ids':[r['group_id'] for r in groups if not r['eligible_whole_slab']],
      'limits':['Whole exact TOP/HEIGHT groups, complete positive commands and complete Q12 footprints; no ROI, area cutoff, repair, gap filling or course/polyline hull.','Prism projection sweeps all exterior/interior boundary edges and both end sections; only single straight-edge parallelograms use convex hull.','Nominal constant-width commanded slabs are not measured physical opacity, bead spread or deposited cross sections.','Entirely-above-stock eligible slabs only; all other groups and whole matching back conservatively omitted.','All nonempty uncovered geometries retained exactly as losslessly compressed WKB. Empty floating-point differences are bounded digital evidence, not mathematical exact arithmetic.','Finite orthographic views/stock probes/play poses only; no perspective, all-angle, physical fit/root/appearance or independent approval.','Nominal stock and deliberately thin stress probes are reported separately; stress failure never authorizes enlargement, cropping or additional material.'], 'print_authorized':False}
    (output/'REPORT.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=run(a.config.resolve(),a.output.resolve());print(r['decision'])
