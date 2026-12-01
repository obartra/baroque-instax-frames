#!/usr/bin/env python3
"""Conservative finite orthographic masking by actual-native nominal ink planes.

This models each positive command as its complete Q12 round-capsule XY footprint
extruded at constant width through its declared TOP/HEIGHT slab. A horizontal
section strictly inside those slabs is opaque in THIS MODEL. Only sections
strictly above the highest tested stock point may occlude it. Their projected
union is a sufficient, not necessary, enclosure of the visible white silhouette.
No physical opacity, bead spread, perspective, ancestry, or print approval.
"""
from pathlib import Path
import argparse, hashlib, json, math
import numpy as np
import shapely
from shapely.geometry import box, MultiPoint, LineString
from shapely.affinity import affine_transform
from frame_native_parent_contacts import validate as validate_paths


def binding(path):
    p=Path(path).resolve()
    return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}


def checked(item):
    p=Path(item['path']).resolve()
    if binding(p)['sha256']!=item['sha256']: raise ValueError('Stale input: '+str(p))
    return p


def camera(elevation,azimuth):
    if not math.isfinite(elevation) or not 0<elevation<=90 or not math.isfinite(azimuth):
        raise ValueError('Finite orthographic view with positive eye Z required.')
    e,a=map(math.radians,(elevation,azimuth))
    eye=np.array([math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)])
    u=np.array([-math.sin(a),math.cos(a),0.]); v=np.cross(eye,u)
    return eye,u,v


def project_plane(poly,z,u,v):
    # shapely affine ordering: x'=a*x+b*y+xoff; y'=d*x+e*y+yoff.
    return affine_transform(poly,[u[0],u[1],v[0],v[1],u[2]*z,v[2]*z])


def stock_white(sheet_center,sheet_xy,image_center,image_xy,floor,thickness,u,v):
    if thickness<=0 or not math.isfinite(floor+thickness): raise ValueError('Invalid stock slab.')
    sx,sy=np.asarray(sheet_xy)/2; ix,iy=np.asarray(image_xy)/2
    sc=np.asarray(sheet_center); ic=np.asarray(image_center)
    sheet=box(sc[0]-sx,sc[1]-sy,sc[0]+sx,sc[1]+sy)
    image=box(ic[0]-ix,ic[1]-iy,ic[0]+ix,ic[1]+iy)
    if not sheet.covers(image): raise ValueError('Whole image must lie inside the full sheet.')
    vertices=np.array([[sc[0]+x,sc[1]+y,z] for x in (-sx,sx) for y in (-sy,sy)
                       for z in (floor,floor+thickness)])
    uv=np.column_stack([vertices@u,vertices@v])
    silhouette=MultiPoint(uv).convex_hull
    image_projection=project_plane(image,floor+thickness,u,v)
    # For positive eye Z, the flat top-face image is in front of every stock
    # point on its rays. It is wholly inside the box's top-face projection.
    return silhouette.difference(image_projection),image_projection,silhouette


def cover(planes,stock_top,u,v):
    if any(not math.isfinite(z) or z<=stock_top for z,p in planes):
        raise ValueError('Occluder plane must be strictly above EVERY stock point.')
    return shapely.union_all([project_plane(p,z,u,v) for z,p in planes])


