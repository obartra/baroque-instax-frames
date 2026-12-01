#!/usr/bin/env python3
"""Finite sufficient stock-mask evidence from an explicit conservative slab subset.

All original groups remain inventoried. Only whole groups with a frozen,
reproduced invalid affine witness may be omitted. No geometry repair occurs.
"""
from pathlib import Path
import argparse
import json
import traceback
import numpy as np
import shapely
import frame_native_full_slab_film_mask_cached_v2 as frozen
import frame_native_full_slab_subset_validation_v1 as validation


def write(path, value):
    path = Path(path)
    temporary = path.with_name(path.name + '.tmp')
    frozen.write(temporary, value)
    temporary.replace(path)


def context(config, bank, affine_map):
    k, j, summary = validation.bank_contract(config, bank)
    _, lookup, omitted = validation.validate_map(config, bank, k, j, affine_map)
    return k, j, summary, lookup, omitted


def base(config, bank, affine_map, vi):
    return dict(schema=validation.SCHEMA, config=frozen.binding(config), bank=frozen.binding(bank),
                affine_map=frozen.binding(affine_map), producer=frozen.binding(Path(__file__)),
                validation_producer=frozen.binding(Path(validation.__file__)), view_index=vi,
                print_authorized=False)


def record(group):
    return dict(group_id=group['group_id'], command_ids=group['command_ids'],
                source_footprint=group['full_footprint'])


def evaluate_cases(k, vi, out, occ):
    name, elevation, azimuth = k['views'][vi]
    eye, u, v = frozen.camera(elevation, azimuth)
    cases, controls = [], []
    def evaluate(thickness, pose, epsilon=0, control=None):
        white, image, _ = frozen.stock_white(
            np.asarray(k['sheet_center_xy']) + pose[:2], k['sheet_xy_mm'],
            np.asarray(k['image_center_xy']) + pose[:2], k['image_xy_mm'],
            k['floor_z_mm'] + pose[2] + epsilon, thickness, u, v)
        missing = white.difference(occ)
        index = len(cases) if control is None else len(controls)
        prefix = ('CASE-' if control is None else 'CONTROL-') + str(vi) + '-' + str(index)
        return dict(view=name, elevation=elevation, azimuth=azimuth, thickness_mm=thickness,
                    pose_dx_dy_dz_mm=pose, epsilon_floor_mm=epsilon, control=control,
                    white=frozen.savegeom(out, prefix + '-WHITE', white),
                    uncovered=frozen.savegeom(out, prefix + '-UNCOVERED', missing),
                    nominal_white_coverage_complete=bool(missing.is_empty),
                    image_projected_mm2=float(image.area), image_occluded_mm2=float(image.intersection(occ).area),
                    image_unoccluded_mm2=float(image.difference(occ).area))
    for t in k['thickness_probes_mm']:
        for p in k['poses']: cases.append(evaluate(t, p))
    for epsilon in k['epsilon_floor_controls_mm']:
        controls.append(evaluate(.0001, [0, 0, 0], epsilon, 'positive_floor_epsilon'))
    white, _, _ = frozen.stock_white(k['sheet_center_xy'], k['sheet_xy_mm'], k['image_center_xy'],
                                    k['image_xy_mm'], k['floor_z_mm'], k['thickness_probes_mm'][0], u, v)
    controls.append(dict(view=name, control='enclosure_removed_expected_exposure',
                         exposure_detected=not white.is_empty,
                         white=frozen.savegeom(out, 'REMOVED-' + str(vi), white)))
    view = dict(name=name, eye=eye.tolist(), u=u.tolist(), v=v.tolist(),
                full_eligible_slab_projection=frozen.savegeom(out, 'VIEW-' + str(vi) + '-SUBSET-OCCLUDER', occ))
    return view, cases, controls


