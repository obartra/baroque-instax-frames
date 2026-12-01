#!/usr/bin/env python3
"""Current saved Q32 BACK common-HEIGHT positive subset for one fixed view."""
from pathlib import Path
import argparse,gc,gzip,hashlib,json,time,resource
import numpy as np
import shapely
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_common_height_back_positive_prism_v1 as common
import frame_native_current_firstwall042_subject_adapter_v1 as adapter
from frame_native_oblique_film_mask import camera

def run(path,vi):
    t=time.monotonic();c=json.loads(path.read_text());m.require(m.binding(__file__)==c['pure_back_producer'],'Pure BACK producer changed');proof=adapter.install(m.read(c['subject_contract']));k=m.read(c['config']);rows,bank,validation=common.back_courses(m.read(c['back_packet']),m.read(c['back_assay']),c['back_package']);out=Path(c['views'][vi]['pure_back_output']);m.require(not out.exists(),'No repeat');out.mkdir(parents=True)
    name,e,a=k['views'][vi];eye,u,v=camera(e,a);D,n=common.stock_depth_bound(k,eye);r=dict(schema=common.SCHEMA,producer=m.binding(__file__),contract=m.binding(path),config=c['config'],bank=c['front_bank'],view_index=vi,view=dict(name=name,eye=eye.tolist(),u=u.tolist(),v=v.tolist()),global_max_all_stock_camera_depth_mm=D,stock_prism_vertex_evaluations=n,strict_positive_margin_mm=1e-6,courses=[],chunks=[],subject_adapter=proof,actual_back_inventory=validation,scope='Pure BACK common actual HEIGHT prisms at seated pose; translated with stock by paired pZ downstream. Positive subset, not full BACK projection.',print_authorized=False);chunk=[]
    with open(bank['path'],'rb') as f:
      for row in rows:
        d=row['geometry_descriptor'];f.seek(d['offset']);raw=gzip.decompress(f.read(d['length']));m.require(hashlib.sha256(raw).hexdigest()==d['raw_sha256'],'Actual BACK bank raw hash');ink=shapely.from_wkb(raw);del raw;p=common.project_positive_prism(ink,row['common_bottom_installed_mm'],row['common_top_installed_mm'],eye,u,v,D);rec=dict(**row,disposition=p['disposition'],minimum_selected_eye_depth_margin_mm=p['minimum_eye_depth_margin_mm'])
        if rec['disposition']=='CONTRIBUTED_VALID_COMMON_HEIGHT_POSITIVE_PRISM':rec['positive_projection']=m.save(out,'COURSE-%02d-POSITIVE'%row['group_id'],p['swept']);chunk.append(p['swept'])
        elif rec['disposition']=='OMITTED_ENTIRE_NUMERICALLY_INVALID_COURSE':
          stem='COURSE-%02d-INVALID-'%row['group_id'];rec.update(raw_original=m.save(out,stem+'ORIGINAL',ink),raw_selected=m.save(out,stem+'SELECTED',p['selected']),raw_affine=m.save(out,stem+'AFFINE',p['affine']),raw_swept=None if p['swept'] is None else m.save(out,stem+'SWEPT',p['swept']),reason=p['reason']);common.validate_numerical_omission(rec,ink,eye,u,v,D)
        r['courses'].append(rec)
        if len(chunk)==16:r['chunks'].append(m.save(out,'CHUNK-%02d'%len(r['chunks']),shapely.union_all(chunk)));chunk.clear()
        m.atom(out/'PREFIX.json',r);del ink,p
    if chunk:r['chunks'].append(m.save(out,'CHUNK-%02d'%len(r['chunks']),shapely.union_all(chunk)));chunk.clear()
    common.validate_course_inventory(r['courses'],range(79));g=shapely.union_all([m.geom(q) for q in r['chunks']]);m.require(g.is_valid,'Invalid actual pure BACK union');r['back_positive_common_HEIGHT_projection']=m.save(out,'PURE-BACK-COMMON-HEIGHT',g);r['resource']=dict(seconds=time.monotonic()-t,RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);m.atom(out/'REPORT.json',r);print(json.dumps(r['resource']))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--contract',type=Path,required=True);p.add_argument('--view-index',type=int,required=True);a=p.parse_args();run(a.contract.resolve(),a.view_index)
