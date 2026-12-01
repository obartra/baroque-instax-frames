"""Select actual FRONT command prisms by unresolved physical WHITE bounds.

Selection boxes never become material. Actual positive geometry uses unchanged
Q12 full-polyline buffers and the qualified actual-HEIGHT project_slab function.
"""
from pathlib import Path
import argparse, gc, hashlib, json, resource, time
import numpy as np
import shapely
from shapely.geometry import Polygon
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_full_slab_film_mask_cached_v2 as cached
from frame_native_oblique_film_mask import camera, stock_white, project_plane

SCHEMA = 'RESIDUAL_ACTUAL_FRONT_COMMAND_POSITIVE_SUBSET_V1'
SUCCESS = {'PROJECTED_QUALIFIED_SELECTED_SLAB', 'REUSED_QUALIFIED_SELECTED_PROJECTION', 'PROJECTED_UNCHANGED_SLAB'}

def signed_box_projection(lo, hi, axes):
    """Outward float64 linear interval sums, for arbitrary signed camera axes."""
    lo, hi, axes = np.asarray(lo, float), np.asarray(hi, float), np.asarray(axes, float)
    m.require(lo.shape == hi.shape and lo.ndim == 2 and lo.shape[1] == 3, 'XYZ box shape')
    m.require(np.isfinite(lo).all() and np.isfinite(hi).all() and np.all(lo <= hi), 'Invalid XYZ box')
    m.require(axes.shape == (2, 3) and np.isfinite(axes).all(), 'Invalid projection axes')
    lower, upper = np.zeros((len(lo), 2)), np.zeros((len(lo), 2))
    for j, axis in enumerate(axes):
        for k, a in enumerate(axis):
            p = np.nextafter((lo[:, k] if a >= 0 else hi[:, k]) * a, -np.inf)
            q = np.nextafter((hi[:, k] if a >= 0 else lo[:, k]) * a, np.inf)
            lower[:, j] = np.nextafter(lower[:, j] + p, -np.inf)
            upper[:, j] = np.nextafter(upper[:, j] + q, np.inf)
    return lower, upper

def fullpoint_boxes(points, offsets, width, top, height, translation):
    """Every actual polyline vertex, not just the two endpoints."""
    points = np.asarray(points, float)
    n = len(width)
    m.require(points.ndim == 2 and points.shape[1] == 2 and np.isfinite(points).all(), 'Actual points')
    m.require(offsets.shape == (n + 1,) and offsets.dtype.kind in 'iu' and offsets[0] == 0 and offsets[-1] == len(points) and np.all(np.diff(offsets) >= 2), 'Actual full polyline offsets')
    for q in (width, top, height):
        m.require(q.shape == (n,) and np.isfinite(q).all() and np.all(q > 0), 'Positive actual native width/TOP/HEIGHT')
    tr = np.asarray(translation, float)
    m.require(tr.shape == (3,) and np.isfinite(tr).all(), 'Installed translation')
    scale = max(1., float(np.abs(points).max()), float(np.abs(tr).max()), float(width.max()), float(top.max()), float(height.max()))
    pad = 64 * np.finfo(float).eps * scale
    installed = points + tr[:2]
    xylo = np.minimum.reduceat(installed, offsets[:-1], axis=0) - width[:, None] / 2 - pad
    xyhi = np.maximum.reduceat(installed, offsets[:-1], axis=0) + width[:, None] / 2 + pad
    lo = np.column_stack([xylo, top - height + tr[2] - pad])
    hi = np.column_stack([xyhi, top + tr[2] + pad])
    return lo, hi, pad

