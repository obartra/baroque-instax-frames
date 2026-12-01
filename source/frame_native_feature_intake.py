#!/usr/bin/env python3
"""Bounded changed-source feature/parent intake, never a release gate.

Unlike the immutable process-only V3 checker, this accepts changed geometry
only through a separately hash-bound exact material/pose readback. Reference
anatomical section owners always come from the frozen reference mesh, not the
candidate. All source and nominal deposition deficits remain observations.
"""
from pathlib import Path
import argparse, json
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from shapely.affinity import translate
from manifold3d import Manifold, Mesh64
import frame_native_parent_contacts as H
from frame_native_source_readback import bind, bound, digest


def binding(config):
    k = json.loads(config.read_text())
    report_path = bound(config.parent, k['source_readback'])
    r = json.loads(report_path.read_text())
    bound(report_path.parent, r['producer'])
    rcpath = bound(report_path.parent, r['config'])
    rc = json.loads(rcpath.read_text())
    inputs = {n: bound(config.parent, k[n]) for n in
              ('editable', 'sliced', 'gcode', 'parse_audit', 'candidate_paths',
               'source_mesh', 'reference_source_mesh', 'baseline_paths')}
    for n in ('editable', 'sliced', 'gcode', 'parse_audit'):
        if digest(inputs[n]) != r['inputs'][n]['sha256']:
            raise ValueError('Source-readback payload differs: ' + n)
        bound(report_path.parent, r['inputs'][n])
    if not r['embedded_gcode_equal']:
        raise ValueError('Readback did not bind embedded G-code.')
    audit = json.loads(inputs['parse_audit'].read_text())
    for key, name in [('project', 'editable'), ('sliced', 'sliced'), ('gcode', 'gcode')]:
        if audit[key + '_sha256'] != digest(inputs[name]):
            raise ValueError('Current parser payload mismatch: ' + name)
    if not audit['embedded_gcode_equal']:
        raise ValueError('Current parser embedded payload differs.')
    material = k['candidate_material_part']
    specs = [p for p in rc['parts'] if p['name'] == material]
    if len(specs) != 1 or specs[0]['source_mesh']['sha256'] != digest(inputs['source_mesh']):
        raise ValueError('Actual readback source is not the candidate material source.')
    expected_pose = np.eye(4)
    shift = np.asarray(k['native_xy_translation_mm'], float)
    if shift.shape != (2,):
        raise ValueError('Explicit native XY translation required.')
    expected_pose[:2, 3] = shift
    if not np.array_equal(np.asarray(specs[0]['source_to_native_4x4']), expected_pose):
        raise ValueError('Only explicit unrotated source XY translation supported.')
    for stage in ('editable', 'sliced'):
        rows = [p for p in r['parts'] if p['name'] == material and p['stage'] == stage]
        if len(rows) != 1:
            raise ValueError('Missing/ambiguous actual material readback.')
        p = rows[0]
        if (p['expected_source']['sha256'] != digest(inputs['source_mesh']) or
                p['subtype'] != 'normal_part' or p['extruder'] != specs[0]['extruder'] or
                not p['exact_ordered_face_indices_equal'] or not p['all_indexed_components_retained'] or
                (stage == 'editable' and not p['editable_resource_vertices_exact'])):
            raise ValueError('Changed-source normal-array/material binding failed.')
    for target in k['targets']:
        bound(config.parent, target['evidence'])
    return k, inputs, r


class Sections:
    def __init__(self, path):
        with np.load(path, allow_pickle=False) as a:
            self.m = Manifold(Mesh64(np.asarray(a['vertices'], float, order='C'),
                                     np.asarray(a['faces'], np.uint64, order='C')))
        if not str(self.m.status()).endswith('NoError'):
            raise ValueError('Source section manifold rejected.')
        self.cache = {}

    def at(self, z):
        if z not in self.cache:
            cs = self.m.slice(z)
            polys = []
            for component in cs.decompose():
                pp = component.to_polygons()
                areas = [abs(np.sum(q[:, 0]*np.roll(q[:, 1], -1)-np.roll(q[:, 0], -1)*q[:, 1])) for q in pp]
                outer = int(np.argmax(areas))
                polys.append(Polygon(pp[outer], [p for j, p in enumerate(pp) if j != outer]))
            s = shapely.union_all(polys)
            if abs(s.area-cs.area()) > 1e-7:
                raise ValueError('Source section polygon/hole conversion differs.')
            self.cache[z] = s
        return self.cache[z]

    def owner(self, z, probe):
        sec = self.at(z)
        owners = [p for p in getattr(sec, 'geoms', [sec]) if p.contains(probe)]
        if len(owners) != 1:
            raise ValueError('Source probe not strictly inside one actual owner at ' + str(z))
        return owners[0]


