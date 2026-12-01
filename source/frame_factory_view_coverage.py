#!/usr/bin/env python3
"""Validate declared actual-camera coverage and exact input bindings; no approval.

Input is a normalized frame-view-coverage/v1 manifest plus separately supplied
expected subjects, object basis and numeric policy. Names/lights are ignored.
This validates provenance declarations, not that a renderer used them or that
all surface features are visible. No mesh loading, rendering or geometry query.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np


class Invalid(ValueError):
    pass


class Unknown(ValueError):
    pass


def binding(path):
    path = Path(path).resolve()
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return {'path': str(path), 'sha256': h.hexdigest()}


def _array(value, shape):
    a = np.asarray(value, dtype=float)
    if a.shape != shape or not np.isfinite(a).all():
        raise Invalid('Expected finite array of shape ' + str(shape))
    return a


def _rotation(value):
    a = _array(value, (3, 3))
    if not np.allclose(a.T @ a, np.eye(3), atol=1e-9, rtol=0) or abs(np.linalg.det(a)-1) > 1e-9:
        raise Invalid('Expected right-handed orthonormal basis')
    return a


def _pose(value):
    a = _array(value, (4, 4))
    if not np.array_equal(a[3], [0, 0, 0, 1]) or abs(np.linalg.det(a[:3, :3])) < 1e-12:
        raise Invalid('Expected invertible affine part pose')
    return a


def _policy(p):
    keys = ('front_cone_degrees', 'flank_min_lateral', 'flank_max_abs_front',
            'opposed_flank_min_degrees', 'low_min_down', 'low_max_abs_front',
            'rear_min_back')
    if set(p) != set(keys):
        raise Invalid('Policy must explicitly provide ' + ', '.join(keys))
    for k in keys:
        if isinstance(p[k], bool) or not isinstance(p[k], (int, float)) or not np.isfinite(p[k]):
            raise Invalid('Policy values must be finite numbers')
    if not 0 < p['front_cone_degrees'] < 90 or not 0 < p['opposed_flank_min_degrees'] <= 180:
        raise Invalid('Invalid policy angles')
    for k in keys:
        if 'degrees' not in k and not 0 < p[k] <= 1:
            raise Invalid('Invalid policy direction threshold')
    return p


def validate_coverage(manifest, expected_subjects, object_basis, policy, *, base=Path('.')):
    """Return PASS/FAIL/IE for coverage only. All paths resolve against base.

    subjects: [{id, parts:[{id, mesh:{path,sha256}, to_world_4x4}]}].
    views: [{id, subject_id, image:{path,sha256}, camera:{projection:'orthographic',
      convention:'row-vector-world-to-camera'|'column-vector-world-to-camera',
      matrix_3x3}}]. Optional viewport projected_bounds/limits are checked only
    when BOTH supplied; these are declarations, never geometry-derived proof.
    provenance: {producer:binding, helpers:[binding], manifests:[binding]}.
    basis columns are object right/up/front expressed in world coordinates.
    expected_subjects is independent caller intent, never inferred from views.
    """
    base = Path(base).resolve()
    errors, unknown, checks, rows = [], [], [], []

    def check_file(rec, label):
        if not isinstance(rec, dict) or not {'path', 'sha256'} <= set(rec):
            unknown.append(label + ': missing binding'); return None
        sha = rec['sha256']
        if not isinstance(sha, str) or len(sha) != 64 or any(c not in '0123456789abcdef' for c in sha):
            errors.append(label + ': invalid SHA256'); return None
        p = Path(rec['path']); p = p if p.is_absolute() else base / p
        try:
            actual = binding(p)
        except OSError as exc:
            unknown.append(label + ': unavailable: ' + str(exc)); return None
        if actual['sha256'] != sha:
            errors.append(label + ': stale hash'); return None
        checks.append({'label': label, **actual}); return actual

    def parts(subject, label):
        result = {}
        for part in subject.get('parts', []):
            pid = part.get('id')
            if not isinstance(pid, str) or not pid or pid in result:
                raise Invalid(label + ': duplicate/missing part id')
            b = check_file(part.get('mesh'), label + '/' + pid)
            if 'to_world_4x4' not in part:
                unknown.append(label + '/' + pid + ': unknown pose'); pose = None
            else:
                pose = _pose(part['to_world_4x4']).tolist()
            result[pid] = {'mesh': b, 'to_world_4x4': pose}
        if not result:
            unknown.append(label + ': no bound parts')
        return result

    try:
        if manifest.get('schema') != 'frame-view-coverage/v1':
            raise Unknown('Legacy/unknown manifest schema requires explicit normalization; no coverage inferred')
        basis = _rotation(object_basis)
        p = _policy(policy)
        prov = manifest.get('provenance', {})
        check_file(prov.get('producer'), 'producer')
        for kind in ('helpers', 'manifests'):
            if not prov.get(kind):
                unknown.append('Missing ' + kind + ' provenance')
            for i, rec in enumerate(prov.get(kind, [])):
                check_file(rec, kind + '/' + str(i))
        expected, actual = {}, {}
        for dest, data, label in ((expected, expected_subjects, 'expected'),
                                   (actual, manifest.get('subjects', []), 'actual')):
            for subject in data:
                sid = subject.get('id')
                if not isinstance(sid, str) or not sid or sid in dest:
                    raise Invalid('Duplicate/missing ' + label + ' subject id')
                dest[sid] = parts(subject, label + '/' + sid)
        if not expected:
            raise Invalid('Independent expected subjects required')
        if set(actual) != set(expected):
            errors.append('Actual subject set differs from expected')
        for sid in set(actual) & set(expected):
            if set(actual[sid]) != set(expected[sid]):
                errors.append(sid + ': actual part set differs from expected')
            for pid in set(actual[sid]) & set(expected[sid]):
                for field in ('mesh', 'to_world_4x4'):
                    observed, wanted = actual[sid][pid][field], expected[sid][pid][field]
                    if observed is not None and wanted is not None and observed != wanted:
                        errors.append(sid + '/' + pid + ': ' + field + ' differs from expected')
        by_subject = {sid: [] for sid in expected}
        ids = set()
        for view in manifest.get('views', []):
            vid, sid = view.get('id'), view.get('subject_id')
            if not isinstance(vid, str) or not vid or vid in ids:
                raise Invalid('Duplicate/missing view id')
            ids.add(vid)
            if sid not in actual:
                errors.append(vid + ': unknown subject'); continue
            check_file(view.get('image'), 'image/' + vid)
            cam = view.get('camera')
            if not isinstance(cam, dict) or 'matrix_3x3' not in cam or 'convention' not in cam:
                unknown.append(vid + ': missing actual camera matrix/convention'); continue
            if cam.get('projection') != 'orthographic':
                unknown.append(vid + ': unsupported/unknown projection'); continue
            matrix = _rotation(cam['matrix_3x3'])
            convention = cam['convention']
            if convention == 'column-vector-world-to-camera':
                matrix = matrix.T
            elif convention != 'row-vector-world-to-camera':
                unknown.append(vid + ': unsupported/unknown camera convention'); continue
            eye = matrix[:, 2]
            x, y, z = eye @ basis
            roles = []
            if z >= np.cos(np.deg2rad(p['front_cone_degrees'])): roles.append('front')
            if abs(z) <= p['flank_max_abs_front']:
                if x <= -p['flank_min_lateral']: roles.append('left_flank')
                if x >= p['flank_min_lateral']: roles.append('right_flank')
            if -y >= p['low_min_down'] and abs(z) <= p['low_max_abs_front']: roles.append('low')
            if -z >= p['rear_min_back']: roles.append('rear')
            row = {'id': vid, 'subject_id': sid, 'eye_world': eye.tolist(),
                   'eye_in_object_basis': [float(x), float(y), float(z)], 'roles': roles}
            viewport = view.get('viewport', {})
            if 'projected_bounds' in viewport and 'limits' in viewport:
                b = _array(viewport['projected_bounds'], (2, 2))
                lim = _array(viewport['limits'], (2, 2))
                if np.any(b[1] < b[0]) or np.any(lim[1] <= lim[0]):
                    raise Invalid('Invalid declared viewport bounds')
                row['declared_viewport_contains_bounds'] = bool(np.all(b[0] >= lim[0]) and np.all(b[1] <= lim[1]))
                if not row['declared_viewport_contains_bounds']:
                    errors.append(vid + ': declared whole bounds cropped')
            else:
                row['viewport_scope'] = 'NOT_CHECKED_NO_GEOMETRY_QUERY'
            rows.append(row)
            if sid in by_subject: by_subject[sid].append(row)
        coverage = {}
        for sid, views in by_subject.items():
            found = {role: [v['id'] for v in views if role in v['roles']]
                     for role in ('front', 'left_flank', 'right_flank', 'low', 'rear')}
            pairs = []
            for left in views:
                for right in views:
                    if 'left_flank' in left['roles'] and 'right_flank' in right['roles']:
                        dot = np.dot(left['eye_world'], right['eye_world'])
                        angle = float(np.rad2deg(np.arccos(np.clip(dot, -1, 1))))
                        if angle + 1e-9 >= p['opposed_flank_min_degrees']:
                            pairs.append({'left': left['id'], 'right': right['id'], 'separation_degrees': angle})
            missing = [k for k, v in found.items() if not v]
            if not pairs: missing.append('sufficiently_opposed_flanks')
            coverage[sid] = {'roles': found, 'opposed_flank_pairs': pairs, 'missing': missing}
            if missing:
                # Unknown camera/provenance cannot establish absence of coverage.
                target = unknown if unknown else errors
                target.append(sid + ': unestablished roles ' + ', '.join(missing))
    except Unknown as exc:
        unknown.append(str(exc)); coverage = {}
    except (Invalid, TypeError, ValueError, KeyError) as exc:
        errors.append('Invalid contract: ' + str(exc))
        coverage = locals().get('coverage', {})
    return {'schema': 'frame-view-coverage-report/v1',
            'status': 'FAIL' if errors else ('IE' if unknown else 'PASS'),
            'scope': 'Bound declared input identity, pose and geometric camera coverage only; no production promotion',
            'errors': errors, 'insufficient_evidence': unknown, 'coverage': coverage,
            'views': rows, 'verified_bindings': checks, 'policy': policy,
            'object_basis_columns_right_up_front': object_basis,
            'limits': ['No proof the renderer consumed these declarations or rasterized correctly',
                       'No all-surface visibility, occlusion, aesthetic, fit, native or physical approval',
                       'Viewport test, when supplied, checks declared bounds only',
                       'Legacy unknown provenance is IE, without retroactive package revocation'],
            'print_authorized': False, 'publication_authorized': False}


def run(config, output):
    config = Path(config).resolve()
    data = json.loads(config.read_text())
    report = validate_coverage(data['manifest'], data['expected_subjects'],
                               data['object_basis'], data['policy'], base=config.parent)
    report.update(config=binding(config), adapter=binding(__file__))
    output = Path(output)
    if output.exists(): raise FileExistsError('Refusing to overwrite report: ' + str(output))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = run(args.config, args.output)
    print(json.dumps({'status': result['status'], 'report': binding(args.output)}))
    raise SystemExit({'PASS': 0, 'FAIL': 2, 'IE': 3}[result['status']])
