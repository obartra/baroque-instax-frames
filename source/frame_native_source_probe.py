#!/usr/bin/env python3
"""Configured finite source rays and literal ordered native-target observations.

No area exclusions or automatic manufacturing decisions. Contacts with earlier
material do not prove that material is anchored; future material is separate.
"""
import argparse, json, math
from pathlib import Path
import numpy as np
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from manifold3d import Manifold, Mesh64
from frame_factory import bound, digest, load, save

def observations(config, output):
    config=Path(config).resolve();output=Path(output).resolve()
    if output.exists():raise ValueError('Preserve prior observations; use a new output.')
    k=load(config)
    inputs={n:bound(config.parent,k[n]) for n in ('paths','parse_audit','parse_record','project','sliced','gcode','source_mesh')}
    audit=load(Path(inputs['parse_audit']['path']))
    record=load(Path(inputs['parse_record']['path']))
    if record.get('status')!='COMPLETE':raise ValueError('Completed parse record required.')
    recorded={str(Path(q['path']).resolve()):q['sha256']for q in record['outputs']}
    for n in ('paths','parse_audit'):
        if recorded.get(str(Path(inputs[n]['path']).resolve()))!=inputs[n]['sha256']:
            raise ValueError('Native parse output binding mismatch: '+n)
    argv=record['argv']
    for n in ('project','sliced','gcode'):
        option='--'+n
        if option not in argv or str(Path(argv[argv.index(option)+1]).resolve())!=str(Path(inputs[n]['path']).resolve()):
            raise ValueError('Native parse invocation mismatch: '+n)
    for n in ('project','sliced','gcode'):
        if inputs[n]['sha256']!=audit[n+'_sha256']:raise ValueError('Mismatched native '+n)
    if not audit['embedded_gcode_equal']:raise ValueError('Sliced payload mismatch.')
    T=np.asarray(k['native_to_source_4x4'],dtype=float)
    if (T.shape!=(4,4) or not np.isfinite(T).all() or
        not np.allclose(T[3],[0,0,0,1],rtol=0,atol=1e-12) or
        not np.allclose(T[:3,:3].T@T[:3,:3],np.eye(3),rtol=0,atol=1e-10) or
        abs(np.linalg.det(T[:3,:3])-1)>1e-10):raise ValueError('Explicit proper rigid mm transform required.')
    pitch=k['finite_ray_pitch_mm'];quad=k['bead_buffer_quad_segments'];eps=k['source_crossing_numerical_epsilon_mm']
    if not isinstance(pitch,(int,float)) or not math.isfinite(pitch) or pitch<=0:raise ValueError('Positive finite ray pitch required.')
    if not isinstance(quad,int) or quad<4:raise ValueError('Declare bead buffer resolution >=4.')
    if not isinstance(eps,(int,float)) or not math.isfinite(eps) or not 0<eps<=1e-4:raise ValueError('Declare numerical crossing epsilon, not a physical tolerance.')
    extra=k.get('additional_source_meshes',[])
    if not isinstance(extra,list):raise ValueError('Additional sources require a list of hash-bound positive material solids.')
    inputs['additional_source_meshes']=[bound(config.parent,q)for q in extra]
    source_inputs=[inputs['source_mesh'],*inputs['additional_source_meshes']]
    if len({q['path']for q in source_inputs})!=len(source_inputs):raise ValueError('Duplicate source material input.')
    inverse=np.linalg.inv(T);members=[];native_bounds=[]
    for entry in source_inputs:
        d=np.load(entry['path'],allow_pickle=False);rawv=np.asarray(d['vertices']);f=np.asarray(d['faces'])
        if not np.issubdtype(rawv.dtype,np.number) or np.issubdtype(rawv.dtype,np.complexfloating):
            raise ValueError('Source coordinates must be real numeric arrays before conversion.')
        v=np.asarray(rawv,float)
        if (v.ndim!=2 or v.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3 or not len(v) or not len(f) or
            not np.isfinite(v).all() or not np.issubdtype(f.dtype,np.integer) or f.min()<0 or f.max()>=len(v)):
            raise ValueError('Invalid source triangle arrays.')
        M=Manifold(Mesh64(np.array(v,order='C'),np.array(f,dtype=np.uint64,order='C')))
        if (str(M.status()).split('.')[-1]!='NoError' or M.is_empty() or
            not math.isfinite(M.volume()) or M.volume()<=0):raise ValueError('Valid positive-volume oriented closed source required.')
        members.append(M)
        nativev=np.c_[v,np.ones(len(v))]@inverse.T
        native_bounds.extend([nativev[:,:3].min(axis=0),nativev[:,:3].max(axis=0)])
    raylo=np.min(native_bounds,axis=0)-1;rayhi=np.max(native_bounds,axis=0)+1
    zlo=float(raylo[2]);zhi=float(rayhi[2])
    a=dict(np.load(inputs['paths']['path'],allow_pickle=False));n=len(a['line'])
    if (len(a['offset'])!=n+1 or a['offset'][0]!=0 or a['offset'][-1]!=len(a['points']) or
        np.any(np.diff(a['offset'])<2) or not all(np.isfinite(a[x]).all() for x in ('points','width','height','z')) or
        np.any(a['width']<=0) or np.any(a['height']<=0) or np.any(np.diff(a['line'])<0)):
        raise ValueError('Invalid ordered native arrays.')
    def center(i):return LineString(a['points'][a['offset'][i]:a['offset'][i+1]])
    def bead(i):return center(i).buffer(float(a['width'][i])/2,quad_segs=quad)
    def shape(ids):return unary_union([bead(i)for i in ids])
    def gap(a,b):return None if b.is_empty else float(a.distance(b))
    def transform(x):return (T@np.r_[x,1])[:3]
    def member_ray(M,xy,z_values):
        begin=transform([*xy,zlo]);end=transform([*xy,zhi]);direction=(end-begin)/np.linalg.norm(end-begin)
        raw=[]
        for h in M.ray_cast(begin.tolist(),end.tolist()):
            point=(inverse@np.r_[h.position,1])[:3]
            raw.append((float(point[2]),float(np.dot(np.asarray(h.normal),direction))))
        raw.sort();groups=[]
        for z,normal in raw:
            if groups and abs(z-groups[-1][0][0])<=eps:groups[-1].append((z,normal))
            else:groups.append([(z,normal)])
        crossings=[];ambiguous=False
        for index,group in enumerate(groups):
            signs={int(np.sign(q[1])) for q in group if abs(q[1])>1e-10}
            # From outside a positive material solid, crossings must enter,
            # leave, enter, leave. Parity alone accepts inverted/overlap shells.
            if signs!={-1 if index%2==0 else 1}:ambiguous=True
            crossings.append(float(np.mean([q[0]for q in group])))
        if len(crossings)%2:ambiguous=True
        intervals=[crossings[i:i+2]for i in range(0,len(crossings)-1,2)]
        def lateral_boundary(z):
            query=np.array([*xy,z],float)
            if np.any(query<raylo) or np.any(query>rayhi):return False
            # A vertical ray can run along a vertical side without reporting
            # that coplanar surface. Orthogonal rays detect that boundary too.
            for axis in (0,1):
                lo=query.copy();hi=query.copy();lo[axis]=raylo[axis];hi[axis]=rayhi[axis]
                for hit in M.ray_cast(transform(lo).tolist(),transform(hi).tolist()):
                    point=(inverse@np.r_[hit.position,1])[:3]
                    if np.linalg.norm(point-query)<=eps:return True
            return False
        def inside(z):
            if ambiguous or any(abs(z-q)<=eps for q in crossings) or lateral_boundary(z):return None
            return any(lo<z<hi for lo,hi in intervals)
        return {'native_xy_mm':list(map(float,xy)),'native_vertical_source_intervals_mm':intervals,'ambiguous_crossings':ambiguous,
                'source_contains_at_native_z':[{'z':float(z),'contains':inside(z)}for z in z_values]}
    def ray(xy,z_values):
        parts=[member_ray(M,xy,z_values)for M in members]
        if len(parts)==1:return parts[0]
        # Normal material parts mean set union, never parity/XOR across parts.
        # A known solid member covers another member's uncertain boundary.
        values=[]
        for j,z in enumerate(z_values):
            states=[part['source_contains_at_native_z'][j]['contains']for part in parts]
            state=True if any(s is True for s in states)else(None if any(s is None for s in states)else False)
            values.append({'z':float(z),'contains':state})
        intervals=[]
        for lo,hi in sorted(q for part in parts if not part['ambiguous_crossings']for q in part['native_vertical_source_intervals_mm']):
            if intervals and lo<=intervals[-1][1]:intervals[-1][1]=max(intervals[-1][1],hi)
            else:intervals.append([lo,hi])
        ambiguous=any(part['ambiguous_crossings']for part in parts)
        return {'native_xy_mm':list(map(float,xy)),'native_vertical_source_intervals_mm':intervals,
                'interval_union_complete':not ambiguous,'ambiguous_crossings':ambiguous,
                'source_contains_at_native_z':values,'material_members':parts}
    raw_gcode=Path(inputs['gcode']['path']).read_text().splitlines();rows=[]
    ids_seen=set()
    for target in k['targets']:
        ident=target['id']
        if ident in ids_seen:raise ValueError('Duplicate target identity.')
        ids_seen.add(ident);first,last=target['positive_line_range']
        if first>last:raise ValueError('Reversed positive line interval.')
        ids=np.flatnonzero((a['line']>=first)&(a['line']<=last))
        if not len(ids):raise ValueError('No current positive deposits for '+ident+'; not a repaired feature.')
        z=float(a['z'][ids[0]])
        if np.ptp(a['z'][ids])>1e-8:raise ValueError('Target must occupy one logical height.')
        prior_zs=a['z'][a['z']<z-1e-8];pz=float(prior_zs.max())if len(prior_zs)else None
        height=float(a['height'][ids].max())
        selections={'previous_layer':np.flatnonzero(abs(a['z']-pz)<1e-8)if pz is not None else np.array([],int),
                    'prior_height_band':np.flatnonzero((a['z']>=z-height-1e-8)&(a['z']<z-1e-8)),
                    'strictly_earlier_same_height':np.flatnonzero((abs(a['z']-z)<1e-8)&(a['line']<first)),
                    'strictly_future_same_height':np.flatnonzero((abs(a['z']-z)<1e-8)&(a['line']>last))}
        target_shape=shape(ids);start=Point(a['points'][a['offset'][ids[0]]]).buffer(float(a['width'][ids[0]])/2,quad_segs=quad)
        end=Point(a['points'][a['offset'][ids[-1]+1]-1]).buffer(float(a['width'][ids[-1]])/2,quad_segs=quad)
        contacts={}
        for name,inds in selections.items():
            q=shape(inds);contacts[name]={'positive_command_count':len(inds),'empty':bool(q.is_empty),'target_overlap_mm2':float(q.intersection(target_shape).area),'start_bead_gap_mm':gap(start,q),'end_bead_gap_mm':gap(end,q),'whole_target_gap_mm':gap(target_shape,q)}
        z_queries=target.get('source_probe_native_z_mm',[pz,z]if pz is not None else[z])
        if not z_queries or not all(isinstance(t,(int,float))and math.isfinite(t)for t in z_queries):raise ValueError('Finite source query heights required.')
        samples=[]
        for i in ids:
            line=center(i);segments=max(1,math.ceil(line.length/pitch))
            for distance in np.linspace(0,line.length,segments+1):samples.append(ray(np.asarray(line.interpolate(distance).coords[0]),z_queries))
        rows.append({'id':ident,'positive_line_range':[int(first),int(last)],'z_mm':z,'previous_logical_z_mm':pz,'maximum_extrusion_height_mm':height,'target_nominal_area_mm2':float(target_shape.area),'contacts':contacts,
                     'commands':[{'line':int(a['line'][i]),'raw':raw_gcode[int(a['line'][i])-1],'role':str(a['role'][i]),'width_mm':float(a['width'][i]),'height_mm':float(a['height'][i])}for i in ids],
                     'finite_centerline_source_rays':samples})
    report={'status':'FINITE_DIAGNOSTIC_ONLY_NO_APPROVAL','config':{'path':str(config),'sha256':digest(config)},'script_sha256':digest(__file__),'inputs':inputs,'native_to_source_4x4':T.tolist(),'source_ray_native_z_range_mm':[zlo,zhi],'source_material_semantics':'OR of separately validated oriented positive material solids, preserving internal cavity boundaries; no cross-part parity or fused remeshing.','cases':rows,
            'limits':['Finite centerline samples, not full footprint/source containment.','Nominal bead footprints do not prove real adhesion or calibrated bridging.','Earlier contact may itself be unanchored; trace its root separately. Future contact never anchors a first deposit.','Explicit current line targets do not track relocated or disappeared geometry; fixed baseline comparison and current-source feature mapping remain separate.','Numerically detected boundary or nonalternating/ambiguous source crossings return null, never inferred solid; this is not an exact-arithmetic surface classifier.','Query heights must be justified separately; previous printed top is not previous geometric slice midpoint.','No exclusion by area; no aesthetic, historical, native pair, physical, printing or publication approval.'],'print_authorized':False}
    save(output,report);return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();observations(a.config,a.output)