def bead(a, i, q=12):
    return LineString(a['points'][a['offset'][i]:a['offset'][i+1]]).buffer(float(a['width'][i])/2, quad_segs=q)


def local_starts(a, z, q=8):
    """All parents at one TOP, same nominal method as existing layer helper."""
    ix = np.flatnonzero(abs(a['z']-z) < 1e-8)
    previous_z = float(a['z'][a['z'] < z-1e-8].max())
    pi = np.flatnonzero(abs(a['z']-previous_z) < 1e-8)
    previous = shapely.union_all([bead(a, i, q) for i in pi])
    groups, indices = [], []
    for i in ix:
        co = a['points'][a['offset'][i]:a['offset'][i+1]]
        if (indices and a['stroke'][i] == a['stroke'][indices[-1][0]] and
                a['role'][i] == a['role'][indices[-1][0]] and
                a['width'][i] == a['width'][indices[-1][0]] and
                np.array_equal(groups[-1][-1], co[0])):
            groups[-1] = np.vstack([groups[-1], co[1:]])
            indices[-1][1] = int(i)
        else:
            groups.append(co.copy()); indices.append([int(i), int(i)])
    lines = [LineString(c) for c in groups]
    beads = np.asarray([g.buffer(float(a['width'][f])/2, quad_segs=q) for g, (f, _) in zip(lines, indices)], object)
    tree = shapely.STRtree(beads)
    starts, flags = [], []
    for j, (line, (f, last)) in enumerate(zip(lines, indices)):
        if j and a['stroke'][f] == a['stroke'][indices[j-1][0]]:
            continue
        disk = Point(line.coords[0]).buffer(float(a['width'][f])/2, quad_segs=q)
        previous_hit = disk.intersects(previous)
        contacts = tree.query(disk, predicate='intersects')
        earlier = contacts[contacts < j]
        row = {'stroke': int(a['stroke'][f]), 'line': int(a['line'][f]),
               'role': str(a['role'][f]), 'xy': list(line.coords[0]),
               'width': float(a['width'][f]), 'previous_contact': bool(previous_hit),
               'strictly_earlier_contact': bool(len(earlier)),
               'earlier_contact_lines': [int(a['line'][indices[t][0]]) for t in earlier],
               'first_exact_role_width_group_endline': int(a['line'][last]),
               'first_group_length_mm': line.length,
               'prior_nominal_edge_gap_mm': max(0., Point(line.coords[0]).distance(previous)-a['width'][f]/2)}
        starts.append(row)
        if not previous_hit and not len(earlier):
            flags.append(row)
    foot = shapely.union_all(beads)
    components = list(getattr(foot, 'geoms', [foot]))
    return {'TOP': z, 'previous_TOP': previous_z, 'commands': len(ix),
            'groups': len(groups), 'parents_checked': len(starts),
            'all_parent_starts': starts, 'strict_start_flags': flags,
            'whole_components_without_previous_overlap': [
                {'area_mm2': g.area, 'bounds': list(g.bounds)} for g in components if not g.intersects(previous)]}


