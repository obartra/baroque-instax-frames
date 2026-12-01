"""Experimental tapered termination for a declared local permanent underside web.

Keeps the original upper ramp plane; thickness/width can only decrease toward
the target. Caller must prove the FULL terminal rectangle is embedded in the
actual source, and check the whole upper carving and every native layer.
"""
from pathlib import Path
import argparse,json,math
import numpy as np
import trimesh
from shapely.geometry import Polygon
import frame_local_rooted_ramp as base


def make_tapered_ramp(*, target_thickness_mm, target_width_mm, **parameters):
    for x in [target_thickness_mm,target_width_mm]:
        if isinstance(x,(bool,np.bool_)) or not isinstance(x,(int,float,np.integer,np.floating)) or not math.isfinite(x) or x<=0:
            raise ValueError('Target thickness and width must be positive finite numbers.')
    t0=parameters['thickness_mm'];w0=parameters['width_mm']
    if target_thickness_mm>t0 or target_width_mm>w0:
        raise ValueError('This primitive only narrows/thins toward its target.')
    _,r=base.make_ramp(**parameters)
    root=np.asarray(parameters['root_xy'],float);target=np.asarray(parameters['target_xy'],float)
    L=r['route_length_mm'];k=r['bed_run_mm'];H=parameters['target_top_z_mm']
    if not H-target_thickness_mm < H:
        raise ValueError('Positive terminal thickness is not representable.')
    u=(target-root)/L;v=np.array([-u[1],u[0]])
    left=target-target_width_mm/2*v;right=target+target_width_mm/2*v
    if np.array_equal(left,right) or not np.isfinite([*left,*right]).all():
        raise ValueError('Positive terminal width is not representable.')
    lower=[(0.,r['root_bottom_mm'])];upper=[(0.,r['root_top_mm'])]
    if 0<k<L:
        lower.append((k,parameters['bed_z_mm']))
        upper.append((k,parameters['bed_z_mm']+t0))
    lower.append((L,H-target_thickness_mm));upper.append((L,H))
    section=Polygon(lower+upper[::-1])
    if not section.is_valid or not math.isfinite(section.area) or section.area<=0:
        raise ValueError('Invalid tapered section.')
    local=trimesh.creation.extrude_polygon(section,1.,engine='earcut')
    p=np.asarray(local.vertices);fraction=p[:,0]/L
    # Endpoint-stable interpolation keeps the declared small terminal cap real.
    width=w0*(1-fraction)+target_width_mm*fraction
    xy=(1-fraction)[:,None]*root+fraction[:,None]*target+((.5-p[:,2])*width)[:,None]*v
    mesh=trimesh.Trimesh(np.c_[xy,p[:,1]],local.faces,process=False)
    if (not np.isfinite(mesh.vertices).all() or not mesh.is_watertight
            or not mesh.is_winding_consistent or not math.isfinite(mesh.volume) or mesh.volume<=0):
        raise ValueError('Tapered prism is not a closed positive solid.')
    cross=np.cross(mesh.triangles[:,1]-mesh.triangles[:,0],mesh.triangles[:,2]-mesh.triangles[:,0])
    if not np.isfinite(cross).all() or np.any(np.hypot.reduce(cross,axis=1)==0):
        raise ValueError('Tapered prism has an unrepresentable or zero-area face.')
    def width_at(s):return w0*(1-s/L)+target_width_mm*(s/L)
    def thick_at(s):
        if s<=k:return t0
        return t0+(target_thickness_mm-t0)*(s-k)/(L-k)
    stations=sorted(set([0.,k,L]));analytic_volume=0.
    for a,b in zip(stations[:-1],stations[1:]):
        f=lambda s:width_at(s)*thick_at(s)
        analytic_volume+=(b-a)/6*(f(a)+4*f((a+b)/2)+f(b))
    footprint=Polygon([root-w0/2*v,left,right,root+w0/2*v])
    cap=np.array([[*left,H-target_thickness_mm],[*right,H-target_thickness_mm],[*right,H],[*left,H]])
    actual_cap=mesh.vertices[p[:,0]==L]
    rows=lambda a:a[np.lexsort(a.T[::-1])]
    if actual_cap.shape!=(4,3) or not np.array_equal(rows(actual_cap),rows(cap)):
        raise ValueError('Actual terminal cap differs from its declared full rectangle.')
    r.pop('normal_thickness_on_slope_mm')
    r.pop('vertical_thickness_mm');r.pop('width_mm')
    r.pop('ramp_rise_mm');r.pop('ramp_run_mm')
    r.update(formula='Upper plane unchanged; lower rises as vertical thickness tapers; width interpolates linearly along route.',
        root_width_mm=w0,target_width_mm=target_width_mm,
        root_vertical_thickness_mm=t0,target_vertical_thickness_mm=target_thickness_mm,
        upper_face_rise_mm=H-r['root_top_mm'],
        lower_face_rise_mm=H-target_thickness_mm-r['root_bottom_mm'],
        bed_contact_area_mm2=k*(width_at(0)+width_at(k))/2,
        volume_mm3=float(mesh.volume),analytic_volume_mm3=float(analytic_volume),
        footprint_wkt=footprint.wkt,section_s_z_wkt=section.wkt,
        upper_ramp_angle_above_bed_deg=parameters['angle_above_bed_deg'],
        lower_ramp_angle_above_bed_deg=math.degrees(math.atan(math.tan(math.radians(parameters['angle_above_bed_deg']))+(t0-target_thickness_mm)/(L-k))),
        terminal_rectangle_vertices=cap.tolist(),
        full_terminal_containment='REQUIRED_ON_ACTUAL_SOURCE; not established by primitive',
        exposed_terminal_surface='MUST_BE_ZERO_AFTER_SOURCE_UNION',
        print_authorized=False,approval=False)
    return mesh,r


def run(config,output):
    config=Path(config).resolve();output=Path(output).resolve()
    if output.exists():raise ValueError('Preserve previous results; use a new output.')
    k=json.loads(config.read_text())
    if k.get('scope')!='DECLARED_LOCAL_TAPERED_UNDERSIDE_RAMP_PROSPECT':raise ValueError('Explicit tapered prospect scope required.')
    actual=base.binding(base.__file__)
    if k.get('base_helper')!=actual:raise ValueError('Bind the exact imported base helper.')
    if not isinstance(k.get('input_evidence'),list)or not k['input_evidence']:raise ValueError('Bind source/root/terminal-patch evidence.')
    evidence=[]
    for item in k['input_evidence']:
        p=Path(item['path']);p=p if p.is_absolute()else config.parent/p
        b=base.binding(p)
        if b['sha256']!=item['sha256']:raise ValueError('Stale input evidence.')
        evidence.append(b)
    m,r=make_tapered_ramp(**k['ramp']);output.mkdir(parents=True)
    p=output/'Declared-Tapered-Local-Ramp-PROSPECT.npz';np.savez_compressed(p,vertices=m.vertices,faces=m.faces)
    r.update(config=base.binding(config),producer=base.binding(__file__),base_helper=actual,
             input_evidence=evidence,artifact=base.binding(p),publication_authorized=False)
    (output/'TAPERED-RAMP-PROSPECT.json').write_text(json.dumps(r,indent=2)+'\n')
    return r


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(run(a.config,a.output),indent=2))
