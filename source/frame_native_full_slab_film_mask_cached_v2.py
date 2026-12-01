#!/usr/bin/env python3
"""Cache the exercised full-slab calculation, then evaluate one fixed view per job.

This changes orchestration, not capsule/sweep/stock mathematics. Every command,
TOP/HEIGHT group, boundary and fixed view remains included. No physical approval.
"""
from pathlib import Path
import argparse,gzip,hashlib,json
import numpy as np
import shapely
from frame_native_full_slab_film_mask import (project_slab,binding,checked,camera,
    stock_white,validate_config,validate_paths)

def write(p,j):p.write_text(json.dumps(j,indent=2,allow_nan=False)+'\n')
def savegeom(out,name,g):
    raw=shapely.to_wkb(g);p=out/(name+'.wkb.gz');p.write_bytes(gzip.compress(raw,mtime=0))
    return {**binding(p),'uncompressed_WKB_sha256':hashlib.sha256(raw).hexdigest(),
        'geom_type':g.geom_type,'empty':bool(g.is_empty),'area_mm2':float(g.area),
        'bounds':list(g.bounds) if not g.is_empty else []}
def loadgeom(b):
    raw=gzip.decompress(checked(b).read_bytes())
    assert hashlib.sha256(raw).hexdigest()==b['uncompressed_WKB_sha256']
    return shapely.from_wkb(raw)
def contract(config):
    k=json.loads(config.read_text());validate_config({**k,'declared_TOPs_mm':[.2]})
    assert k['course_scope']=='ALL_ACTUAL_POSITIVE_TOP_HEIGHT_GROUPS'
    for b in k['producer_dependencies']:checked(b)
    inputs={n:binding(checked(k[n])) for n in ('actual_paths','parse_audit','source_optical_config','coordinate_and_seat_evidence')}
    for i,b in enumerate(k.get('additional_evidence',[])):inputs['additional_'+str(i)]=binding(checked(b))
    s=json.loads(checked(k['source_optical_config']).read_text())
    for n in ('room_mm','sheet_xy_mm','image_xy_mm','sheet_center_xy','image_center_xy','poses','views','thickness_probes_mm','epsilon_floor_controls_mm'):assert s[n]==k[n],n
    assert s.get('floor_z_mm',s.get('floor_z'))==k['floor_z_mm']
    return k,inputs

def prepare(config,out):
    assert not out.exists();k,inputs=contract(config)
    a=dict(np.load(inputs['actual_paths']['path'],allow_pickle=False));validate_paths(a);n=len(a['line'])
    for key in ('height','volume'):assert a[key].shape==(n,) and np.isfinite(a[key]).all() and np.all(a[key]>0)
    tr=np.asarray(k['native_to_installed_translation_mm'],float)
    tops=[k['floor_z_mm']+p[2]+t for p in k['poses'] for t in k['thickness_probes_mm']]
    tops.extend(k['floor_z_mm']+e+.0001 for e in k['epsilon_floor_controls_mm']);mx=max(tops)
    out.mkdir(parents=True);seen=np.zeros(n,dtype=bool);rows=[]
    provenance={'config':binding(config),'producer':binding(Path(__file__)),'inputs':inputs,'qualified_math_producers':k['producer_dependencies']}
    write(out/'FROZEN-INPUTS.json',provenance)
    for gi,(top,h) in enumerate(np.unique(np.column_stack([a['z'],a['height']]),axis=0)):
        ids=np.flatnonzero((a['z']==top)&(a['height']==h));seen[ids]=True
        lines=[shapely.LineString(a['points'][a['offset'][i]:a['offset'][i+1]]+tr[:2]) for i in ids]
        ink=shapely.union_all(shapely.buffer(lines,a['width'][ids]/2,quad_segs=12));assert ink.is_valid
        bottom=float(top-h+tr[2]);z=float(top+tr[2])
        rows.append(dict(group_id=gi,TOP_native_mm=float(top),HEIGHT_actual_mm=float(h),bottom_installed_mm=bottom,top_installed_mm=z,eligible_whole_slab=bottom>mx,positive_commands=len(ids),command_ids=ids.tolist(),first_line=int(a['line'][ids[0]]),last_line=int(a['line'][ids[-1]]),full_footprint=savegeom(out,'GROUP-'+str(gi),ink)))
        write(out/'GROUP-PREFIX.json',rows);print('Saved group',gi,flush=True)
    assert seen.all() and sum(r['positive_commands'] for r in rows)==n
    j={**provenance,'groups':rows,'actual_positive_commands':n,'actual_course_count':len(np.unique(a['z'])),'exact_TOP_HEIGHT_group_count':len(rows),'maximum_tested_stock_Z_mm':mx,'all_positive_commands_inventoried':True,'print_authorized':False};write(out/'COMPLETE-GROUP-INVENTORY.json',j);return j