def run(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('Preserve previous evidence.')
    k, inputs, readback = binding(config)
    a, old = [dict(np.load(inputs[n], allow_pickle=False)) for n in ('candidate_paths', 'baseline_paths')]
    H.validate(a); H.validate(old)
    source, reference = Sections(inputs['source_mesh']), Sections(inputs['reference_source_mesh'])
    shift = np.asarray(k['native_xy_translation_mm'], float)
    quad = int(k['bead_buffer_quad_segments'])
    profile = {float(z): float(h) for z, h in k.get('declared_height_by_native_TOP', {}).items()}
    def height(z):
        return profile.get(float(z), .2 if abs(z-.2) < 1e-8 else k['nominal_detail_layer_mm'])
    for z in np.unique(a['z']):
        if np.any(abs(a['height'][abs(a['z']-z) < 1e-8]-height(z)) > 1e-6+8*np.finfo(float).eps):
            raise ValueError('Actual native layer-height schedule differs at ' + str(z))
    for z in k.get('declared_absent_native_TOPs', []):
        if np.any(abs(a['z']-z) < 1e-8):
            raise ValueError('Merged-away TOP still present.')
    bounds = {}
    for ar in (a, old):
        bounds[id(ar)] = (np.minimum.reduceat(ar['points'], ar['offset'][:-1])-ar['width'][:, None]/2,
                          np.maximum.reduceat(ar['points'], ar['offset'][:-1])+ar['width'][:, None]/2)
    def ink(ar, z, region):
        bb = np.asarray(region.bounds)+np.r_[shift, shift]
        lo, hi = bounds[id(ar)]
        ids = np.flatnonzero((abs(ar['z']-z) < 1e-8) & (lo[:, 0] <= bb[2]) & (hi[:, 0] >= bb[0]) &
                            (lo[:, 1] <= bb[3]) & (hi[:, 1] >= bb[1]))
        shapes = [bead(ar, i, quad) for i in ids]
        return shapely.union_all(shapes), ids, shapes
    rows = []
    for t in k['targets']:
        top, probe = t['native_TOP_mm'], Point(t['source_probe_xy'])
        ref_mid = t['reference_source_MID_mm']
        ref = reference.owner(ref_mid, probe)
        prev = float(a['z'][a['z'] < top-1e-8].max())
        r = {'id': t['id'], 'anatomy_scope': t['anatomy_scope'], 'reference_source_MID': ref_mid,
             'reference_owner_area_mm2': ref.area, 'reference_owner_bounds': list(ref.bounds), 'planes': {}}
        for label, z in [('previous', prev), ('current', top)]:
            mid = round(z-height(z)/2, 8)
            owner = source.owner(mid, probe)
            region = owner.union(ref)
            current, ids, shapes = ink(a, z, region)
            prior, _, _ = ink(old, z, region)
            native_owner, native_ref = translate(owner, *shift), translate(ref, *shift)
            touch = [int(i) for i, s in zip(ids, shapes) if s.intersects(native_ref)]
            r['planes'][label] = {'native_TOP': z, 'source_MID': mid, 'layer_height': height(z),
                'candidate_owner_area_mm2': owner.area, 'candidate_owner_bounds': list(owner.bounds),
                'candidate_owner_outline': list(map(list, owner.exterior.coords)),
                'candidate_owner_holes': [list(map(list, h.coords)) for h in owner.interiors],
                'candidate_owner_nominal_covered_mm2': native_owner.intersection(current).area,
                'candidate_owner_nominal_missing_mm2': native_owner.difference(current).area,
                'frozen_reference_nominal_covered_mm2': native_ref.intersection(current).area,
                'frozen_reference_nominal_missing_mm2': native_ref.difference(current).area,
                'previously_covered_source_now_missing_mm2': native_owner.intersection(prior).difference(current).area,
                'covers_fixed_probe': bool(current.covers(Point(np.asarray(t['source_probe_xy'])+shift))),
                'positive_commands_intersecting_frozen_reference': [{'line': int(a['line'][i]),
                    'stroke': int(a['stroke'][i]), 'role': str(a['role'][i]), 'width': float(a['width'][i])} for i in touch]}
        r['current_complete_strokes'] = sorted({v['stroke'] for v in r['planes']['current']['positive_commands_intersecting_frozen_reference']})
        rows.append(r)
    feature_parents = H.measure(a, [s for r in rows for s in r['current_complete_strokes']], quadrant_segments=quad)
    # Freeze cheap fixed targets before potentially slower all-parent local scans.
    report = {'status': 'BOUNDED_CHANGED_SOURCE_FEATURE_INTAKE_NOT_APPROVAL', 'producer': bind(__file__),
              'config': bind(config), 'inputs': {n: bind(p) for n, p in inputs.items()},
              'source_readback': k['source_readback'], 'readback_coordinate_collapses': [
                  {n: p[n] for n in ('name', 'stage', 'positive_source_faces_collapsed', 'maximum_source_coordinate_delta_mm')}
                  for p in readback['parts']], 'rows': rows, 'current_complete_feature_parents': feature_parents,
              'missing_current_features': [r['id'] for r in rows if not r['current_complete_strokes']],
              'current_feature_parents_without_previous_or_earlier_contact': [p['stroke'] for p in feature_parents if not p['previous_contact'] and not p['strictly_earlier_contact']],
              'limits': ['Frozen original reference owners and changed candidate actual MID owners are distinct.',
                         'All nominal coverage losses and serialization collapses retained; no area or length waiver.',
                         'Contact is not complete ancestry or calibrated adhesion; full audit and visual review remain separate.',
                         'No slicing, geometry changes, printing or publishing.'], 'print_authorized': False}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2)+'\n')
    print('FIXED_TARGETS_FROZEN', bind(output), flush=True)
    tops = k.get('local_all_start_TOPs', [])
    if tops:
        local = [local_starts(a, float(z)) for z in tops]
        parents = H.measure(a, [f['stroke'] for layer in local for f in layer['strict_start_flags']], quadrant_segments=quad)
        local_report = {'status': 'BOUNDED_ALL_PARENT_STARTS_AT_DECLARED_TOPS_NOT_FULL_SCAN',
                        'producer': bind(__file__), 'fixed_features_report': bind(output), 'layers': local,
                        'flagged_complete_parents': parents, 'limits': report['limits'], 'print_authorized': False}
        local_path = output.with_name(output.stem+'-LOCAL-STARTS.json')
        if local_path.exists():
            raise ValueError('Preserve previous local scan evidence.')
        local_path.write_text(json.dumps(local_report, indent=2)+'\n')
        print('LOCAL_STARTS_FROZEN', bind(local_path), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    run(args.config, args.output)
