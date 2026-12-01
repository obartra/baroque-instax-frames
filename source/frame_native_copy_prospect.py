#!/usr/bin/env python3
"""Build read-only path-array prospects for complete source-bound parent copies.

No Gcode, native archive, source mesh or printer is changed. Eligibility is an
external geometric/engineering decision. Every original command stays in order;
copies go after all existing commands on their declared earlier course.
"""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def checked(base, item):
    p = Path(item['path'])
    if not p.is_absolute():
        p = base / p
    p = p.resolve()
    if digest(p) != item['sha256']:
        raise ValueError('Stale bound input: ' + str(p))
    return p


def build(config, output):
    config = Path(config).resolve()
    output = Path(output).resolve()
    if output.exists():
        raise ValueError('Preserve existing prospects; select a new directory.')
    k = json.loads(config.read_text())
    if k.get('scope') != 'ARRAY_ONLY_COMPLETE_PARENT_COPY_PROSPECT':
        raise ValueError('Explicit array-only scope is required.')
    source = checked(config.parent, k['paths'])
    mapping_path = checked(config.parent, k['addition_mapping'])
    # Hash verification is not interpretation or approval of either review.
    reviews = [checked(config.parent, v) for v in k['geometric_reviews']]
    if not reviews:
        raise ValueError('Bind the prior independent geometric evidence.')
    required = {'points','offset','line','z','width','height','tool','role','stroke','volume'}
    with np.load(source) as archive:
        if set(archive.files) != required:
            raise ValueError('Unknown path-array schema; do not drop fields.')
        a = {name: archive[name] for name in archive.files}
    n = len(a['z'])
    if a['offset'].shape != (n+1,) or a['offset'][0] != 0:
        raise ValueError('Invalid path offsets.')
    if a['offset'][-1] != len(a['points']) or np.any(np.diff(a['offset']) < 2):
        raise ValueError('Every complete positive path must contain its endpoints.')
    if not all(a[q].shape == (n,) for q in required-{'points','offset'}):
        raise ValueError('Invalid per-command arrays.')
    if not all(np.isfinite(a[q]).all() for q in required-{'role'}):
        raise ValueError('Nonfinite path input.')
    if np.any(np.diff(a['z']) < 0):
        raise ValueError('This adapter requires source commands in course order.')
    mapping = json.loads(mapping_path.read_text())
    rows = mapping[k['addition_list_key']]
    if not rows:
        raise ValueError('No complete additions.')
    copies = np.array([q['index'] for q in rows], dtype=np.int64)
    if len(set(copies.tolist())) != len(copies) or np.any(copies<0) or np.any(copies>=n):
        raise ValueError('Repeated or invalid original command indices.')
    parent_order = []
    slots = []
    target_tops = []
    for q,i in zip(rows,copies):
        for name, field in [('line','line'),('parent','stroke'),('TOP','z'),
                            ('width','width'),('height','height'),('volume','volume'),
                            ('role','role'),('tool','tool')]:
            if q[name] != a[field][i]:
                raise ValueError('Mapping differs from exact original '+field)
        if not np.array_equal(q['XY'], a['points'][a['offset'][i]:a['offset'][i+1]]):
            raise ValueError('Mapping changed the complete original polyline.')
        z = float(q['proposed_TOP'])
        if not np.isfinite(z) or z >= a['z'][i]:
            raise ValueError('Copy must be on an earlier existing native course.')
        ix = np.flatnonzero(a['z'] == z)
        if not len(ix):
            raise ValueError('Proposed course does not exist exactly in source.')
        slots.append(int(ix[-1])+1)
        target_tops.append(z)
        if q['parent'] not in parent_order:
            parent_order.append(q['parent'])
    if slots != sorted(slots):
        raise ValueError('Declare additions in earlier-course order.')
    for parent in parent_order:
        expected = np.flatnonzero(a['stroke'] == parent)
        actual = copies[[q['parent']==parent for q in rows]]
        if not np.array_equal(expected, actual):
            raise ValueError('Parent is incomplete, reordered or split across roles.')
        tops = {q['proposed_TOP'] for q in rows if q['parent']==parent}
        if len(tops)!=1:
            raise ValueError('Complete parent must be copied to one course.')
    m = len(copies)
    sequence = np.insert(np.arange(n,dtype=np.int64), slots,
                         n+np.arange(m,dtype=np.int64))
    origin = np.concatenate([np.arange(n,dtype=np.int64),copies])[sequence]
    added = sequence >= n
    assert np.array_equal(origin[~added],np.arange(n))
    counts = np.diff(a['offset'])[origin]
    offsets = np.concatenate([[0],np.cumsum(counts)])
    # A vectorized exact gather retains sampled arcs and every interior point.
    pi = (np.repeat(a['offset'][origin],counts) + np.arange(offsets[-1])
          - np.repeat(offsets[:-1],counts))
    out = {'points':a['points'][pi], 'offset':offsets.astype(a['offset'].dtype)}
    for field in required-{'points','offset'}:
        extra = a[field][copies].copy()
        if field == 'z':
            extra[:] = target_tops
        elif field == 'stroke':
            extra[:] = [int(a['stroke'].max())+1+parent_order.index(q['parent']) for q in rows]
        out[field] = np.concatenate([a[field],extra])[sequence]
        if not np.array_equal(out[field][~added],a[field]):
            raise AssertionError('Original metadata changed: '+field)
    # Original points can be verified without reconstructing separate polylines.
    original_point_mask = np.repeat(~added,counts)
    if not np.array_equal(out['points'][original_point_mask],a['points']):
        raise AssertionError('Original points changed.')
    output.mkdir(parents=True)
    np.savez_compressed(output/'ACTUAL-PATHS.npz',**out)
    np.savez_compressed(output/'ORIGINAL-COPY-ROW-MAPPING.npz',
                        original_command_index=origin,is_added_copy=added)
    report = {'scope':'ARRAY_ONLY_PROSPECT_NOT_NATIVE_OUTPUT_NOT_MACHINE_FILE',
              'source_paths':k['paths'],'addition_mapping':k['addition_mapping'],
              'prior_geometric_evidence':k['geometric_reviews'],
              'geometry_eligibility_is_external':True,
              'producer':{'path':str(Path(__file__).resolve()),'sha256':digest(__file__)},
              'config':{'path':str(config),'sha256':digest(config)},
              'original_commands':n,'added_commands':m,'complete_added_parents':len(parent_order),
              'original_points_and_all_metadata_retained_in_order':True,
              'copies_retain_complete_original_XY_width_height_role_tool_volume':True,
              'copies_only_change_TOP_and_new_unique_parent_id':True,
              'inserted_after_all_existing_target_course_commands':True,
              'original_source_line_numbers_are_provenance_not_new_Gcode_lines':True,
              'added_commanded_volume_mm3':float(a['volume'][copies].sum()),
              'all_original_courses_retained':bool(np.array_equal(np.unique(out['z']),np.unique(a['z']))),
              'output':{'path':str(output/'ACTUAL-PATHS.npz'),'sha256':digest(output/'ACTUAL-PATHS.npz')},
              'mapping':{'path':str(output/'ORIGINAL-COPY-ROW-MAPPING.npz'),'sha256':digest(output/'ORIGINAL-COPY-ROW-MAPPING.npz')},
              'no_Gcode_archive_geometry_paid_print_publication_actions':True}
    (output/'ARRAY-PROSPECT-READBACK.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    v=p.parse_args()
    print(json.dumps(build(v.config,v.output),indent=2))