def view(config,bank,vi,out):
    assert not out.exists();k,inputs=contract(config);j=json.loads(bank.read_text())
    assert j['config']==binding(config) and j['inputs']==inputs and j['producer']==binding(Path(__file__))
    assert 0<=vi<len(k['views']);name,e,az=k['views'][vi];eye,u,v=camera(e,az);out.mkdir(parents=True)
    projected=[]
    for r in j['groups']:
        ink=loadgeom(r['full_footprint'])
        if r['eligible_whole_slab']:projected.append(project_slab(ink,r['bottom_installed_mm'],r['top_installed_mm'],u,v,j['maximum_tested_stock_Z_mm']))
    occ=shapely.union_all(projected);cases=[];controls=[]
    def evaluate(t,p,eps=0,control=None):
        white,image,_=stock_white(np.asarray(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.asarray(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2]+eps,t,u,v)
        missing=white.difference(occ);idx=len(cases) if control is None else len(controls);prefix=('CASE-' if control is None else 'CONTROL-')+str(vi)+'-'+str(idx)
        return dict(view=name,elevation=e,azimuth=az,thickness_mm=t,pose_dx_dy_dz_mm=p,epsilon_floor_mm=eps,control=control,white=savegeom(out,prefix+'-WHITE',white),uncovered=savegeom(out,prefix+'-UNCOVERED',missing),nominal_white_coverage_complete=bool(missing.is_empty),image_projected_mm2=float(image.area),image_occluded_mm2=float(image.intersection(occ).area),image_unoccluded_mm2=float(image.difference(occ).area))
    for t in k['thickness_probes_mm']:
        for p in k['poses']:cases.append(evaluate(t,p))
    for eps in k['epsilon_floor_controls_mm']:controls.append(evaluate(.0001,[0,0,0],eps,'positive_floor_epsilon'))
    white,_,_=stock_white(k['sheet_center_xy'],k['sheet_xy_mm'],k['image_center_xy'],k['image_xy_mm'],k['floor_z_mm'],k['thickness_probes_mm'][0],u,v)
    controls.append(dict(view=name,control='enclosure_removed_expected_exposure',exposure_detected=not white.is_empty,white=savegeom(out,'REMOVED-'+str(vi),white)))
    r=dict(config=binding(config),bank=binding(bank),producer=binding(Path(__file__)),view_index=vi,view=dict(name=name,eye=eye.tolist(),u=u.tolist(),v=v.tolist(),full_eligible_slab_projection=savegeom(out,'VIEW-'+str(vi)+'-OCCLUDER',occ)),cases=cases,controls=controls,print_authorized=False);write(out/'REPORT.json',r);return r

def combine(config,bank,reports,out):
    assert not out.exists();k,inputs=contract(config);j=json.loads(bank.read_text());assert j['config']==binding(config) and j['inputs']==inputs
    rs=[json.loads(p.read_text()) for p in reports];assert sorted(r['view_index'] for r in rs)==list(range(len(k['views'])))
    for r in rs:
        assert r['config']==binding(config) and r['bank']==binding(bank) and r['producer']==binding(Path(__file__))
        loadgeom(r['view']['full_eligible_slab_projection'])
        for x in r['cases']+r['controls']:
            for n in ('white','uncovered'):
                if n in x:loadgeom(x[n])
        assert len(r['cases'])==len(k['poses'])*len(k['thickness_probes_mm']) and len(r['controls'])==len(k['epsilon_floor_controls_mm'])+1
    rs.sort(key=lambda r:r['view_index']);cases=[c for r in rs for c in r['cases']];controls=[c for r in rs for c in r['controls']]
    summary=[dict(thickness_mm=t,cases=sum(c['thickness_mm']==t for c in cases),cases_with_nonempty_uncovered=sum(c['thickness_mm']==t and not c['nominal_white_coverage_complete'] for c in cases),scope_label=k['thickness_scope_labels'][str(t)]) for t in k['thickness_probes_mm']]
    out.mkdir(parents=True);r={**j,'bank':binding(bank),'view_reports':[binding(p) for p in reports],'views':[r['view'] for r in rs],'cases':cases,'controls':controls,'summary_by_thickness':summary,'cases_total':len(cases),'decision':'COMPLETE_FINITE_NOMINAL_FRONT_SLAB_EVIDENCE_NOT_PHYSICAL_OR_PAIR_APPROVAL','limits':['Same completeQ12 capsule/actualHEIGHT directed-sweep mathematics as original full-slab helper; separate bounded cache/view jobs.','Only entirely above-stock front slabs; back and straddling slabs conservatively omitted.','Fixed finite orthographic views/play/stock probes. Empty floating-point differences are bounded numerical evidence, not exact arithmetic.','Native nominal constant-width geometry, not calibrated physical beads, opacity, adhesion, ancestry or print approval.','Nominal stock and thinner/stress findings remain separate.'],'print_authorized':False};write(out/'REPORT.json',r);return r

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=['prepare','view','combine']);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--bank',type=Path);p.add_argument('--view-index',type=int);p.add_argument('--reports',type=Path,nargs='*');a=p.parse_args()
    if a.phase=='prepare':prepare(a.config.resolve(),a.output.resolve())
    elif a.phase=='view':view(a.config.resolve(),a.bank.resolve(),a.view_index,a.output.resolve())
    else:combine(a.config.resolve(),a.bank.resolve(),a.reports,a.output.resolve())
