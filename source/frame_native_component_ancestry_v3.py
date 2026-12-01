#!/usr/bin/env python3
"""Capture complete ancestry with bounded, explicitly selective geometry storage.

Every component/contact and full-course fingerprint is still measured and kept.
Raw WKB is retained for every unrooted component and flagged parent; rooted
whole-course/component WKB is hashed for reproducible recovery from canonical
paths rather than stored twice. This changes storage only, not rooting math.

Reuses the exercised Q8 contiguous-command algorithm. This is a diagnostic of
nominal deposited footprints, not adhesion, ordered start rooting or approval.
Bounding boxes are query accelerators only; roots require positive polygon area.
"""
import argparse
import collections
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
import shapely
from shapely.affinity import affine_transform
from shapely.geometry import LineString
from shapely.strtree import STRtree


def binding(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def positive_links(polygon, previous, tree):
    """Retain touching contacts too, but only positive area can transmit a root."""
    if tree is None:
        return []
    result = []
    for j in tree.query(polygon, predicate='intersects'):
        parent = previous[int(j)]
        result.append(dict(parent_id=parent['id'],
                           overlap_area_mm2=float(polygon.intersection(parent['poly']).area),
                           parent_rooted=parent['rooted']))
    return result


def validate_cohort_counts(zs, screen, audit, contacts):
    """Fail closed on declared cardinalities before creating any output.

    This validation is separately callable for saved actual captures. The
    component reconstruction and geometry semantics remain the v1 algorithm.
    """
    unique_z = np.unique(zs)
    rows = screen['rows']
    declared = (screen['logical_layers_completed'], audit['logical_layers'],
                screen['positive_commands'], screen['stroke_start_flag_count'],
                screen['whole_layer_no_prior_overlap_component_count'],
                contacts['complete_parents'], contacts['original_start_flag_count'])
    if any(type(n) is not int or n < 0 for n in declared):
        raise ValueError('Nonnegative integer cohort declarations required.')
    if (len(rows) != len(unique_z) or screen['logical_layers_completed'] != len(unique_z)
            or audit['logical_layers'] != len(unique_z)
            or [r['z'] for r in rows] != list(map(float, unique_z))
            or sum(r['actual_commands'] for r in rows) != len(zs)
            or screen['positive_commands'] != len(zs)):
        raise ValueError('Incomplete or extra declared logical courses.')
    flags = screen['all_stroke_start_flags']
    if not (contacts['original_start_flag_count'] == contacts['complete_parents']
            == screen['stroke_start_flag_count'] == len(flags)
            == len(contacts['cases']) == len(contacts['all_original_start_flags'])):
        raise ValueError('Inconsistent declared complete-parent/start-flag counts.')
    if (screen['whole_layer_no_prior_overlap_component_count']
            != sum(len(r['no_prior_overlap_components']) for r in rows)):
        raise ValueError('Inconsistent declared no-prior component total.')
    return dict(courses=len(unique_z), positive_commands=len(zs), flags=len(flags),
                no_prior_components=screen['whole_layer_no_prior_overlap_component_count'])


def run(config, output):
    config, output = Path(config).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError('Preserve existing capture; choose a new output.')
    request = json.loads(config.read_text())
    if request.get('geometry_capture_policy') != 'retain_unrooted_and_flagged_parents':
        raise ValueError('Explicit bounded geometry capture policy required.')
    for name in ('paths', 'screen', 'parse_audit', 'parents'):
        if binding(request[name]['path']) != request[name]:
            raise ValueError('Stale input: ' + name)
    a = dict(np.load(request['paths']['path'], allow_pickle=False))
    screen = json.loads(Path(request['screen']['path']).read_text())
    audit = json.loads(Path(request['parse_audit']['path']).read_text())
    contacts = json.loads(Path(request['parents']['path']).read_text())
    for name, parent_key in (('paths', 'actual_paths'), ('screen', 'screen'), ('parse_audit', 'parse_audit')):
        if contacts['inputs'][parent_key] != request[name]:
            raise ValueError('Parent evidence uses different ' + name)
    if contacts['status'] != 'COMPLETE_LOCAL_CONTACT_FIRST_NOT_APPROVAL':
        raise ValueError('Complete exercised local-contact parent evidence required.')
    if screen['gcode_sha256'] != audit['gcode_sha256'] or contacts['gcode_sha256'] != audit['gcode_sha256']:
        raise ValueError('Mixed native evidence.')
    if binding(contacts['complete_parent_footprints']['path']) != contacts['complete_parent_footprints']:
        raise ValueError('Stale complete parent geometry bank.')
    transform = np.asarray(request['native_to_source_xy_3x3'], dtype=float)
    if (transform.shape != (3, 3) or not np.isfinite(transform).all()
            or not np.array_equal(transform[2], [0, 0, 1])
            or not np.allclose(transform[:2, :2].T @ transform[:2, :2], np.eye(2), rtol=0, atol=1e-12)
            or not np.isclose(np.linalg.det(transform[:2, :2]), 1, rtol=0, atol=1e-12)):
        raise ValueError('Explicit proper rigid native-to-source XY transform required.')
    affinity = [transform[0, 0], transform[0, 1], transform[1, 0],
                transform[1, 1], transform[0, 2], transform[1, 2]]
    points, off, zs = a['points'], a['offset'], a['z']
    width, role, stroke = a['width'], a['role'], a['stroke']
    if len(zs) != screen['positive_commands'] or len(off) != len(zs) + 1:
        raise ValueError('Incomplete path arrays.')
    if (off[0] != 0 or off[-1] != len(points) or np.any(np.diff(off) < 2)
            or not all(np.isfinite(a[k]).all() for k in ('points', 'z', 'width', 'height'))
            or np.any(width <= 0) or np.any(a['height'] <= 0)
            or np.any(np.diff(a['line']) < 0)):
        raise ValueError('Invalid ordered positive path arrays.')
    by_parent = {r['stroke']: r for r in contacts['cases']}
    flags = screen['all_stroke_start_flags']
    by_flag = {r['stroke']: r for r in flags}
    validated_counts = validate_cohort_counts(zs, screen, audit, contacts)
    if (len(by_parent) != len(contacts['cases']) or len(by_flag) != len(flags)
            or set(by_parent) != set(by_flag)
            or len(by_parent) != screen['stroke_start_flag_count']
            or contacts['complete_parents'] != len(by_parent)
            or contacts['all_original_start_flags'] != flags
            or any(float(by_parent[st]['top']) != float(by_flag[st]['z']) for st in by_parent)):
        raise ValueError('Incomplete parent cohort.')
    output.mkdir()
    started = time.monotonic()
    rows, courses, owners, descriptors, previous = [], [], [], [], []
    previous_whole = None
    ident = 0
    parent_stream = Path(contacts['complete_parent_footprints']['path']).open('rb')
    stream = (output / 'RETAINED-UNROOTED-AND-FLAGGED-GEOMETRY.wkb.gz').open('wb')
    lineage = dict(config=binding(config), producer=binding(__file__),
                   inputs={k: request[k] for k in ('paths', 'screen', 'parse_audit', 'parents')},
                   parent_geometry_bank=contacts['complete_parent_footprints'],
                   runtime=dict(executable=sys.executable, prefix=sys.prefix,
                                python=sys.version, numpy=np.__version__, numpy_module=np.__file__,
                                shapely=shapely.__version__, shapely_module=shapely.__file__,
                                geos=shapely.geos_version_string),
                   native_to_source_xy_3x3=transform.tolist(),
                   geometry_capture_policy=request['geometry_capture_policy'],
                   scope='Complete Q8 nominal components and positive-area ancestry; no physical or ordered-start approval.')
    (output / 'FROZEN-EXECUTION-LINEAGE.json').write_text(json.dumps(lineage, indent=2) + '\n')

    def put(q, retain=True):
        raw = shapely.to_wkb(q)
        descriptor = dict(raw_sha256=hashlib.sha256(raw).hexdigest(), raw_bytes=len(raw),
                          storage='retained_WKB' if retain else 'hash_only_recomputable_from_bound_canonical_paths')
        if retain:
            data = gzip.compress(raw, mtime=0)
            descriptor.update(offset=stream.tell(), length=len(data))
            stream.write(data)
        descriptors.append(descriptor)
        return len(descriptors) - 1

    def parent_geometry(row):
        d = contacts['geometry_descriptors'][row['geometry_ref']]
        parent_stream.seek(d['offset'])
        raw = gzip.decompress(parent_stream.read(d['length']))
        if hashlib.sha256(raw).hexdigest() != d['raw_sha256']:
            raise ValueError('Corrupt parent geometry.')
        return shapely.from_wkb(raw)

    def checkpoint():
        stream.flush()
        payload = dict(lineage=lineage, completed_courses=len(courses), descriptors=descriptors,
                       components=rows, courses=courses, all_start_parent_owners=owners)
        tmp = output / 'COMPLETE-COHORT-PREFIX.json.gz.tmp'
        tmp.write_bytes(gzip.compress(json.dumps(payload, separators=(',', ':')).encode(), mtime=0))
        tmp.replace(output / 'COMPLETE-COHORT-PREFIX.json.gz')

    for ci, z in enumerate(np.unique(zs)):
        ix = np.flatnonzero(zs == z)
        groups, widths, group_strokes, current_points, first = [], [], [], [], None

        def finish():
            if first is not None:
                groups.append(LineString(np.vstack(current_points)))
                widths.append(width[first])
                group_strokes.append(int(stroke[first]))

        for i in ix:
            co = points[off[i]:off[i + 1]]
            if first is None:
                first, current_points = i, [co]
            elif (width[i] == width[first] and stroke[i] == stroke[first]
                  and role[i] == role[first] and np.array_equal(current_points[-1][-1], co[0])):
                current_points.append(co[1:])
            else:
                finish()
                first, current_points = i, [co]
        finish()
        beads = shapely.buffer(np.array(groups, dtype=object), np.asarray(widths) / 2, quad_segs=8)
        whole = shapely.union_all(beads)
        parts = list(whole.geoms) if hasattr(whole, 'geoms') else [whole]
        expected = screen['rows'][ci]
        no_prior = [q for q in parts if previous_whole is not None and not previous_whole.intersects(q)]
        signatures = sorted((q.area, tuple(q.bounds)) for q in no_prior)
        expected_signatures = sorted((r['area_mm2'], tuple(r['bounds_XY'])) for r in expected['no_prior_overlap_components'])
        if (expected['z'] != float(z) or expected['bead_components'] != len(parts)
                or signatures != expected_signatures or expected['actual_commands'] != len(ix)):
            raise ValueError('Current complete screen signature mismatch at course ' + str(ci))
        prior_tree = STRtree([r['poly'] for r in previous]) if previous else None
        current = []
        for q in parts:
            links = positive_links(q, previous, prior_tree)
            rooted = ci == 0 or any(r['parent_rooted'] and r['overlap_area_mm2'] > 0 for r in links)
            rows.append(dict(id=ident, course=ci, TOP_mm=float(z), area_mm2=q.area,
                             bounds_native_XY=list(q.bounds), bounds_source_XY=list(affine_transform(q, affinity).bounds),
                             geometry_ref=put(q, retain=not rooted), rooted_native_component_ancestry=rooted,
                             first_layer_actual_bed=ci == 0, all_previous_contacts=links,
                             screen_no_prior_component=previous_whole is not None and not previous_whole.intersects(q)))
            current.append(dict(id=ident, poly=q, rooted=rooted))
            ident += 1
        tree = STRtree([r['poly'] for r in current])
        grounded = shapely.union_all([r['poly'] for r in previous if r['rooted']])
        for st in sorted({r['stroke'] for r in screen['all_stroke_start_flags'] if r['z'] == float(z)}):
            r = by_parent[st]
            foot = parent_geometry(r)
            q8foot = shapely.union_all([beads[j] for j, owner in enumerate(group_strokes) if owner == st])
            if q8foot.is_empty:
                raise ValueError('Flagged parent absent from actual current Q8 groups.')
            q12_witnesses = []
            for j in tree.query(foot, predicate='intersects'):
                area = float(foot.intersection(current[int(j)]['poly']).area)
                q12_witnesses.append(dict(component_id=current[int(j)]['id'], overlap_area_mm2=area,
                                          whole_owner_rooted=current[int(j)]['rooted']))
            parent_owners, boundary_touches = [], []
            for j in tree.query(q8foot, predicate='intersects'):
                area = float(q8foot.intersection(current[int(j)]['poly']).area)
                item = dict(component_id=current[int(j)]['id'], overlap_area_mm2=area,
                            whole_owner_rooted=current[int(j)]['rooted'])
                (parent_owners if area > 0 else boundary_touches).append(item)
            owners.append(dict(stroke=st, TOP_mm=float(z), full_parent_geometry_ref=put(foot),
                               Q8_actual_group_parent_geometry_ref=put(q8foot),
                               ownership_semantics='Same Q8 actual parent groups used to construct current whole components; positive area only.',
                               all_current_owners=parent_owners, Q8_boundary_touch_candidates=boundary_touches,
                               Q12_parent_to_Q8_overlap_witnesses=q12_witnesses,
                               previous_grounded_overlap_mm2=q8foot.intersection(grounded).area,
                               Q12_previous_grounded_overlap_mm2=foot.intersection(grounded).area,
                               complete_contact_row=r))
        courses.append(dict(course=ci, TOP=float(z), commands=len(ix), merged_groups=len(groups),
                            all_components=len(parts), no_prior_components=len(no_prior),
                            unrooted_components=sum(not r['rooted'] for r in current),
                            whole_geometry_ref=put(whole, retain=False), matches_bound_screen_exactly=True))
        previous, previous_whole = current, whole
        checkpoint()
        if ci % 20 == 0:
            print('MATCHED_CURRENT_COURSES', ci + 1, round(time.monotonic() - started, 2), flush=True)
    stream.close()
    parent_stream.close()
    if (len(courses) != validated_counts['courses'] or len(owners) != validated_counts['flags']
            or sum(r['no_prior_components'] for r in courses) != validated_counts['no_prior_components']):
        raise ValueError('Incomplete captured cohort.')
    free = {r['id']: r for r in rows if not r['rooted_native_component_ancestry']}
    uf = {i: i for i in free}

    def find(i):
        while uf[i] != i:
            uf[i] = uf[uf[i]]
            i = uf[i]
        return i

    for r in free.values():
        for parent in r['all_previous_contacts']:
            if parent['parent_id'] in free and parent['overlap_area_mm2'] > 0:
                uf[find(r['id'])] = find(parent['parent_id'])
    families = collections.defaultdict(list)
    for i, r in free.items():
        families[find(i)].append(r)
    result = []
    for members in families.values():
        ids = {r['id'] for r in members}
        merges = [r for r in rows if r['rooted_native_component_ancestry']
                  and any(p['parent_id'] in ids and p['overlap_area_mm2'] > 0 for p in r['all_previous_contacts'])]
        first_z = min(r['TOP_mm'] for r in members)
        result.append(dict(id=min(ids), first_TOP=first_z,
                           last_unrooted_TOP=max(r['TOP_mm'] for r in members),
                           course_count=len({r['TOP_mm'] for r in members}), all_member_ids=sorted(ids),
                           all_first_course_ids=[r['id'] for r in members if r['TOP_mm'] == first_z],
                           all_rooted_merge_ids=[r['id'] for r in merges],
                           first_rooted_merge_TOP=min((r['TOP_mm'] for r in merges), default=None),
                           all_flagged_parent_strokes=[r['stroke'] for r in owners if any(
                               o['component_id'] in ids and o['overlap_area_mm2'] > 0 for o in r['all_current_owners'])]))
    report = dict(status='COMPLETE_CURRENT_NOMINAL_COMPONENT_ANCESTRY_NOT_APPROVAL',
                  config=binding(config), producer=binding(__file__), frozen_execution_lineage=binding(output / 'FROZEN-EXECUTION-LINEAGE.json'),
                  complete_prefix=binding(output / 'COMPLETE-COHORT-PREFIX.json.gz'),
                  geometry_bank=binding(output / 'RETAINED-UNROOTED-AND-FLAGGED-GEOMETRY.wkb.gz'),
                  geometry_capture_policy=request['geometry_capture_policy'],
                  omitted_raw_geometry='Rooted components and whole courses retain exact raw-WKB SHA256 plus full source course references; regenerate from canonical paths when needed. No components or contacts omitted.',
                  courses=len(courses), screen_no_prior_components=sum(r['screen_no_prior_component'] for r in rows),
                  complete_flagged_parents=len(owners), all_course_screen_signatures_exact=True,
                  native_unrooted_families=sorted(result, key=lambda r: (r['first_TOP'], r['id'])),
                  seconds=time.monotonic() - started, print_authorized=False,
                  limits=['Q8 nominal footprints; Q12 complete parent contacts remain separately identified.',
                          'Bed-layer seeds and positive previous-layer polygon overlaps only; no bounding-box roots.',
                          'Whole component ancestry does not establish safe ordered starts within that component.',
                          'Every component, touching contact and unresolved family is retained; no area cutoff or physical waiver.',
                          'No source mesh, CAD rebuild, native reslice, actual adhesion or manufacturing approval.'])
    (output / 'TERMINAL.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = run(args.config, args.output)
    print(json.dumps({k: report[k] for k in ('status', 'courses', 'screen_no_prior_components', 'complete_flagged_parents', 'seconds')}))