def read_contract(path):
    c = m.read(m.binding(path))
    m.require(c['schema'] == SCHEMA and c['producer'] == m.binding(__file__), 'Wrong selector producer/schema')
    for q in c['dependencies']:
        m.checked(q)
    k, _ = cached.contract(m.checked(c['config']))
    rb = m.read(c['source_readback'])
    m.checked(c['source'])
    m.require(rb['inputs']['source'] == c['source'] and rb['inputs']['paths'] == k['actual_paths'] and rb['inputs']['parse_audit'] == k['parse_audit'], 'Wrong actual source/native readback')
    f, b, p = (m.read(c[q]) for q in ('base_FRONT_report', 'base_FRONT_bank', 'base_paired_report'))
    m.checked(f['producer']); m.checked(b['producer']); m.checked(p['producer'])
    vi = c['view_index']
    m.require(type(vi) is int and 0 <= vi < len(k['views']), 'Wrong view')
    m.require(f['view_index'] == p['view_index'] == vi and f['config'] == p['config'] == c['config'], 'Base subject/view/config mismatch')
    pc = m.read(p['contract'])
    m.require(f['bank'] == pc['front_bank'] == c['base_FRONT_bank'] and p['FRONT_only_source'] == c['base_FRONT_report'], 'Wrong base FRONT lineage')
    m.require(b['config'] == c['config'] and b['source'] == c['source'] and b['source_readback'] == c['source_readback'] and b['inputs']['actual_paths'] == k['actual_paths'], 'Wrong prepared bank source/native lineage')
    proof = p['current_subject_validation_adapter']['subject_contract']
    m.require(proof['front_source_mesh']['sha256'] == c['source']['sha256'] and proof['front_paths'] == k['actual_paths'] and proof['back_source_mesh']['sha256'] == c['back_source']['sha256'] and proof['back_packet'] == c['back_packet'], 'Wrong paired actual source/path owners')
    m.checked(c['back_source']); m.checked(c['back_packet'])
    eye, u, v = camera(*k['views'][vi][1:])
    expected_camera = dict(name=k['views'][vi][0], eye=eye.tolist(), u=u.tolist(), v=v.tolist())
    m.require(all(f['view'][q] == p['view'][q] == val for q, val in expected_camera.items()), 'Wrong base camera')
    m.require(p['pose_semantics'] == 'FRONT_FIXED_BACK_DZ_EQUALS_STOCK_DZ_STOCK_ONLY_XY', 'Wrong paired movement')
    m.require(len(p['cases']) == len(k['poses']) and len(p['controls']) == 3, 'Incomplete required physical cases/controls')
    m.require(c['required_physical_case_indices'] == list(range(len(k['poses']))), 'Incomplete required physical domain declaration')
    for i, q in enumerate(p['cases']):
        m.require(q['thickness_mm'] == 1.16 and q['pose_dx_dy_dz_mm'] == k['poses'][i] and q['control'] is None, 'Required physical case changed')
    # Authenticate the complete existing physical WHITE/difference, not a reduced target.
    for label, rows in [('cases', p['cases']), ('controls', p['controls'][:-1])]:
        for i, row in enumerate(rows):
            pose = k['poses'][i] if label == 'cases' else [0, 0, 0]
            th = 1.16 if label == 'cases' else .0001
            eps = 0 if label == 'cases' else k['epsilon_floor_controls_mm'][i]
            kind = None if label == 'cases' else 'positive_floor_epsilon'
            m.require(row['view'] == k['views'][vi][0] and row['elevation'] == k['views'][vi][1] and row['azimuth'] == k['views'][vi][2] and row['front_dz_mm'] == 0 and row['back_dz_mm'] == pose[2], 'Wrong finite row camera/movement')
            m.require(row['pose_dx_dy_dz_mm'] == pose and row['thickness_mm'] == th and row['epsilon_floor_mm'] == eps and row['control'] == kind, 'Changed physical/control tuple')
            white, image, _ = stock_white(np.asarray(k['sheet_center_xy']) + pose[:2], k['sheet_xy_mm'], np.asarray(k['image_center_xy']) + pose[:2], k['image_xy_mm'], k['floor_z_mm'] + pose[2] + eps, th, u, v)
            occ, missing = m.geom(row['paired_positive_occluder']), m.geom(row['uncovered'])
            m.require(white.wkb == m.geom(row['white']).wkb and white.difference(occ).wkb == missing.wkb and type(row['nominal_white_coverage_complete']) is bool and row['nominal_white_coverage_complete'] == missing.is_empty, 'Wrong loaded full WHITE/base difference')
            m.require(row['image_projected_mm2'] == image.area and row['image_occluded_mm2'] == image.intersection(occ).area and row['image_unoccluded_mm2'] == image.difference(occ).area, 'Wrong loaded base image areas')
    removed = p['controls'][-1]
    white, _, _ = stock_white(k['sheet_center_xy'], k['sheet_xy_mm'], k['image_center_xy'], k['image_xy_mm'], k['floor_z_mm'], 1.16, u, v)
    m.require(removed['control'] == 'enclosure_removed_expected_exposure' and removed['view'] == k['views'][vi][0] and m.geom(removed['white']).wkb == white.wkb and type(removed['exposure_detected']) is bool and removed['exposure_detected'] == (not white.is_empty), 'Changed removed-enclosure control')
    return c, k, f, b, p, eye, u, v

