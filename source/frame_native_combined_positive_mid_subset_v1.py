#!/usr/bin/env python3
"""Finite paired nominal masking by complete saved native positive MID subsets.

Different explicit method from Q12 whole-slab sweeps. No body/native generation.
"""
from pathlib import Path
import argparse,collections,gc,gzip,hashlib,itertools,json,math,os,resource,signal,threading,time
import numpy as np
import shapely
from shapely.geometry import Polygon,box
from shapely.affinity import affine_transform
from frame_native_oblique_film_mask import camera,stock_white

def require(x,message):
    if not x:raise ValueError(message)
def digest(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def binding(p):return dict(path=str(Path(p).resolve()),sha256=digest(p))
def checked(b):require(digest(b['path'])==b['sha256'],'Stale binding '+b['path']);return Path(b['path'])
def read(b):return json.loads(checked(b).read_text())
def rawgeom(raw):return shapely.from_wkb(raw)
def geom(b):
    raw=gzip.decompress(checked(b).read_bytes());require(hashlib.sha256(raw).hexdigest()==b['uncompressed_WKB_sha256'],'WKB binding mismatch');g=rawgeom(raw)
    require(g.geom_type==b['geom_type'] and bool(g.is_empty)==b['empty'] and float(g.area)==b['area_mm2'] and ([] if g.is_empty else list(g.bounds))==b['bounds'],'Geometry metadata mismatch');return g

def save(out,name,g):
    raw=shapely.to_wkb(g);p=out/(name+'.wkb.gz');p.write_bytes(gzip.compress(raw,mtime=0));return dict(**binding(p),uncompressed_WKB_sha256=hashlib.sha256(raw).hexdigest(),empty=bool(g.is_empty),area_mm2=float(g.area),bounds=[] if g.is_empty else list(g.bounds),geom_type=g.geom_type,valid=bool(g.is_valid))
def atom(p,r):
    tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n');tmp.replace(p)
def validate_front(k,b):
    require(k['native_to_installed_translation_mm']==[-128,-128,0],'Unexpected front native installation');checked(k['actual_paths']);checked(k['parse_audit'])
    require(b['config']==binding(k['_config_path']),'Bank config mismatch');require(b['inputs']['actual_paths']==k['actual_paths'],'Bank paths mismatch');require(b['inputs']['parse_audit']==k['parse_audit'],'Bank audit mismatch')
    for dep in k['producer_dependencies']:checked(dep)
    with np.load(k['actual_paths']['path'],allow_pickle=False) as z:
        a={key:z[key] for key in ('z','height','line','width','volume')}
    n=len(a['z']);require(n==738647 and len(b['groups'])==138,'Changed complete front counts')
    require(all(np.isfinite(v).all() for v in a.values()),'Nonfinite paths');require(np.all(a['height']>0) and np.all(a['width']>0) and np.all(a['volume']>0),'Nonpositive paths');seen=np.zeros(n,bool);groupkeys=[]
    for gi,g in enumerate(b['groups']):
        require(g['group_id']==gi,'Front group ordering');top,h=g['TOP_native_mm'],g['HEIGHT_actual_mm'];ids=np.array(g['command_ids'],dtype=np.int64);expected=np.flatnonzero((a['z']==top)&(a['height']==h));require(np.array_equal(ids,expected) and not seen[ids].any(),'Front complete command partition');seen[ids]=True
        require(g['positive_commands']==len(ids) and g['first_line']==int(a['line'][ids[0]]) and g['last_line']==int(a['line'][ids[-1]]),'Front counts/lines');require(g['bottom_installed_mm']==top-h and g['top_installed_mm']==top,'Front slab translation');mid=(g['bottom_installed_mm']+g['top_installed_mm'])/2;require(top-h<mid<top,'Front MID interior');g['MID_installed_mm']=mid;g['command_id_range']=[int(ids[0]),int(ids[-1])];g['command_IDs_sha256']=hashlib.sha256(ids.tobytes()).hexdigest();groupkeys.append((top,h));del g['command_ids']
    require(seen.all() and len(set(groupkeys))==138,'Front inventory incomplete');del a,seen,ids,expected;gc.collect();return dict(positive_commands=n,groups=138,translation=[-128,-128,0],actual_partition_verified=True)

def validate_back(packet,assay,package_binding):
    checked(packet['paths']);checked(packet['parse_audit']);package=read(package_binding);require(package['native_input']==packet['editable'],'Back package/native packet binding');checked(packet['editable'])
    require(package['pose_translation']==[128,128,3.6],'Back package placement');require(package['sources'][0]['sha256']=='9915072ddd79cced0d25e68ef0cabec3374ee9043bce4687018498df345fe241','Back exact subject');require(assay['geometry_bank']['sha256']==digest(assay['geometry_bank']['path']),'Back bank hash');bankfile=assay['geometry_bank'];descriptors=assay['geometry_descriptors'];rows=[]
    with np.load(packet['paths']['path'],allow_pickle=False) as z:a={key:z[key] for key in ('z','height','line','width','volume')}
    n=len(a['z']);require(n==64916 and len(assay['all79courses'])==79,'Back complete counts');require(all(np.isfinite(v).all() for v in a.values()) and np.all(a['height']>0) and np.all(a['width']>0) and np.all(a['volume']>0),'Back nonpositive/nonfinite paths');seen=np.zeros(n,bool)
    for i,row in enumerate(assay['all79courses']):
        ids=np.flatnonzero(a['z']==row['TOP']);require(row['course']==i and row['command_ids']==[int(ids[0]),int(ids[-1])] and not seen[ids].any(),'Back complete command partition');seen[ids]=True;tops=a['z'][ids]-3.6;bottoms=tops-a['height'][ids];mid=row['installed_MID'];require(np.all(mid>bottoms) and np.all(mid<tops),'Back MID outside actual HEIGHT');d=descriptors[row['all_native_ref']];require(d['label']=='all_nominal_native_ink','Back wrong saved ink descriptor');rows.append(dict(group_id=i,positive_commands=len(ids),TOP_native_mm=row['TOP'],MID_installed_mm=mid,minimum_interior_clearance_mm=float(min(np.min(mid-bottoms),np.min(tops-mid))),command_id_range=[int(ids[0]),int(ids[-1])],command_IDs_sha256=hashlib.sha256(ids.tobytes()).hexdigest(),geometry_descriptor=d))
    require(seen.all(),'Back inventory incomplete');del a,seen,ids,tops,bottoms;gc.collect();return rows,bankfile,dict(positive_commands=n,groups=79,translation=[-128,-128,-3.6],actual_partition_verified=True,package=binding(Path(packet['editable']['path']).parent/'PACKAGE-REPORT.json'))

def slim_baseline(b):
    r=read(b);result={key:r[key] for key in ('view','cases','controls')};return result

def stock_vertices(k,pose,thickness,epsilon=0):
    c=np.asarray(k['sheet_center_xy'])+pose[:2];h=np.asarray(k['sheet_xy_mm'])/2;bottom=k['floor_z_mm']+pose[2]+epsilon
    return [(x,y,z) for x,y,z in itertools.product([c[0]-h[0],c[0]+h[0]],[c[1]-h[1],c[1]+h[1]],[bottom,bottom+thickness])]

def halfplane_rectangle(eye,z,D,margin):
    points=[(-100.,-100.),(100.,-100.),(100.,100.),(-100.,100.)];limit=D+margin-eye[2]*z;new=[]
    for a,b in zip(points,points[1:]+points[:1]):
        da=eye[0]*a[0]+eye[1]*a[1]-limit;db=eye[0]*b[0]+eye[1]*b[1]-limit
        if da>=0:new.append(a)
        if (da>=0)!=(db>=0):
            f=da/(da-db);new.append((a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1])))
    return Polygon(new) if len(new)>=3 else Polygon()

