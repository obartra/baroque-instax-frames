#!/usr/bin/env python3
"""Finite white-stock proof from a sound SUBSET of actual nominal native slabs.

All cached complete group footprints/positive commands remain inventoried.
A per-view proof-box intersects each footprint (a subset of real nominal stock),
then XY-first prism projection is added in deterministic ascending group order.
The view stops once every nominal-stock white ray is covered. Omitted groups,
partial stress evidence and every remaining gap are explicit. Never full-shadow,
physical opacity, calibrated bead spread, picture visibility or print approval.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,time
import numpy as np,shapely
from shapely.geometry import box
from frame_native_oblique_film_mask import binding,checked,camera,project_plane,stock_white,validate_config
from frame_native_full_slab_film_mask import directed_sweep
from frame_native_xy_first_slab_projection import xy_sweep_parameters


def validate_nominal_contract(k):
    """Fail closed before any geometry: a nominal target cannot be vacuous."""
    nominal=k['nominal_thickness_mm'];probes=k['thickness_probes_mm']
    numeric=lambda x:type(x) in (int,float) and np.isfinite(x)
    if not numeric(nominal) or not probes or any(not numeric(t) for t in probes):
        raise ValueError('Finite explicit nominal thickness and probes required.')
    if len(set(probes))!=len(probes) or sum(t==nominal for t in probes)!=1:
        raise ValueError('Nominal thickness must occur exactly once; probes must be unique.')
    if not k['poses'] or not k['views']:
        raise ValueError('Nonempty nominal pose and view sets required.')
    expected=k['expected_nominal_case_count']
    if type(expected) is not int or expected<=0 or expected!=len(k['poses'])*len(k['views']):
        raise ValueError('Expected nominal case count must equal positive view-times-pose count.')
    return expected


def require_nominal_target(whites,expected_per_view):
    if type(expected_per_view) is not int or expected_per_view<=0 or len(whites)!=expected_per_view:
        raise ValueError('Missing nominal per-view cases.')
    if any(w.is_empty or not w.is_valid or not w.area>0 for w in whites):
        raise ValueError('Every nominal white target must be valid and nonempty with positive area.')
    target=shapely.union_all(whites)
    if target.is_empty or not target.is_valid or not target.area>0:
        raise ValueError('Nominal union white target must be nonempty and valid.')
    return target


def proof_box(target,bottom,top,u,v):
    """Declared subset-selection box; not an invented opaque enclosure.

    In real arithmetic the inverse image of the complete target AABB at both
    slab endpoints bounds every XY point whose slab projects into target.
    Floating inward rounding could omit useful occlusion, never add stock:
    the selected footprint is ALWAYS an intersection with original real ink.
    """
    A=np.array([[u[0],u[1]],[v[0],v[1]]]);b=np.array([u[2],v[2]])
    x0,y0,x1,y1=target.bounds
    uv=np.array([[x,y] for x in (x0,x1) for y in (y0,y1)])
    xy=np.concatenate([np.linalg.solve(A,(uv-b*z).T).T for z in (bottom,top)])
    return box(*np.min(xy,axis=0),*np.max(xy,axis=0))


def run(config,output):
    if output.exists():raise ValueError('Preserve prior evidence.')
    k=json.loads(config.read_text());expected_nominal=validate_nominal_contract(k);validate_config({**k,'declared_TOPs_mm':[.2]})
    if k['method']!='DETERMINISTIC_SUBSET_NOMINAL_WHITE_TARGET_COVERAGE':raise ValueError('Wrong proof scope.')
    for dep in k['producer_dependencies']:checked(dep)
    inputs={key:binding(checked(k[key])) for key in ('saved_groups_manifest','source_optical_config','coordinate_and_seat_evidence')}
    source=json.loads(Path(inputs['source_optical_config']['path']).read_text())
    for key in ('room_mm','sheet_xy_mm','image_xy_mm','sheet_center_xy','image_center_xy','poses','views','thickness_probes_mm','epsilon_floor_controls_mm'):
        if source[key]!=k[key]:raise ValueError('Changed optical contract '+key)
    if source.get('floor_z_mm',source.get('floor_z'))!=k['floor_z_mm']:raise ValueError('Changed installed floor.')
    manifest=json.loads(gzip.decompress(Path(inputs['saved_groups_manifest']['path']).read_bytes()))
    for item in manifest['evidence_bindings']:checked(item)
    groups=manifest['groups'];rowids=[];polys=[]
    for row in groups:
        rowids.extend(row['command_ids']);p=checked(row['footprint']);polys.append(shapely.from_wkb(gzip.decompress(p.read_bytes())))
    if sorted(rowids)!=list(range(manifest['actual_positive_command_count'])):raise ValueError('Incomplete or duplicate positive inventory.')
    if [(r['TOP_native_mm'],r['HEIGHT_actual_mm'])for r in groups]!=sorted(set((r['TOP_native_mm'],r['HEIGHT_actual_mm'])for r in groups)):raise ValueError('Groups not in deterministic exact ascending order.')
    output.mkdir(parents=True,exist_ok=False)
    def save(name,g):
        raw=shapely.to_wkb(g);p=output/(name+'.wkb.gz');p.write_bytes(gzip.compress(raw,mtime=0));return {**binding(p),'uncompressed_WKB_sha256':hashlib.sha256(raw).hexdigest(),'valid':bool(g.is_valid),'empty':bool(g.is_empty),'type':g.geom_type,'area_mm2':float(g.area),'bounds':list(g.bounds)if not g.is_empty else[]}
    provenance={'config':binding(config),'producer_dependencies':k['producer_dependencies'],'inputs':inputs,'gcode_sha256':manifest['gcode_sha256'],'actual_positive_command_count':manifest['actual_positive_command_count'],'all_group_count':len(groups),'all_positive_command_inventory_complete':True}
    (output/'FROZEN-INPUTS.json').write_text(json.dumps(provenance,indent=2)+'\n')
    # Cheap complete group/view AFFINE preflight occurs before any sweep/union.
    # Risks are not repaired. Original invalid footprints are omitted. An invalid
    # unswept projection can still be handled by the sound XY-first order.
    preflight=[]
    for vi,(name,e,az) in enumerate(k['views']):
        eye,u,v=camera(e,az)
        for row,p in zip(groups,polys):
            item={'group_id':row['group_id'],'view':name,'original_valid':bool(p.is_valid)}
            if p.is_valid:
                raw=project_plane(p,row['bottom_installed_mm'],u,v);item['unswept_affine_valid']=bool(raw.is_valid)
                if not raw.is_valid:item.update(reason=shapely.is_valid_reason(raw),raw_invalid=save('PREFLIGHT-'+str(vi)+'-'+str(row['group_id']),raw))
            preflight.append(item)
    (output/'ALL-GROUP-VIEW-AFFINE-PREFLIGHT.json').write_text(json.dumps({'scope':'Risk screen, not a computed swept projection or blanket PASS.','rows':preflight},indent=2)+'\n')
    print('All-group/view affine preflight complete',len(preflight),flush=True)
    max_top=max([k['floor_z_mm']+p[2]+t for p in k['poses'] for t in k['thickness_probes_mm']]+[k['floor_z_mm']+e+.0001 for e in k['epsilon_floor_controls_mm']])
    cases=[];controls=[];views=[]
    for vi,(name,e,az) in enumerate(k['views']):
        eye,u,v=camera(e,az);stock_cases=[]
        def stock(t,p,eps=0):return stock_white(np.asarray(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2]+eps,t,u,v)
        for t in k['thickness_probes_mm']:
            for p in k['poses']:
                white,image,sil=stock(t,p);stock_cases.append((t,p,white,image))
        nominal_whites=[white for t,p,white,image in stock_cases if t==k['nominal_thickness_mm']]
        nominal_target=require_nominal_target(nominal_whites,len(k['poses']))
        # Full white+image target domain binds all declared probes, including
        # stress and epsilon controls. It selects real ink subsets only.
        domain_items=[g for t,p,w,im in stock_cases for g in(w,im)]
        for eps in k['epsilon_floor_controls_mm']:domain_items.extend(stock(.0001,[0,0,0],eps)[:2])
        domain=shapely.union_all(domain_items);coverage=shapely.GeometryCollection();omitted=[];used=[];stop=None
        for gi,(row,p) in enumerate(zip(groups,polys)):
            gid=row['group_id'];bottom,top=row['bottom_installed_mm'],row['top_installed_mm']
            if nominal_target.difference(coverage).is_empty:
                stop=gi;omitted.extend({'group_id':r['group_id'],'reason':'NOMINAL_WHITE_TARGET_ALREADY_COVERED'}for r in groups[gi:]);break
            if not p.is_valid:omitted.append({'group_id':gid,'reason':'ORIGINAL_FOOTPRINT_INVALID'});continue
            if not bottom>max_top:omitted.append({'group_id':gid,'reason':'WHOLE_SLAB_NOT_STRICTLY_ABOVE_ALL_TESTED_STOCK'});continue
            try:
                clip=proof_box(domain,bottom,top,u,v);subset=p.intersection(clip)
                if not subset.is_valid:raise ValueError('Proof-box ink intersection invalid.')
                if subset.is_empty:omitted.append({'group_id':gid,'reason':'PROOF_BOX_INTERSECTION_EMPTY'});continue
                delta,num=xy_sweep_parameters(bottom,top,u,v,max_top);swept=directed_sweep(subset,delta)
                if not swept.is_valid:raise ValueError('XY sweep invalid.')
                projected=project_plane(swept,bottom,u,v)
                if not projected.is_valid:raise ValueError('XY-first affine projection invalid.')
                contribution=projected.intersection(domain)
                if not contribution.is_valid:raise ValueError('Projected target intersection invalid.')
                candidate=coverage.union(contribution)
                if not candidate.is_valid:raise ValueError('Subset coverage union invalid.')
            except (shapely.errors.GEOSException,ValueError) as error:
                # No partially failed result is allowed into coverage. Omitting
                # this entire contribution can only make proof incomplete.
                omitted.append({'group_id':gid,'reason':'OMITTED_NUMERICAL_GEOMETRY_FAILURE','error':str(error)});continue
            coverage=candidate;used.append({'group_id':gid,'proof_box_bounds':list(clip.bounds),'selected_ink_area_mm2':float(subset.area),'projection_area_mm2':float(projected.area),'target_contribution_mm2':float(contribution.area),'remaining_nominal_white_mm2':float(nominal_target.difference(coverage).area),'remaining_nominal_white_empty':bool(nominal_target.difference(coverage).is_empty)})
        vrow={'view':name,'nominal_cases_evaluated':len(nominal_whites),'nominal_target_nonempty':not nominal_target.is_empty,'eye':eye.tolist(),'u':u.tolist(),'v':v.tolist(),'full_target_domain':save('VIEW-'+str(vi)+'-DOMAIN',domain),'nominal_white_target':save('VIEW-'+str(vi)+'-NOMINAL-WHITE',nominal_target),'subset_occluder':save('VIEW-'+str(vi)+'-SUBSET-OCCLUDER',coverage),'used_groups':used,'omitted_groups':omitted,'early_stop_group_index':stop,'nominal_white_complete':bool(nominal_target.difference(coverage).is_empty)};views.append(vrow)
        def evaluate(t,p,w,im,control=None,eps=0):
            gap=w.difference(coverage);prefix=('CASE-'if control is None else'CONTROL-')+str(vi)+'-'+str(len(cases)if control is None else len(controls))
            return {'view':name,'thickness_mm':t,'pose_dx_dy_dz_mm':p,'epsilon_floor_mm':eps,'control':control,'nominal_stock':t==k['nominal_thickness_mm']and control is None,'white':save(prefix+'-WHITE',w),'uncovered_by_sound_subset':save(prefix+'-UNCOVERED',gap),'white_coverage_complete':bool(gap.is_empty),'subset_image_occlusion_lower_bound_mm2':float(im.intersection(coverage).area),'image_visibility_not_established':True}
        for t,p,w,im in stock_cases:cases.append(evaluate(t,p,w,im))
        for eps in k['epsilon_floor_controls_mm']:
            w,im,_=stock(.0001,[0,0,0],eps);controls.append(evaluate(.0001,[0,0,0],w,im,'positive_floor_epsilon',eps))
        w,_,_=stock(k['nominal_thickness_mm'],[0,0,0]);controls.append({'view':name,'control':'enclosure_removed_expected_exposure','exposure_detected':not w.is_empty,'white':save('REMOVED-'+str(vi),w)})
        print('View',name,'nominal complete',vrow['nominal_white_complete'],'used',len(used),'omitted',len(omitted),flush=True)
    summary=[]
    for t in k['thickness_probes_mm']:
        rows=[r for r in cases if r['thickness_mm']==t];summary.append({'thickness_mm':t,'nominal_stock':t==k['nominal_thickness_mm'],'cases':len(rows),'cases_with_nonempty_uncovered':sum(not r['white_coverage_complete']for r in rows),'all_empty':all(r['white_coverage_complete']for r in rows),'proof_scope':'sound opaque subset sufficient coverage only; any nonempty gap can still be blocked by omitted real stock'})
    nominal_rows=[r for r in cases if r['nominal_stock']]
    if len(nominal_rows)!=expected_nominal or len(views)!=len(k['views']):raise ValueError('Actual nominal case/view inventory differs from frozen expected count.')
    passed=(len(nominal_rows)==expected_nominal and expected_nominal>0 and
      all(r['nominal_white_complete'] and r['nominal_target_nonempty'] and r['nominal_cases_evaluated']==len(k['poses']) for r in views) and
      all(r['white_coverage_complete'] for r in nominal_rows) and all(r.get('exposure_detected',True)for r in controls))
    report={'decision':'PASS_FINITE_NOMINAL_STOCK_WHITE_TARGET_COVERAGE_BY_SOUND_NATIVE_SUBSET'if passed else'INCOMPLETE_FINITE_NOMINAL_WHITE_TARGET_PROOF',**provenance,'views':views,'cases':cases,'controls':controls,'summary_by_thickness':summary,'expected_nominal_cases':expected_nominal,'nominal_cases':len(nominal_rows),'cases_total':len(cases),'limitations':['Sufficient subset proof, NOT full-front shadows: omitted actual stock can only increase masking.','Every actual positive command is inventoried; no bad-ring repair, snapping, buffering, dropped native input or gap waiver.','Proof-box and target intersections retain only a subset of actual nominal prism stock. Floating inward selection can lose proof strength, never add nominal stock.','No image visibility percentage is established by a subset-occlusion lower bound; source appearance/complete image optics remain separate.','Nominal1.16mm stock and thin stress probes are separate; stress failures or incomplete subset shadows do not authorize layout/source/native changes.','All raw nonempty uncovered regions retained, no area cutoff. No calibrated physical opacity, bead spread, seating/play, perspective or all-angle guarantee.','Independent parser/readback, source anatomy, fit, ordered roots and physical acceptance remain separate.'],'print_authorized':False}
    (output/'REPORT.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=run(a.config.resolve(),a.output.resolve());print(r['decision'])