def required_domains(paired, indices):
    domains, refs = [], []
    for i in indices:
        row = paired['cases'][i]; g = m.geom(row['uncovered'])
        m.require(type(row['nominal_white_coverage_complete']) is bool and row['nominal_white_coverage_complete'] == g.is_empty and g.is_valid, 'Wrong physical residual metadata')
        if not g.is_empty:
            domains.append(g); refs.append(dict(case_index=i, missing=row['uncovered'], pose=row['pose_dx_dy_dz_mm']))
    return domains, refs

def represented_groups(f, b):
    rows = f['selected_projection_records']
    m.require(len({q['group_id'] for q in rows}) == len(rows), 'Duplicate base group')
    successful = [q['group_id'] for q in rows if q['status'] in SUCCESS and 'projection' in q]
    m.require(successful == f['group_reconciliation']['projected_group_ids'], 'Base represented group disagreement')
    for q in rows:
        if q['group_id'] not in successful:
            m.require('projection' not in q, 'Unknown base projection cannot be excluded')
            continue
        g = b['groups'][q['group_id']]
        m.require(q['source_footprint'] == g['full_footprint'] and q['bottom_installed_mm'] == g['bottom_installed_mm'] and q['top_installed_mm'] == g['top_installed_mm'], 'Wrong represented footprint/HEIGHT')
        m.geom(q['projection'])
    return successful