def select(g,eye,z,D,margin):
    if g.is_empty:return g,None
    xmin,ymin,xmax,ymax=g.bounds;require(max(abs(xmin),abs(xmax),abs(ymin),abs(ymax))<99,'Ink outside finite clipping rectangle');depths=[eye[0]*x+eye[1]*y+eye[2]*z for x,y in itertools.product([xmin,xmax],[ymin,ymax])]
    if min(depths)>=D+margin:part=g
    elif max(depths)<D+margin:part=Polygon()
    else:part=g.intersection(halfplane_rectangle(eye,z,D,margin))
    if part.is_empty:return part,None
    c=shapely.get_coordinates(part);minimum=float(np.min(c@eye[:2]+eye[2]*z));require(minimum>D,'Clipping failed strict positive depth');return part,minimum-D

def baseline_check(base,case,white,missing,control_index=None):
    rows=base['cases'] if control_index is None else base['controls'];index=case['_index'] if control_index is None else control_index;old=rows[index]
    for key in ('view','elevation','azimuth','thickness_mm','pose_dx_dy_dz_mm','epsilon_floor_mm','control'):require(old[key]==case[key],'Baseline tuple mismatch '+key)
    require(shapely.to_wkb(geom(old['white']))==shapely.to_wkb(white),'Baseline white WKB mismatch');return dict(old_uncovered=old['uncovered'],old_empty=old['uncovered']['empty'],new_empty=missing.is_empty)

