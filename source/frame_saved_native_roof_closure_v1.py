#!/usr/bin/env python3
"""Read small saved native roof solids; separate vertical cover from planar closure.

No source/body/native regeneration, material repair, numerical zeroing or approval.
"""
from pathlib import Path
import gzip
import hashlib
import importlib.util
import json
import sys
import time

import manifold3d as mf
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point


def binding(p):
    p = Path(p).resolve()
    return dict(path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def run(config):
    start = time.monotonic()
    config = Path(config).resolve()
    k = json.loads(config.read_text())
    out = Path(k['output'])
    out.mkdir(exist_ok=False)
    for b in k['bindings']:
        if binding(b['path']) != b:
            raise ValueError('Stale input: ' + b['path'])
    spec = importlib.util.spec_from_file_location('frozen_partition', k['partition_helper']['path'])
    part = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(part)
    stream = (out / 'ALL-GEOMETRY.wkb.gz').open('wb')
    descriptors = []

    def emit(q, label):
        raw = shapely.to_wkb(q)
        data = gzip.compress(raw, mtime=0)
        row = dict(label=label, offset=stream.tell(), length=len(data),
                   raw_sha256=hashlib.sha256(raw).hexdigest(),
                   type=q.geom_type, empty=q.is_empty, valid=q.is_valid,
                   area_descriptor_mm2=q.area, bounds=list(q.bounds) if not q.is_empty else [])
        descriptors.append(row)
        stream.write(data)
        return len(descriptors)-1

    def arrays(b):
        with np.load(b['path'], allow_pickle=False) as a:
            return a['vertices'].copy(), a['faces'].copy()

    def shadow(v, f, label):
        triangles = v[f][:, :, :2]
        polygons, nonarea = [], []
        for i, t in enumerate(triangles):
            p = Polygon(t)
            if p.area > 0:
                if not p.is_valid:
                    raise ValueError('Invalid positive triangle projection')
                polygons.append(p)
            else:
                q = LineString(t) if np.any(t != t[0]) else Point(t[0])
                nonarea.append(dict(face=i, geometry_ref=emit(q, label+'-zero-area-face')))
        q = shapely.union_all(polygons) if polygons else Polygon()
        if not q.is_valid:
            raise ValueError('Invalid projection union')
        return q, dict(projection_ref=emit(q, label), all_face_count=len(f),
                       positive_area_face_count=len(polygons), all_nonarea_faces=nonarea)

    rows = []
    for site in k['sites']:
        v, f = arrays(site['native_within_roof'])
        rv, rf = arrays(site['original_roof'])
        native, native_desc = shadow(v, f, 'native-roof-shadow')
        roof, roof_desc = shadow(rv, rf, 'entire-original-roof-shadow')
        # A constant-XY prism section is valid between consecutive vertex Zs
        # only when every triangle is horizontal or vertical in projection.
        t = v[f]
        horizontal = np.all(t[:, :, 2] == t[:, :1, 2], axis=1)
        cross_z = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])[:, 2]
        vertical = cross_z == 0
        slanted = np.flatnonzero(~horizontal & ~vertical)
        np.savez_compressed(out / ('SITE-%s-TRIANGLE-CLASSIFICATION.npz' % site['id']),
                            horizontal_face_ids=np.flatnonzero(horizontal),
                            vertical_face_ids=np.flatnonzero(vertical),
                            nonprismatic_face_ids=slanted)
        missing = roof.difference(native)
        zlo, zhi = float(rv[:, 2].min()), float(rv[:, 2].max())
        levels = np.unique(np.r_[zlo, zhi, v[:, 2]])
        levels = levels[(levels >= zlo) & (levels <= zhi)]
        M = mf.Manifold(mf.Mesh64(np.asarray(v, np.float64), np.asarray(f, np.uint64)))
        if str(M.status()) != 'Error.NoError':
            raise ValueError('Invalid saved native manifold')
        intervals = []
        for i, (a, b) in enumerate(zip(levels[:-1], levels[1:])):
            mid = float(a+(b-a)/2)
            if not a < mid < b:
                intervals.append(dict(z_interval=[float(a), float(b)],
                                      status='NO_REPRESENTABLE_INTERIOR_FLOAT_RETAINED'))
                continue
            loops = [np.asarray(q, np.float64) for q in M.slice(mid).to_polygons()]
            offset = np.r_[0, np.cumsum([len(q) for q in loops])]
            lp = out / ('SITE-%s-INTERVAL-%03d-RAW-LOOPS.npz' % (site['id'], i))
            np.savez_compressed(lp, points=np.concatenate(loops) if loops else np.empty((0, 2)), offset=offset)
            material, detail = part.partition(loops, emit)
            deficit = roof.difference(material)
            intervals.append(dict(z_interval=[float(a), float(b)], sample_z=mid,
                                  raw_loops=binding(lp), partition=detail,
                                  section_material_ref=emit(material, 'complete-positive-section'),
                                  full_roof_not_native_ref=emit(deficit, 'full-roof-minus-native-section'),
                                  full_roof_covered=deficit.is_empty))
        row = dict(site=site['id'], native=site['native_within_roof'], original_roof=site['original_roof'],
                   native_projection=native_desc, original_roof_projection=roof_desc,
                   full_roof_vertical_uncovered_ref=emit(missing, 'full-roof-vertical-uncovered'),
                   full_roof_vertical_cover=missing.is_empty,
                   all_native_triangles_prismatic=not len(slanted), nonprismatic_face_count=len(slanted),
                   exact_interval_profile_valid=not len(slanted),
                   all_intervals=intervals,
                   full_roof_closed_plane_intervals=[r['z_interval'] for r in intervals if r.get('full_roof_covered')])
        rows.append(row)
        (out / 'PREFIX.json').write_text(json.dumps(rows, indent=2)+'\n')
    stream.close()
    result = dict(status='SAVED_NATIVE_ROOF_CLOSURE_EVIDENCE_NOT_APPROVAL', contract=binding(config),
                  producer=binding(__file__), rows=rows, geometry_bank=binding(out/'ALL-GEOMETRY.wkb.gz'),
                  geometry_descriptors=descriptors, seconds=time.monotonic()-start,
                  limits=['Projection proves vertical nominal coverage only; it does not by itself prove a closed continuous roof or mechanical strength.',
                          'Complete original roof footprint retained, not just a smaller convenient core.',
                          'All actual HEIGHT seam intervals and nonarea faces retained; no epsilon or area cutoff.',
                          'Mid-interval sections characterize whole intervals only for verified horizontal/vertical prism triangles.',
                          'No physical fit, strength, support-free-start, sculpture, printing or publication approval.'])
    p = out/'REPORT.json'
    p.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(report=binding(p), seconds=result['seconds'], sites=[
        {a:r[a] for a in ['site', 'full_roof_vertical_cover', 'all_native_triangles_prismatic', 'full_roof_closed_plane_intervals']}
        for r in rows])))


if __name__ == '__main__':
    run(sys.argv[1])
