"""Construct one declared permanent planar underside ramp; never chooses anatomy.

The front's source, rooted corridor, complete affected feature, exclusion volumes
and target contact must be established by the caller. This analytic primitive is
not a support generator, source repair, appearance approval or printable pair.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math

import numpy as np
import trimesh
from shapely.geometry import Polygon

P2S_BUILD_SPAN_MM = 256.0


def make_ramp(*, root_xy, target_xy, bed_z_mm, target_top_z_mm,
              thickness_mm, width_mm, angle_above_bed_deg,
              minimum_bed_run_mm, attachment_mode):
    root_raw = np.asarray(root_xy)
    target_raw = np.asarray(target_xy)
    if root_raw.shape != (2,) or target_raw.shape != (2,):
        raise ValueError('Root and target must be explicit XY pairs.')
    # Inspect original elements before NumPy can promote mixed bool/int lists.
    coordinate_values = [*root_xy, *target_xy]
    scalars = [bed_z_mm, target_top_z_mm, thickness_mm, width_mm,
               angle_above_bed_deg, minimum_bed_run_mm]
    if (root_raw.dtype.kind not in 'fiu' or target_raw.dtype.kind not in 'fiu'
            or any(isinstance(x,(bool,np.bool_)) or not isinstance(x,(int,float,np.integer,np.floating)) for x in [*coordinate_values,*scalars])):
        raise ValueError('Coordinates and parameters must be real numbers, not booleans or numeric strings.')
    root = np.asarray(root_raw, dtype=float)
    target = np.asarray(target_raw, dtype=float)
    if root.shape != (2,) or target.shape != (2,):
        raise ValueError('Root and target must be explicit XY pairs.')
    values = [*root, *target, bed_z_mm, target_top_z_mm, thickness_mm,
              width_mm, angle_above_bed_deg, minimum_bed_run_mm]
    if not np.isfinite(values).all():
        raise ValueError('Every coordinate and parameter must be finite.')
    if attachment_mode not in ['BED_WEB', 'EXISTING_ROOT']:
        raise ValueError('Declare BED_WEB or EXISTING_ROOT attachment explicitly.')
    if thickness_mm <= 0 or width_mm <= 0 or minimum_bed_run_mm < 0:
        raise ValueError('Positive thickness/width and nonnegative bed run required.')
    if attachment_mode == 'BED_WEB' and minimum_bed_run_mm <= 0:
        raise ValueError('A bed-web attachment requires a positive finite bed run.')
    if attachment_mode == 'EXISTING_ROOT' and minimum_bed_run_mm != 0:
        raise ValueError('Existing-root mode has no assumed bed contact; declare bed run zero.')
    if max(width_mm, thickness_mm, minimum_bed_run_mm) > math.hypot(P2S_BUILD_SPAN_MM,P2S_BUILD_SPAN_MM):
        raise ValueError('Ramp exceeds the declared P2S manufacturing envelope.')
    if not 0 < angle_above_bed_deg < 90:
        raise ValueError('Angle must be strictly between bed and vertical.')
    with np.errstate(over='raise', invalid='raise'):
        try: direction = target - root
        except FloatingPointError as exc:
            raise ValueError('Coordinate difference is not representable.') from exc
    length = math.hypot(*direction)
    if not math.isfinite(length) or length > math.hypot(P2S_BUILD_SPAN_MM,P2S_BUILD_SPAN_MM):
        raise ValueError('Ramp exceeds the declared P2S manufacturing envelope.')
    if length <= 0:
        raise ValueError('A ramp cannot have coincident root and target.')
    rise = target_top_z_mm - thickness_mm - bed_z_mm
    if not math.isfinite(rise) or rise > P2S_BUILD_SPAN_MM or target_top_z_mm-bed_z_mm > P2S_BUILD_SPAN_MM:
        raise ValueError('Ramp height exceeds the declared P2S manufacturing envelope.')
    if rise <= 0:
        raise ValueError('Target must need a positive upslope above the bed web.')
    tangent = math.tan(math.radians(angle_above_bed_deg))
    if not math.isfinite(tangent) or tangent <= 0:
        raise ValueError('Angle tangent is not representable as a positive finite number.')
    run = rise / tangent
    if not all(math.isfinite(x) for x in [tangent,run,width_mm*thickness_mm*length]):
        raise ValueError('Derived ramp geometry is not finite.')
    extrapolated_bed_run = length - run
    if 0 < run < length and not 0 < extrapolated_bed_run < length:
        raise ValueError('Positive ramp run is not representable within the declared route.')
    bed_run = max(0., extrapolated_bed_run)
    if attachment_mode == 'BED_WEB' and bed_run < minimum_bed_run_mm:
        raise ValueError('Declared root cannot supply the required bed run at this angle; change the design, not the angle silently.')
    # Lower b(s)=bed+max(0,rise-tan(angle)*(length-s)); upper=b(s)+t.
    root_bottom = bed_z_mm+max(0., rise-tangent*length)
    lower = [(0., root_bottom)]
    upper = [(0., root_bottom+thickness_mm)]
    if 0 < bed_run < length:
        lower.append((bed_run,bed_z_mm))
        upper.append((bed_run,bed_z_mm+thickness_mm))
    lower.append((length,target_top_z_mm-thickness_mm))
    upper.append((length,target_top_z_mm))
    section = Polygon(lower+upper[::-1])
    if not section.is_valid or section.area <= 0:
        raise ValueError('Invalid analytic ramp cross-section.')
    u = direction / length
    v = np.array([-u[1], u[0]])
    footprint = Polygon([
        root-width_mm/2*v, target-width_mm/2*v,
        target+width_mm/2*v, root+width_mm/2*v,
    ])
    coordinates=np.asarray(footprint.exterior.coords)
    if (not np.isfinite(coordinates).all() or not math.isfinite(footprint.area)
            or not footprint.is_valid or footprint.area <= 0
            or np.any(np.ptp(coordinates,axis=0)>P2S_BUILD_SPAN_MM)):
        raise ValueError('Footprint is degenerate or exceeds the P2S envelope.')
    local = trimesh.creation.extrude_polygon(section, width_mm, engine='earcut')
    p = np.asarray(local.vertices)
    # Proper orientation: section [s,z] plus extrusion e maps to [s,-e,z].
    xy = root + p[:, 0, None]*u + (width_mm/2-p[:, 2, None])*v
    mesh = trimesh.Trimesh(np.column_stack([xy, p[:, 1]]), local.faces, process=False)
    if (not np.isfinite(mesh.vertices).all() or not math.isfinite(mesh.volume)
            or not mesh.is_watertight or not mesh.is_winding_consistent or mesh.volume <= 0):
        raise ValueError('Closed positive oriented ramp construction failed.')
    report = {
        'formula': 'lower=bed+max(0,rise-tan(angle)*(length-s)); upper=lower+thickness',
        'declared_build_envelope_span_mm': P2S_BUILD_SPAN_MM,
        'route_length_mm': length, 'ramp_rise_mm': rise,
        'ramp_run_mm': run, 'bed_run_mm': bed_run,
        'extrapolated_bed_run_mm': extrapolated_bed_run,
        'attachment_mode': attachment_mode,
        'angle_above_bed_deg': angle_above_bed_deg,
        'vertical_thickness_mm': thickness_mm,
        'normal_thickness_on_slope_mm': thickness_mm*math.cos(math.radians(angle_above_bed_deg)),
        'width_mm': width_mm, 'bed_contact_area_mm2': bed_run*width_mm,
        'volume_mm3': float(mesh.volume),
        'analytic_volume_mm3': width_mm*thickness_mm*length,
        'footprint_wkt': footprint.wkt, 'section_s_z_wkt': section.wkt,
        'root_bottom_mm': root_bottom,
        'root_top_mm': root_bottom+thickness_mm,
        'target_top_mm': target_top_z_mm,
        'whole_feature_supported': 'NOT_ESTABLISHED_BY_PRIMITIVE',
        'root_target_weld_and_exclusion_checks': 'REQUIRED_ON_COMPLETE_ASSEMBLY',
        'native_layer_ancestry': 'NOT_ESTABLISHED_BY_PRIMITIVE',
    }
    return mesh, report


def binding(p):
    p = Path(p).resolve()
    return {'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}


def run(config, output):
    config = Path(config).resolve()
    output = Path(output).resolve()
    if output.exists():
        raise ValueError('Preserve previous results; choose a fresh output.')
    k = json.loads(config.read_text())
    if k.get('scope') != 'DECLARED_LOCAL_UNDERSIDE_RAMP_PROSPECT':
        raise ValueError('Explicit prospect scope required.')
    if not isinstance(k.get('input_evidence'), list) or not k['input_evidence']:
        raise ValueError('Bind source/root/target evidence before building.')
    evidence = []
    for item in k['input_evidence']:
        p = Path(item['path'])
        if not p.is_absolute(): p = config.parent/p
        actual = binding(p)
        if actual['sha256'] != item['sha256']:
            raise ValueError('Stale ramp input evidence: '+str(p))
        evidence.append(actual)
    mesh, report = make_ramp(**k['ramp'])
    output.mkdir(parents=True)
    artifact = output/'Declared-Local-Ramp-PROSPECT.npz'
    np.savez_compressed(artifact, vertices=mesh.vertices, faces=mesh.faces)
    report.update(config=binding(config), producer=binding(__file__), input_evidence=evidence,
                  artifact=binding(artifact), print_authorized=False,
                  publication_authorized=False, approval=False)
    (output/'RAMP-PROSPECT.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    print(json.dumps(run(a.config, a.output), indent=2))