def validate_saved_view(path,k):
    r=json.loads(path.read_text());vi=r['view_index'];name,e,az=k['views'][vi];eye,u,v=camera(e,az);require(r['view']==dict(name=name,eye=eye.tolist(),u=u.tolist(),v=v.tolist()),'Saved camera mismatch');occ=geom(r['positive_MID_subset_occluder']);require(occ.is_valid,'Invalid saved occluder')
    tuples=[(t,p,0,None) for t in k['thickness_probes_mm'] for p in k['poses']];controls=[(.0001,[0,0,0],eps,'positive_floor_epsilon') for eps in k['epsilon_floor_controls_mm']];require(len(r['cases'])==30 and len(r['controls'])==3,'Case/control row counts')
    for rows,expected in [(r['cases'],tuples),(r['controls'][:-1],controls)]:
        for c,(th,p,eps,kind) in zip(rows,expected):
            require([c['view'],c['elevation'],c['azimuth'],c['thickness_mm'],c['pose_dx_dy_dz_mm'],c['epsilon_floor_mm'],c['control']]==[name,e,az,th,p,eps,kind],'Saved Cartesian tuple');white=geom(c['white']);missing=geom(c['uncovered']);w,image,_=stock_white(np.array(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.array(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2]+eps,th,u,v)
            require(shapely.to_wkb(w)==shapely.to_wkb(white),'Saved white semantics');require(shapely.to_wkb(white.difference(occ))==shapely.to_wkb(missing),'Saved exact missing semantics');require(c['nominal_white_coverage_complete']==bool(missing.is_empty),'Saved coverage flag');require(c['image_projected_mm2']==image.area and c['image_occluded_mm2']==image.intersection(occ).area and c['image_unoccluded_mm2']==image.difference(occ).area,'Saved image area semantics')
    c=r['controls'][-1];w,_,_=stock_white(k['sheet_center_xy'],k['sheet_xy_mm'],k['image_center_xy'],k['image_xy_mm'],k['floor_z_mm'],k['thickness_probes_mm'][0],u,v);require(c['control']=='enclosure_removed_expected_exposure' and c['view']==name and c['exposure_detected']==(not w.is_empty) and shapely.to_wkb(geom(c['white']))==shapely.to_wkb(w),'Removed control semantics')
    require(len(r['planes'])==217 and len({(x['part'],x['group_id']) for x in r['planes']})==217,'Plane inventory');return r

def run(contract_path):
    t=time.monotonic();runcontract=json.loads(contract_path.read_text());require(binding(__file__)==runcontract['producer'],'Producer binding');m=read(runcontract['method_contract']);k=read(m['bindings']['config']);k['_config_path']=m['bindings']['config']['path'];out=Path(runcontract['output']);require(not out.exists(),'Preserve earlier output');out.mkdir()
    bank=read(m['bindings']['front_bank']);front_validation=validate_front(k,bank);packet=read(m['bindings']['back_packet']);assay=read(m['bindings']['back_saved_Q32_assay']);backrows,backfile,back_validation=validate_back(packet,assay,runcontract['back_package']);del assay,packet;gc.collect()
    baselines={key:slim_baseline(m['bindings'][key]) for key in ['Front0_original','Front0_validated_reuse','Bottom20_front_subset']};priorpaired=read(m['bindings']['Bottom20_saved_back_trial']);priorpairednominal=[c['coverage_complete'] for c in priorpaired['cases'][:10]];del priorpaired;gc.collect()
    frontrows=bank['groups'];del bank;prefix=dict(schema='COMBINED_NATIVE_POSITIVE_MID_PLANE_SUBSET_V1',producer=binding(__file__),run_contract=binding(contract_path),method_contract=runcontract['method_contract'],front_inventory=front_validation,back_inventory=back_validation,view_reports=[],print_authorized=False)
    atom(out/'PREFIX.json',prefix)
    with open(backfile['path'],'rb') as backstream:
      for vi,(name,e,az) in enumerate(k['views']):
        viewout=out/('view-%02d'%vi);viewout.mkdir();eye,u,v=camera(e,az);points=[]
        for p in k['poses']:points.extend(stock_vertices(k,p,1.16))
        for eps in k['epsilon_floor_controls_mm']:points.extend(stock_vertices(k,[0,0,0],.0001,eps))
        D=max(float(np.dot(q,eye)) for q in points)
        for th,p in itertools.product(k['thickness_probes_mm'],k['poses']):require(max(float(np.dot(q,eye)) for q in stock_vertices(k,p,th))<=D,'Depth bound omits stock probe')
        vr=dict(view_index=vi,view=dict(name=name,eye=eye.tolist(),u=u.tolist(),v=v.tolist()),global_max_stock_camera_depth_mm=D,strict_positive_depth_margin_mm=1e-6,planes=[],chunks=[],cases=[],controls=[]);chunk=[]
        for part,rows in [('front_Q12',frontrows),('back_Q32',backrows)]:
          for row in rows:
            if part=='front_Q12':g=geom(row['full_footprint']);source_binding=row['full_footprint']
            else:
                d=row['geometry_descriptor'];backstream.seek(d['offset']);raw=gzip.decompress(backstream.read(d['length']));require(hashlib.sha256(raw).hexdigest()==d['raw_sha256'],'Back raw descriptor mismatch');g=rawgeom(raw);source_binding=dict(bank=backfile,descriptor=d);del raw
            require(g.is_valid,'Invalid original saved ink');z=row['MID_installed_mm'];selected,minimum=select(g,eye,z,D,1e-6);pr=dict(part=part,group_id=row['group_id'],positive_commands=row['positive_commands'],command_id_range=row['command_id_range'],command_IDs_sha256=row['command_IDs_sha256'],MID_installed_mm=z,source_ink=source_binding,selected_empty=bool(selected.is_empty),selected_raw_WKB_sha256=hashlib.sha256(shapely.to_wkb(selected)).hexdigest(),minimum_selected_eye_depth_above_stock_mm=minimum)
            if selected.is_empty:pr['disposition']='EMPTY_POSITIVE_DEPTH_SUBSET'
            else:
                projected=affine_transform(selected,[u[0],u[1],v[0],v[1],u[2]*z,v[2]*z]);pr['projected_raw_WKB_sha256']=hashlib.sha256(shapely.to_wkb(projected)).hexdigest()
                if not selected.is_valid or not projected.is_valid:
                    stem=part+'-'+str(row['group_id']);pr['disposition']='OMITTED_ENTIRE_NUMERICALLY_INVALID_PLANE';pr['invalid_original']=save(viewout,stem+'-INVALID-ORIGINAL',g);pr['invalid_selected']=save(viewout,stem+'-INVALID-SELECTED',selected);pr['invalid_projected']=save(viewout,stem+'-INVALID-PROJECTED',projected);pr['validity_reason']=str(shapely.is_valid_reason(projected))
                else:chunk.append(projected);pr['disposition']='CONTRIBUTED_VALID_POSITIVE_DEPTH_PLANE'
            vr['planes'].append(pr)
            if len(chunk)==16:
                merged=shapely.union_all(chunk);require(merged.is_valid,'Invalid chunk union');vr['chunks'].append(save(viewout,'CHUNK-'+str(len(vr['chunks'])),merged));chunk.clear();del merged
            if len(vr['planes'])%16==0:atom(viewout/'PREFIX.json',vr)
            del g,selected
            if 'projected' in locals():del projected
        if chunk:
            merged=shapely.union_all(chunk);require(merged.is_valid,'Invalid final chunk union');vr['chunks'].append(save(viewout,'CHUNK-'+str(len(vr['chunks'])),merged));chunk.clear();del merged
        occ=shapely.union_all([geom(c) for c in vr['chunks']]);require(occ.is_valid,'Invalid combined union');vr['positive_MID_subset_occluder']=save(viewout,'COMBINED-POSITIVE-MID-SUBSET',occ);atom(viewout/'PREFIX.json',vr)
        def evaluate(th,p,eps,kind,i,control=False):
            white,image,_=stock_white(np.array(k['sheet_center_xy'])+p[:2],k['sheet_xy_mm'],np.array(k['image_center_xy'])+p[:2],k['image_xy_mm'],k['floor_z_mm']+p[2]+eps,th,u,v);missing=white.difference(occ);c=dict(view=name,elevation=e,azimuth=az,thickness_mm=th,pose_dx_dy_dz_mm=p,epsilon_floor_mm=eps,control=kind,_index=i)
            comparisons=[]
            if vi==0:
                for key in ['Front0_original','Front0_validated_reuse']:comparisons.append(dict(baseline=key,**baseline_check(baselines[key],c,white,missing,i if control else None)))
            elif vi==1:comparisons.append(dict(baseline='Bottom20_front_subset',**baseline_check(baselines['Bottom20_front_subset'],c,white,missing,i if control else None)))
            del c['_index'];stem=('CONTROL' if control else 'CASE')+'-'+str(i);c.update(white=save(viewout,stem+'-WHITE',white),uncovered=save(viewout,stem+'-UNCOVERED',missing),nominal_white_coverage_complete=bool(missing.is_empty),image_projected_mm2=float(image.area),image_occluded_mm2=float(image.intersection(occ).area),image_unoccluded_mm2=float(image.difference(occ).area),baseline_comparisons=comparisons);return c
        for i,(th,p) in enumerate(itertools.product(k['thickness_probes_mm'],k['poses'])):vr['cases'].append(evaluate(th,p,0,None,i))
        for i,eps in enumerate(k['epsilon_floor_controls_mm']):vr['controls'].append(evaluate(.0001,[0,0,0],eps,'positive_floor_epsilon',i,True))
        white,_,_=stock_white(k['sheet_center_xy'],k['sheet_xy_mm'],k['image_center_xy'],k['image_xy_mm'],k['floor_z_mm'],1.16,u,v)
        for key in (['Front0_original','Front0_validated_reuse'] if vi==0 else ['Bottom20_front_subset'] if vi==1 else []):
            old=baselines[key]['controls'][2];require(old['view']==name and old['control']=='enclosure_removed_expected_exposure' and old['exposure_detected']==(not white.is_empty),'Removed baseline metadata');require(shapely.to_wkb(geom(old['white']))==shapely.to_wkb(white),'Removed baseline WKB');require(baselines[key]['view']['eye']==eye.tolist() and baselines[key]['view']['u']==u.tolist() and baselines[key]['view']['v']==v.tolist(),'Baseline view camera')
        vr['controls'].append(dict(view=name,control='enclosure_removed_expected_exposure',exposure_detected=not white.is_empty,white=save(viewout,'REMOVED',white)))
        vr['nominal_empty_count']=sum(c['nominal_white_coverage_complete'] for c in vr['cases'][:10]);vr['comparison_prior_Bottom20_nominal_empty']=priorpairednominal if vi==1 else None;vr['decision']='FINITE_NOMINAL_POSITIVE_SUBSET_SUFFICIENT' if vr['nominal_empty_count']==10 else 'INCOMPLETE_POSITIVE_SUBSET_NOT_PAIR_FAILURE';atom(viewout/'REPORT.json',vr);validate_saved_view(viewout/'REPORT.json',k)
        prefix['view_reports'].append(binding(viewout/'REPORT.json'));atom(out/'PREFIX.json',prefix);print(json.dumps(dict(view=vi,name=name,nominal_empty=vr['nominal_empty_count'],plane_dispositions=dict(collections.Counter(q['disposition'] for q in vr['planes'])),elapsed=time.monotonic()-t)),flush=True);del vr,occ,white;gc.collect()
    reports=[validate_saved_view(Path(b['path']),k) for b in prefix['view_reports']];prefix.update(all2170_plane_rows_reconciled=sum(len(r['planes']) for r in reports)==2170,case_rows=sum(len(r['cases']) for r in reports),control_rows=sum(len(r['controls']) for r in reports),thickness_summary=[dict(thickness_mm=th,empty=sum(c['nominal_white_coverage_complete'] for r in reports for c in r['cases'] if c['thickness_mm']==th),cases=100) for th in k['thickness_probes_mm']],resource=dict(seconds=time.monotonic()-t,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),decision='FINITE_NOMINAL_POSITIVE_SUBSET_SUFFICIENT' if all(r['nominal_empty_count']==10 for r in reports) else 'INCOMPLETE_POSITIVE_SUBSET_NOT_PAIR_FAILURE');atom(out/'REPORT.json',prefix);print(json.dumps(dict(report=binding(out/'REPORT.json'),resource=prefix['resource'],summary=prefix['thickness_summary'])),flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--contract',type=Path,required=True);args=ap.parse_args()
    def monitor():
        while True:
            if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss>536870912:os._exit(81)
            time.sleep(.05)
    threading.Thread(target=monitor,daemon=True).start();signal.alarm(60);resource.setrlimit(resource.RLIMIT_CPU,(55,55));run(args.contract.resolve())
if __name__=='__main__':main()