def validate_config(k):
    if k['room_mm'] not in ([86.3,54.3,1.2],[54.3,86.3,1.2]): raise ValueError('Working room changed.')
    if k['sheet_xy_mm'] not in ([86,54],[54,86]): raise ValueError('Use the full uncut stock.')
    if k['image_xy_mm'] != ([62,46] if k['sheet_xy_mm']==[86,54] else [46,62]): raise ValueError('Wrong image orientation.')
    if not k['poses'] or not k['views'] or not k['thickness_probes_mm']: raise ValueError('Finite cases required.')
    for key in ('sheet_center_xy','image_center_xy'):
        if len(k[key])!=2 or not np.isfinite(k[key]).all(): raise ValueError('Invalid center '+key)
    if not math.isfinite(k['floor_z_mm']): raise ValueError('Invalid installed stock floor.')
    for p in k['poses']:
        if len(p)!=3 or not np.isfinite(p).all() or p[2]>0: raise ValueError('Invalid stock play pose.')
        if any(abs(d)+s/2>r/2+1e-8 for d,s,r in zip(p[:2],k['sheet_xy_mm'],k['room_mm'])):
            raise ValueError('Stock play outside room.')
    for t in k['thickness_probes_mm']:
        if not math.isfinite(t) or not 0<t<=1.2: raise ValueError('Invalid thickness probe.')
    for name,e,a in k['views']: camera(e,a)
    if not set((.001,.01)).issubset(k['epsilon_floor_controls_mm']): raise ValueError('Retain floor controls.')
    tr=np.asarray(k['native_to_installed_translation_mm'],float)
    if tr.shape!=(3,) or not np.isfinite(tr).all(): raise ValueError('Explicit native translation needed.')
    tops=k['declared_TOPs_mm']
    if not tops or tops!=sorted(set(tops)) or any(not math.isfinite(z) or z<=0 for z in tops): raise ValueError('Invalid fixed courses.')