def inventory(path, out):
    started = time.monotonic()
    c, k, f, bank, paired, eye, u, v = read_contract(path)
    m.require(not out.exists(), 'Preserve existing inventory'); out.mkdir(parents=True)
    domains, domain_refs = required_domains(paired, c['required_physical_case_indices'])
    m.require(domains, 'No unresolved REQUIRED physical domain; no expansion needed')
    for g in domains:
        shapely.prepare(g)
    domain_bounds = [min(g.bounds[j] for g in domains) for j in (0, 1)] + [max(g.bounds[j] for g in domains) for j in (2, 3)]
    success = represented_groups(f, bank)
    with np.load(m.checked(k['actual_paths']), allow_pickle=False) as data:
        a = {q: data[q] for q in ('points', 'offset', 'z', 'height', 'width', 'line')}
    n = len(a['z'])
    m.require(n == c['expected_commands'] == bank['all_positive_commands'], 'Wrong complete actual count')
    m.require(a['line'].shape == (n,) and np.all(np.diff(a['line']) > 0), 'Actual chronology')
    pairs = np.unique(np.column_stack([a['z'], a['height']]), axis=0)
    m.require(len(pairs) == len(bank['groups']) == c['expected_groups'], 'Wrong complete actual TOP/HEIGHT groups')
    represented = np.zeros(n, bool); seen = np.zeros(n, bool); group_rows = []
    for gi, ((top, height), g) in enumerate(zip(pairs, bank['groups'])):
        ids = np.flatnonzero((a['z'] == top) & (a['height'] == height))
        m.require(g['group_id'] == gi and g['TOP_native_mm'] == float(top) and g['HEIGHT_actual_mm'] == float(height) and g['command_ids'] == ids.tolist() and not seen[ids].any(), 'Wrong complete command partition')
        seen[ids] = True
        if gi in success:
            represented[ids] = True
        group_rows.append(dict(group_id=gi, TOP=float(top), HEIGHT=float(height), positive_commands=len(ids), represented=gi in success))
    m.require(seen.all(), 'Missing actual command IDs')
    xyzlo, xyzhi, pad = fullpoint_boxes(a['points'], a['offset'], a['width'], a['z'], a['height'], k['native_to_installed_translation_mm'])
    uvlo, uvhi = signed_box_projection(xyzlo, xyzhi, np.stack([u, v]))
    mx = max([k['floor_z_mm'] + pose[2] + t for pose in k['poses'] for t in k['thickness_probes_mm']] + [k['floor_z_mm'] + e + .0001 for e in k['epsilon_floor_controls_mm']])
    eligible = a['z'] - a['height'] + k['native_to_installed_translation_mm'][2] > mx
    bbox = (uvlo[:, 0] <= domain_bounds[2]) & (uvhi[:, 0] >= domain_bounds[0]) & (uvlo[:, 1] <= domain_bounds[3]) & (uvhi[:, 1] >= domain_bounds[1])
    tested, touches = np.zeros(n, bool), np.zeros(n, bool)
    candidates = np.flatnonzero(eligible & ~represented & bbox)
    for start in range(0, len(candidates), 16384):
        ids = candidates[start:start + 16384]
        boxes = shapely.box(uvlo[ids, 0], uvlo[ids, 1], uvhi[ids, 0], uvhi[ids, 1])
        hit = np.zeros(len(ids), bool)
        for g in domains:
            hit |= shapely.intersects(g, boxes)
        tested[ids] = True; touches[ids] = hit
        del boxes
    selected = eligible & ~represented & touches
    ids = np.flatnonzero(selected)
    reason = np.full(n, 2, np.uint8)  # eligible unrepresented, projected domain-bounds miss
    reason[eligible & ~represented & bbox] = 3  # exact required-domain miss
    reason[~eligible] = 1
    reason[represented] = 0
    reason[selected] = 4
    np.savez_compressed(out / 'ALL-ACTUAL-COMMAND-SELECTION.npz', represented_flags=represented, whole_HEIGHT_eligible_flags=eligible, domain_bbox_touches_flags=bbox, domain_touch_tested_flags=tested, domain_touches_flags=touches, selected_flags=selected, selected_command_ids=ids, exclusion_reason=reason, full_XYZ_AABB_lo=xyzlo, full_XYZ_AABB_hi=xyzhi, projected_UV_AABB_lo=uvlo, projected_UV_AABB_hi=uvhi)
    for q in group_rows:
        groupids = np.flatnonzero((a['z'] == q['TOP']) & (a['height'] == q['HEIGHT']))
        q['selected_commands'] = int(selected[groupids].sum())
    report = dict(schema=SCHEMA, status='COMPLETE_ALL_COMMAND_CONSERVATIVE_SELECTION_NO_NEW_MATERIAL_GEOMETRY', producer=m.binding(__file__), contract=m.binding(path), config=c['config'], actual_paths=k['actual_paths'], base_FRONT_report=c['base_FRONT_report'], base_FRONT_bank=c['base_FRONT_bank'], base_paired_report=c['base_paired_report'], view_index=c['view_index'], camera=dict(eye=eye.tolist(), u=u.tolist(), v=v.tolist()), required_physical_missing_domain=domain_refs, diagnostic_controls_drive_selection=False, removed_enclosure_drives_selection=False, selection=m.binding(out / 'ALL-ACTUAL-COMMAND-SELECTION.npz'), all_actual_commands=n, all_actual_TOP_HEIGHT_groups=len(pairs), represented_group_ids=success, represented_commands=int(represented.sum()), selected_command_ids=ids.tolist(), selected_commands=len(ids), reason_counts={str(i):int(np.count_nonzero(reason == i)) for i in range(5)}, reason_legend={'0':'Already represented by successful bound basegroup', '1':'Whole actualHEIGHT not strictly above globalStock', '2':'Unrepresented eligible projectedbox misses domainbounds', '3':'Projectedbox misses every exact requiredmissing geometry', '4':'Retained complete actualcommand'}, all_groups=group_rows, maximum_all_declared_stock_TOP_mm=mx, numeric_outward_selection_pad_mm=pad, directed_interval_projection=True, scope='Selection only: full point AABB expanded by width/2 and numerical outward pad, actual HEIGHT box, signed directed intervals; any full actual positive command geometry touching required missing domain is conservatively retained. Bounding-only false positives intentionally remain. No clipping, endpoints-only path, geometry cutoff or material change.', resource=dict(seconds=time.monotonic()-started, RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss), print_authorized=False)
    m.atom(out / 'REPORT.json', report)
    print(json.dumps(dict(report=m.binding(out / 'REPORT.json'), selected_commands=len(ids), represented_commands=int(represented.sum()), resource=report['resource'])))