def run_view(config, bank, affine_map, vi, out, resume_prefix=None):
    validation.require(not out.exists(), 'Preserve previous output.')
    k, j, _, lookup, omitted = context(config, bank, affine_map)
    validation.require(type(vi) is int and 0 <= vi < len(k['views']), 'Invalid fixed view index.')
    header = base(config, bank, affine_map, vi)
    eye, u, v = frozen.camera(*k['views'][vi][1:])
    records = []
    if resume_prefix is not None:
        previous = json.loads(Path(resume_prefix).read_text())
        validation.require(all(previous[key] == header[key] for key in header), 'Resume prefix binding/method mismatch.')
        records = previous['projection_records']
        validation.require(len(records) <= len(j['groups']), 'Oversized resume prefix.')
        partial = {**j, 'groups': j['groups'][:len(records)]}
        partial_omitted = {vi: [i for i in omitted[vi] if i < len(records)]}
        validation.records_contract(k, partial, vi, records, partial_omitted, lookup)
    out.mkdir(parents=True)
    def checkpoint():
        write(out / 'GROUP-PROJECTION-PREFIX.json', {**header, 'projection_records': records,
              'reused_projection_prefix': frozen.binding(resume_prefix) if resume_prefix else None})
    checkpoint()
    for group in j['groups'][len(records):]:
        gi = group['group_id']; row = record(group)
        try:
            if not group['eligible_whole_slab']:
                row['status'] = 'INELIGIBLE_ORIGINAL_DEPTH_RULE'
            elif gi in omitted[vi]:
                row.update(status='OMITTED_WHOLE_INVALID_AFFINE',
                           raw_invalid_affine=lookup[(vi, gi)]['raw_invalid_affine'])
            else:
                ink = validation.geometry(group['full_footprint'])
                projected = frozen.project_slab(ink, group['bottom_installed_mm'], group['top_installed_mm'],
                                                u, v, j['maximum_tested_stock_Z_mm'])
                saved = frozen.savegeom(out, 'PROJECTED-GROUP-' + str(gi), projected)
                validation.require(projected.is_valid, 'New invalid sweep output; not an authorized affine omission.')
                row.update(status='PROJECTED_UNCHANGED_SLAB', projection=saved)
            records.append(row); checkpoint()
            print('Saved subset view', vi, 'group', gi, row['status'], flush=True)
        except Exception as error:
            write(out / 'FAILURE.json', {**header, 'failed_group_id': gi, 'exception': repr(error),
                  'traceback': traceback.format_exc(), 'decision': 'ABORTED_NO_ADDITIONAL_OMISSION',
                  'completed_prefix': frozen.binding(out / 'GROUP-PROJECTION-PREFIX.json')})
            raise
    reconciliation = validation.records_contract(k, j, vi, records, omitted, lookup)
    # Every successful group already has its own immutable geometry and prefix.
    # Failure during union leaves those expensive results available for resume.
    try:
        occ = shapely.union_all([validation.geometry(r['projection']) for r in records
                                 if r['status'] == 'PROJECTED_UNCHANGED_SLAB'])
        validation.require(occ.is_valid, 'Invalid subset union; no repair or extra omission allowed.')
        view, cases, controls = evaluate_cases(k, vi, out, occ)
        report = {**header, 'projection_method': 'CONSERVATIVE_WHOLE_GROUP_SUBSET',
                  'projection_records': records, 'group_reconciliation': reconciliation,
                  'view': view, 'cases': cases, 'controls': controls,
                  'decision': 'CONSERVATIVE_SUBSET_SUFFICIENT_TEST_NOT_FULL_PROJECTION_OR_PHYSICAL_APPROVAL'}
        write(out / 'REPORT.json', report)
        return report
    except Exception as error:
        write(out / 'FAILURE.json', {**header, 'stage': 'SUBSET_UNION_OR_FINITE_CASES', 'exception': repr(error),
              'traceback': traceback.format_exc(), 'decision': 'ABORTED_NO_ADDITIONAL_OMISSION',
              'completed_prefix': frozen.binding(out / 'GROUP-PROJECTION-PREFIX.json')})
        raise


def reuse_view(config, bank, affine_map, source_report, out):
    validation.require(not out.exists(), 'Preserve previous output.')
    k, j, _, lookup, omitted = context(config, bank, affine_map)
    old = json.loads(Path(source_report).read_text()); vi = old['view_index']
    validation.require(type(vi) is int and 0 <= vi < len(k['views']) and omitted[vi] == [],
                       'Full-view reuse requires a known fixed view and zero omitted eligible groups.')
    validation.validate_case_reports(k, frozen.binding(config), frozen.binding(bank), [old],
                                     frozen.binding(Path(frozen.__file__)))
    records = []
    for group in j['groups']:
        records.append({**record(group), 'status': 'REUSED_FROZEN_V2_FULL_VIEW'
                        if group['eligible_whole_slab'] else 'INELIGIBLE_ORIGINAL_DEPTH_RULE'})
    report = {**base(config, bank, affine_map, vi), 'projection_method': 'EXPLICIT_REUSE_FROZEN_V2_FULL_VIEW',
              'reused_frozen_view_report': frozen.binding(source_report), 'projection_records': records,
              'group_reconciliation': validation.records_contract(k, j, vi, records, omitted, lookup, reused=True),
              **{key: old[key] for key in ('view', 'cases', 'controls')},
              'decision': 'EXPLICIT_REUSED_FULL_VIEW_IN_CONSERVATIVE_SUBSET_COHORT_NOT_NEW_GEOMETRY'}
    out.mkdir(parents=True); write(out / 'REPORT.json', report)
    return report