def run(config,output):
    if output.exists(): raise ValueError('Preserve existing output.')
    k=json.loads(config.read_text()); validate_config(k)
    inputs={name:binding(checked(k[name])) for name in ('actual_paths','parse_audit','source_optical_config','coordinate_and_seat_evidence')}
    # Additional supplied evidence bindings are authenticated, never inherited as approvals.
    for i,item in enumerate(k.get('additional_evidence',[])): inputs['additional_'+str(i)]=binding(checked(item))
    source=json.loads(Path(inputs['source_optical_config']['path']).read_text())
    for key in ('room_mm','sheet_xy_mm','image_xy_mm','sheet_center_xy','image_center_xy','poses','views','thickness_probes_mm','epsilon_floor_controls_mm'):
        if source[key]!=k[key]: raise ValueError('Changed declared source-optical field '+key)
    if source.get('floor_z_mm',source.get('floor_z'))!=k['floor_z_mm']: raise ValueError('Changed installed source floor.')
    a=dict(np.load(inputs['actual_paths']['path'],allow_pickle=False)); validate_paths(a)
    n=len(a['line'])
    for key in ('height','volume'):
        if key not in a or a[key].shape!=(n,) or not np.isfinite(a[key]).all() or np.any(a[key]<=0): raise ValueError('Positive actual '+key+' required.')
    audit=json.loads(Path(inputs['parse_audit']['path']).read_text())
    tr=np.asarray(k['native_to_installed_translation_mm'],float)
    output.mkdir(parents=True,exist_ok=False)
    (output/'FROZEN-INPUTS.json').write_text(json.dumps({'config':binding(config),'producer':binding(__file__),'inputs':inputs},indent=2)+'\n')
    def savegeom(name,g):
        p=output/(name+'.wkb');p.write_bytes(shapely.to_wkb(g));return {**binding(p),'geom_type':g.geom_type,'empty':bool(g.is_empty),'area_mm2':float(g.area),'bounds':list(g.bounds) if not g.is_empty else []}
    plane_rows=[];planes=[]
    for j,z in enumerate(k['declared_TOPs_mm']):
        ids=np.flatnonzero(a['z']==z)
        if not len(ids): raise ValueError('Missing exact declared actual TOP '+str(z))
        # Common plane is strictly inside EVERY retained command slab, even
        # when bridge command heights differ. No course-height guess is used.
        h=float(np.min(a['height'][ids]));pz=float(z-h/2+tr[2])
        lines=[LineString(a['points'][a['offset'][i]:a['offset'][i+1]]+tr[:2]) for i in ids]
        capsules=shapely.buffer(lines,a['width'][ids]/2,quad_segs=12)
        ink=shapely.union_all(capsules)
        if not ink.is_valid: raise ValueError('Invalid nominal course union; no repair authorized.')
        planes.append((pz,ink))
        plane_rows.append({'TOP_native_mm':z,'plane_installed_Z_mm':pz,'minimum_actual_command_height_mm':h,
            'positive_commands':int(len(ids)),'first_line':int(a['line'][ids[0]]),'last_line':int(a['line'][ids[-1]]),
            'all_command_ids':ids.tolist(),'footprint':savegeom('COURSE-'+str(j),ink)})
        print('Complete course',z,len(ids),flush=True)
    cases=[];controls=[];views=[]
    for vi,(name,e,az) in enumerate(k['views']):
        eye,u,v=camera(e,az)
        # Above-stock eligibility checked for EVERY case before its projection.
        max_top=max(k['floor_z_mm']+p[2]+t for p in k['poses'] for t in k['thickness_probes_mm'])
        occ=cover(planes,max_top,u,v);views.append({'name':name,'eye':eye.tolist(),'u':u.tolist(),'v':v.tolist(),'occluder':savegeom('VIEW-'+str(vi)+'-OCCLUDER',occ)})
        def evaluate(t,p,eps=0,control=None):
            floor=k['floor_z_mm']+p[2]+eps
            if any(z<=floor+t for z,g in planes): raise ValueError('Floor control overtops chosen occluder.')
            white,image,silhouette=stock_white(np.asarray(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+p[:2],k['image_xy_mm'],floor,t,u,v)
            missing=white.difference(occ);idx=len(cases) if control is None else len(controls)
            prefix=('CASE-' if control is None else 'CONTROL-')+str(vi)+'-'+str(idx)
            row={'view':name,'elevation':e,'azimuth':az,'thickness_mm':t,'pose_dx_dy_dz_mm':p,'epsilon_floor_mm':eps,
                 'white':savegeom(prefix+'-WHITE',white),'uncovered':savegeom(prefix+'-UNCOVERED',missing),
                 'image_projected_mm2':float(image.area),'image_occluded_mm2':float(image.intersection(occ).area),
                 'image_unoccluded_mm2':float(image.difference(occ).area),'nominal_white_coverage_complete':bool(missing.is_empty)}
            if control: row['control']=control
            return row
        for t in k['thickness_probes_mm']:
            for p in k['poses']: cases.append(evaluate(t,p))
        for eps in k['epsilon_floor_controls_mm']: controls.append(evaluate(.0001,[0,0,0],eps,'positive_floor_epsilon'))
        white,image,_=stock_white(k['sheet_center_xy'],k['sheet_xy_mm'],k['image_center_xy'],k['image_xy_mm'],k['floor_z_mm'],k['thickness_probes_mm'][0],u,v)
        controls.append({'view':name,'control':'enclosure_removed_expected_exposure','exposure_detected':not white.is_empty,'white':savegeom('REMOVED-'+str(vi),white)})
        print('View',name,'complete',flush=True)
    ok=all(r['nominal_white_coverage_complete'] for r in cases) and all(r.get('nominal_white_coverage_complete',r.get('exposure_detected',False)) for r in controls)
    report={'decision':'PASS_CONSERVATIVE_FINITE_NATIVE_NOMINAL_MASK_ONLY' if ok else 'INCOMPLETE_CONSERVATIVE_NATIVE_MASK_PROOF',
        'config':binding(config),'producer':binding(__file__),'inputs':inputs,'gcode_sha256':audit['gcode_sha256'],
        'native_translation_mm':tr.tolist(),'plane_courses':plane_rows,'views':views,'cases':cases,'controls':controls,
        'cases_total':len(cases),'cases_with_nonempty_uncovered':sum(not r['nominal_white_coverage_complete'] for r in cases),
        'limits':['Finite orthographic directions, poses and thicknesses only; no perspective or all-angle claim.',
          'Q12 capsule/slab is nominal actual-command geometry, not calibrated physical bead width or opacity.',
          'Each retained plane lies strictly inside every command TOP/HEIGHT slab and above all tested stock.',
          'All complete positive commands of declared courses are included, with no ROI crop, area cutoff, gap fill or topology repair.',
          'Higher front courses and the whole matching back are omitted; their omission can only weaken this sufficient coverage proof.',
          'Every raw nonempty uncovered geometry is retained in WKB, even numerical residues; no threshold converts it to PASS.',
          'Independent parser provenance, ordered roots, native fidelity, fit and physical acceptance remain separate.'],
        'print_authorized':False}
    (output/'REPORT.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();r=run(args.config.resolve(),args.output.resolve());print(r['decision'])