def project(path, inventory_binding, out):
    started = time.monotonic()
    c, k, f, bank, paired, eye, u, v = read_contract(path)
    inv = m.read(inventory_binding)
    m.require(inv['producer'] == m.binding(__file__) and inv['contract'] == m.binding(path), 'Wrong frozen inventory')
    with np.load(m.checked(inv['selection']), allow_pickle=False) as data:
        ids = data['selected_command_ids']; flags = data['selected_flags']; represented = data['represented_flags']; eligible = data['whole_HEIGHT_eligible_flags']
    m.require(np.array_equal(ids, np.flatnonzero(flags)) and not represented[ids].any() and eligible[ids].all(), 'Wrong retained actual IDs')
    m.require(not out.exists(), 'Preserve actual projection'); out.mkdir(parents=True)
    with np.load(m.checked(k['actual_paths']), allow_pickle=False) as data:
        a = {q:data[q] for q in ('points','offset','z','height','width')}
    records, projections = [], []
    for gi, (top, height) in enumerate(np.unique(np.column_stack([a['z'][ids], a['height'][ids]]), axis=0)):
        selected = ids[(a['z'][ids] == top) & (a['height'][ids] == height)]
        lines = [shapely.LineString(a['points'][a['offset'][i]:a['offset'][i+1]] + np.asarray(k['native_to_installed_translation_mm'][:2])) for i in selected]
        ink = shapely.union_all(shapely.buffer(lines, a['width'][selected] / 2, quad_segs=12))
        row = dict(retained_group=gi, TOP=float(top), HEIGHT=float(height), complete_command_ids=selected.tolist(), full_Q12_footprint=m.save(out, 'RETAINED-%03d-RAW-INK' % gi, ink))
        records.append(row); m.atom(out / 'PREFIX.json', dict(contract=m.binding(path), groups=records))
        m.require(ink.is_valid, 'Invalid retained Q12 ink; STOP no repair')
        bottom, top_installed = float(top-height+k['native_to_installed_translation_mm'][2]), float(top+k['native_to_installed_translation_mm'][2])
        affine = project_plane(ink, bottom, u, v)
        row['raw_affine'] = m.save(out, 'RETAINED-%03d-RAW-AFFINE' % gi, affine)
        m.atom(out / 'PREFIX.json', dict(contract=m.binding(path), groups=records))
        m.require(affine.is_valid, 'Invalid retained affine; STOP with raw witness, no repair/omission')
        q = cached.project_slab(ink, bottom, top_installed, u, v, inv['maximum_all_declared_stock_TOP_mm'])
        row['raw_actual_HEIGHT_projection'] = m.save(out, 'RETAINED-%03d-RAW-PROJECTION' % gi, q)
        m.atom(out / 'PREFIX.json', dict(contract=m.binding(path), groups=records))
        m.require(q.is_valid, 'Invalid retained actual HEIGHT sweep; STOP no repair')
        projections.append(q); del lines, ink; gc.collect()
    added = shapely.union_all(projections) if projections else Polygon()
    ref = m.save(out, 'ALL-RETAINED-POSITIVE-FRONT', added)
    m.require(added.is_valid, 'Invalid added positive union; STOP')
    r = dict(schema=SCHEMA, producer=m.binding(__file__), contract=m.binding(path), inventory=inventory_binding, groups=records, selected_commands=len(ids), additional_positive_FRONT_projection=ref, no_unselected_commands_generated=True, mathematical_scope='Projection distributes over unions of actual retained Q12 command prisms. Float64 union/grouping is bounded numerical evidence, not WKB identity across groupings or physical beads.', resource=dict(seconds=time.monotonic()-started, RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss), print_authorized=False)
    m.atom(out / 'REPORT.json', r); print(json.dumps(dict(report=m.binding(out / 'REPORT.json'), resource=r['resource'])))

