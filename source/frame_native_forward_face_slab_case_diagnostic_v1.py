"""One bound view: add actual BACK HEIGHT forward-side subsets to saved cases."""
from pathlib import Path
import argparse, gc, gzip, hashlib, json, resource, time

import numpy as np
import shapely
from shapely.geometry import Polygon
import frame_native_combined_positive_mid_subset_v1 as m
from frame_native_oblique_film_mask import camera, stock_white
from frame_native_forward_face_positive_slab_v1 import project_forward_face_slab


def run(contract_path, out):
    started=time.monotonic(); c=m.read(m.binding(contract_path))
    m.require(c['producer']==m.binding(__file__), 'Changed diagnostic producer')
    for dep in c['dependencies']:m.checked(dep)
    mixed=m.read(c['mixed_current']); k=m.read(c['config'])
    m.require(mixed['config']==c['config'], 'Changed finite config')
    vi=c['view_index']; base=m.read(c['base_view'])
    m.require(next(q['current'] for q in mixed['views'] if q['view_index']==vi)==c['base_view'], 'Not current mixed view')
    name,elevation,azimuth=k['views'][vi];eye,u,v=camera(elevation,azimuth)
    for label in ('cases','controls'):
        m.require(len(base[label])==(len(k['poses']) if label=='cases' else 3), 'Incomplete view cohort')
    # Exact subject/native/serialized bank bindings and a fresh full partition.
    subject=m.read(c['subject']);packet=m.read(c['back_packet']);assay=m.read(c['back_assay'])
    m.require(subject['back_source_mesh']['sha256']==mixed['source_back']['sha256']==packet['back']['sha256'], 'Wrong actual BACK')
    m.require(subject['front_source_mesh']['sha256']==mixed['source_front']['sha256'], 'Wrong actual FRONT')
    m.require(subject['back_paths']==packet['paths'] and subject['back_bank']==assay['geometry_bank'], 'Wrong paths/bank')
    m.checked(packet['back']);m.checked(packet['paths']);m.checked(assay['geometry_bank'])
    original=m.read(c['original_paired_view'])
    m.require(original['config']==c['config'] and original['view_index']==vi, 'Wrong original bank owner')
    rows=original['actual79_BACK_courses'];m.require(len(rows)==c['expected_back_groups'], 'Missing back groups')
    with np.load(m.checked(packet['paths']), allow_pickle=False) as z:
        a={key:z[key] for key in ('z','height','line')}
    m.require(len(a['z'])==c['expected_back_commands'], 'Wrong native count')
    seen=np.zeros(len(a['z']),bool)
    for i,row in enumerate(rows):
        ids=np.flatnonzero(a['z']==row['TOP_native_mm'])
        m.require(row['group_id']==i and not seen[ids].any() and len(ids)==row['positive_commands'], 'Wrong group partition')
        m.require(hashlib.sha256(ids.tobytes()).hexdigest()==row['command_IDs_sha256'], 'Wrong complete IDs')
        seen[ids]=True
        lo=a['z'][ids]-a['height'][ids]-3.6; hi=a['z'][ids]-3.6
        m.require(row['common_bottom_installed_mm']==float(lo.max()) and row['common_top_installed_mm']==float(hi.min()), 'Not actual common HEIGHT')
        raw=assay['all_courses'][i]
        m.require(row['geometry_descriptor']==assay['geometry_descriptors'][raw['all_native_ref']], 'Wrong complete ink descriptor')
    m.require(seen.all(), 'Omitted native back commands');del a,seen;gc.collect()
    m.require(not out.exists(), 'Preserve earlier diagnostic');out.mkdir(parents=True)
    report=dict(status='FINITE_ACTUAL_BACK_FORWARD_FACE_HEIGHT_SUBSETS_NOT_APPROVAL',producer=m.binding(__file__),contract=m.binding(contract_path),base=c['base_view'],view_index=vi,config=c['config'],subject=c['subject'],cases=[],controls=[],projection_caches=[],print_authorized=False,publication_authorized=False)
    cached={}
    def addition(pose, case_dir):
        # Use the actual outward side of the finite stock BOX. A rear side
        # would invalidate the depth proof even if the low-level helper accepted it.
        center=np.asarray(k['sheet_center_xy'])+np.asarray(pose[:2]); half=np.asarray(k['sheet_xy_mm'])/2
        axis=int(np.argmax(np.abs(eye[:2])))
        coordinate=float(center[axis]+(half[axis] if eye[axis]>0 else -half[axis]))
        key=(axis,coordinate,float(pose[2]))
        if key in cached:return m.geom(cached[key])
        cacheout=out/('cache-%02d'%len(cached));cacheout.mkdir()
        cr=dict(axis=axis,forward_coordinate_mm=coordinate,physical_stock_lo_XY=(center-half).tolist(),physical_stock_hi_XY=(center+half).tolist(),eye=eye.tolist(),back_dz_mm=pose[2],rows=[])
        planes=[]
        with open(assay['geometry_bank']['path'],'rb') as stream:
            for row in rows:
                d=row['geometry_descriptor'];stream.seek(d['offset']);raw=gzip.decompress(stream.read(d['length']))
                m.require(hashlib.sha256(raw).hexdigest()==d['raw_sha256'], 'Changed native bank ink')
                ink=shapely.from_wkb(raw)
                bottom=row['common_bottom_installed_mm']+pose[2];top=row['common_top_installed_mm']+pose[2]
                pr=project_forward_face_slab(ink,bottom,top,axis,coordinate,eye,u,v)
                rec=dict(group_id=row['group_id'],descriptor=d,bottom=bottom,top=top,disposition=pr['disposition'],selected=m.save(cacheout,'ROW-%02d-SELECTED'%row['group_id'],pr['selected']))
                for label in ('raw_affine','projected'):
                    if pr[label] is not None:rec[label]=m.save(cacheout,'ROW-%02d-%s'%(row['group_id'],label),pr[label])
                rec['minimum_actual_depth_margin_mm']=pr['minimum_actual_depth_margin_mm'];cr['rows'].append(rec);m.atom(cacheout/'PREFIX.json',cr)
                m.require(pr['disposition'] in ('EMPTY_FORWARD_FACE_NATIVE_SUBSET','VALID_ACTUAL_HEIGHT_FORWARD_FACE_PRISM'), 'Raw face/slab failure: STOP, no omission')
                if pr['projected'] is not None:planes.append(pr['projected'])
                del ink,raw,pr
        added=shapely.union_all(planes) if planes else Polygon();m.require(added.is_valid,'Invalid positive union')
        cr['positive_projection']=m.save(cacheout,'ADDITIONAL-POSITIVE',added);m.atom(cacheout/'REPORT.json',cr)
        cached[key]=cr['positive_projection'];report['projection_caches'].append(m.binding(cacheout/'REPORT.json'));return added
    for label in ('cases','controls'):
      items=base[label] if label=='cases' else base[label][:-1]
      for i,old in enumerate(items):
        pose=old['pose_dx_dy_dz_mm'];th=old['thickness_mm'];eps=old['epsilon_floor_mm']
        m.require(pose==(k['poses'][i] if label=='cases' else [0,0,0]), 'Changed physical/control pose')
        m.require(th==(1.16 if label=='cases' else .0001), 'Changed actual thickness')
        white,image,_=stock_white(np.asarray(k['sheet_center_xy'])+pose[:2],k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+pose[:2],k['image_xy_mm'],k['floor_z_mm']+pose[2]+eps,th,u,v)
        m.require(white.wkb==m.geom(old['white']).wkb, 'Changed FULL WHITE')
        oldocc=m.geom(old.get('positive_occluder',old.get('paired_positive_occluder')));oldmissing=m.geom(old['uncovered'])
        m.require(white.difference(oldocc).wkb==oldmissing.wkb and old['nominal_white_coverage_complete']==oldmissing.is_empty,'Wrong saved current result')
        # Already positive cases need no additional proof; every unresolved case
        # and both controls receive the same posed forward-face subset method.
        extra=Polygon() if oldmissing.is_empty else addition(pose,out)
        occ=shapely.union_all([oldocc,extra]);missing=white.difference(occ)
        m.require(not oldmissing.is_empty or missing.is_empty, 'Lost previous positive coverage')
        rec=dict(case_index=i,pose=pose,thickness_mm=th,epsilon_floor_mm=eps,white=old['white'],previous_missing=old['uncovered'],positive_occluder=m.save(out,'%s-%02d-OCCLUDER'%(label,i),occ),uncovered=m.save(out,'%s-%02d-UNRESOLVED'%(label,i),missing),complete=missing.is_empty,image_projected_mm2=image.area,image_occluded_mm2=image.intersection(occ).area,image_unoccluded_mm2=image.difference(occ).area)
        m.require(occ.is_valid and missing.is_valid,'Invalid final geometry')
        report[label].append(rec);m.atom(out/'PREFIX.json',report)
    report['controls'].append(base['controls'][-1])
    report.update(complete=sum(q['complete'] for q in report['cases']),total=len(report['cases']),resource=dict(seconds=time.monotonic()-started,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    m.atom(out/'REPORT.json',report);print(json.dumps({'complete':report['complete'],'total':report['total'],'resource':report['resource']}))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--contract',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args();run(args.contract.resolve(),args.output.resolve())