def combine(config, bank, affine_map, reports, out):
    validation.require(not out.exists(), 'Preserve previous output.')
    k, j, _, lookup, omitted = context(config, bank, affine_map)
    rows = [json.loads(Path(path).read_text()) for path in reports]
    validation.require(all(type(r['view_index']) is int for r in rows)
                       and sorted(r['view_index'] for r in rows) == list(range(len(k['views']))),
                       'Incomplete or duplicate subset view cohort.')
    for report in rows:
        validation.validate_subset_report(config, bank, affine_map, k, j, lookup, omitted, report,
                                           frozen.binding(Path(__file__)))
    rows.sort(key=lambda r: r['view_index'])
    cases = [c for r in rows for c in r['cases']]; controls = [c for r in rows for c in r['controls']]
    summary = []
    for t in k['thickness_probes_mm']:
        selected = [c for c in cases if c['thickness_mm'] == t]
        complete = all(c['nominal_white_coverage_complete'] for c in selected)
        summary.append(dict(thickness_mm=t, scope_label=k['thickness_scope_labels'][str(t)], cases=len(selected),
                            cases_with_nonempty_uncovered=sum(not c['nominal_white_coverage_complete'] for c in selected),
                            decision='CONSERVATIVE_SUBSET_SUFFICIENT_NOMINAL_FINITE_MASK' if complete
                            else 'INCOMPLETE_SUBSET_MASK_EVIDENCE_NOT_FULL_FRAME_EXPOSURE'))
    result = dict(schema='CONSERVATIVE_SUBSET_COMBINED_V1', config=frozen.binding(config), bank=frozen.binding(bank),
                  affine_map=frozen.binding(affine_map), producer=frozen.binding(Path(__file__)),
                  validation_producer=frozen.binding(Path(validation.__file__)),
                  view_reports=[frozen.binding(path) for path in reports],
                  groups=j['groups'], actual_positive_commands=j['actual_positive_commands'],
                  actual_course_count=j['actual_course_count'], exact_TOP_HEIGHT_group_count=len(j['groups']),
                  all_positive_commands_inventoried=True, views=[r['view'] for r in rows],
                  per_view_group_reconciliation=[dict(view_index=r['view_index'], method=r['projection_method'],
                                                     **r['group_reconciliation']) for r in rows],
                  cases=cases, controls=controls, cases_total=len(cases), summary_by_thickness=summary,
                  decision='COMPLETE_CONSERVATIVE_SUBSET_SUFFICIENT_TEST_NOT_ALL_GROUP_FULL_PROJECTION_APPROVAL',
                  limits=['Finite nominal floating-point slab evidence only; omitted groups remain in the original inventory.',
                          'Adding omitted positive occluders cannot undo sufficient coverage; nonempty subset differences establish only incomplete subset evidence.',
                          'Original Q12 capsules, physical HEIGHT and strict whole-slab depth eligibility retained; no geometry repair or area cutoff.',
                          'Source, full-pair, all-angle, material opacity, adhesion and physical fit are separate; no print approval.'],
                  print_authorized=False, publication_authorized=False)
    out.mkdir(parents=True); write(out / 'REPORT.json', result)
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=['view', 'reuse-view', 'combine'])
    p.add_argument('--config', type=Path, required=True); p.add_argument('--bank', type=Path, required=True)
    p.add_argument('--affine-map', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    p.add_argument('--view-index', type=int); p.add_argument('--resume-prefix', type=Path)
    p.add_argument('--source-report', type=Path); p.add_argument('--reports', type=Path, nargs='*', default=[])
    args = p.parse_args()
    config, bank, amap, out = [x.resolve() for x in (args.config, args.bank, args.affine_map, args.output)]
    if args.phase == 'view': run_view(config, bank, amap, args.view_index, out, args.resume_prefix)
    elif args.phase == 'reuse-view': reuse_view(config, bank, amap, args.source_report, out)
    else: combine(config, bank, amap, args.reports, out)