def evaluate(path, projection_binding, out):
    c, k, f, bank, paired, eye, u, v = read_contract(path)
    p = m.read(projection_binding)
    m.require(p['producer'] == m.binding(__file__) and p['contract'] == m.binding(path), 'Wrong added positive projection')
    added = m.geom(p['additional_positive_FRONT_projection'])
    m.require(not out.exists(), 'Preserve finite evaluation'); out.mkdir(parents=True)
    r = dict(schema=SCHEMA, producer=m.binding(__file__), contract=m.binding(path), additional_projection=projection_binding, base_paired_report=c['base_paired_report'], view_index=c['view_index'], view=dict(name=k['views'][c['view_index']][0],eye=eye.tolist(),u=u.tolist(),v=v.tolist()), cases=[], controls=[], scope='Same complete physical WHITE and qualified BACK, plus retained actual FRONT positive commands. Nonempty is INCOMPLETE positive subset, not full-pair exposure.', print_authorized=False)
    for label, rows in [('cases', paired['cases']), ('controls', paired['controls'][:-1])]:
        for i, old in enumerate(rows):
            pose=old['pose_dx_dy_dz_mm']; th=old['thickness_mm']; eps=old['epsilon_floor_mm']
            white, image, _ = stock_white(np.asarray(k['sheet_center_xy'])+pose[:2], k['sheet_xy_mm'], np.asarray(k['image_center_xy'])+pose[:2], k['image_xy_mm'], k['floor_z_mm']+pose[2]+eps, th, u, v)
            m.require(white.wkb == m.geom(old['white']).wkb, 'Changed complete physical WHITE')
            oldocc=m.geom(old['paired_positive_occluder']); oldmissing=m.geom(old['uncovered'])
            m.require(white.difference(oldocc).wkb == oldmissing.wkb, 'Forged base difference')
            occ=shapely.union_all([oldocc,added]); missing=white.difference(occ)
            stem='%s-%02d' % (label,i)
            q=dict(view=old['view'],elevation=old['elevation'],azimuth=old['azimuth'],thickness_mm=th,pose_dx_dy_dz_mm=pose,epsilon_floor_mm=eps,control=old['control'],white=old['white'],old_positive_occluder=old['paired_positive_occluder'],positive_occluder=m.save(out,stem+'-OCCLUDER',occ),uncovered=m.save(out,stem+'-UNRESOLVED',missing),nominal_white_coverage_complete=bool(missing.is_empty),image_projected_mm2=float(image.area),image_occluded_mm2=float(image.intersection(occ).area),image_unoccluded_mm2=float(image.difference(occ).area))
            r[label].append(q); m.atom(out/'PREFIX.json',r)
            m.require(occ.is_valid and missing.is_valid, 'Invalid result; raw retained, STOP')
            loaded=m.geom(q['positive_occluder']); m.require(m.geom(q['uncovered']).wkb==white.difference(loaded).wkb and q['nominal_white_coverage_complete']==m.geom(q['uncovered']).is_empty, 'Loaded final difference mismatch')
    r['controls'].append(paired['controls'][-1])
    r['physical_sufficient']=sum(q['nominal_white_coverage_complete']for q in r['cases'])
    r['physical_cases']=len(r['cases']);r['decision']='FINITE_POSITIVE_SUBSET_SUFFICIENT'if r['physical_sufficient']==len(r['cases'])else'INCOMPLETE_POSITIVE_SUBSET_NOT_FULL_PAIR_FAILURE'
    m.atom(out/'REPORT.json',r);print(json.dumps(dict(report=m.binding(out/'REPORT.json'),sufficient=r['physical_sufficient'],cases=r['physical_cases'])))

if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['inventory','project','evaluate']);p.add_argument('--contract',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--inventory',type=Path);p.add_argument('--projection',type=Path);a=p.parse_args()
    if a.phase=='inventory':inventory(a.contract.resolve(),a.output.resolve())
    elif a.phase=='project':project(a.contract.resolve(),m.binding(a.inventory.resolve()),a.output.resolve())
    else:evaluate(a.contract.resolve(),m.binding(a.projection.resolve()),a.output.resolve())
