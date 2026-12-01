"""Create a new, unapproved native infill trial from a hash-bound actual-path screen.

Does not alter normal meshes, dispatch a print, or decide whether a trial passes.
Supported input: one untranslated/unrotated component assembly, translated as a
whole on a millimetre plate. Inspect/review the resulting native paths separately.
"""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import argparse, hashlib, json, re, subprocess, time
import xml.etree.ElementTree as E
import numpy as np
import trimesh as tm

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project',type=Path,required=True)
    ap.add_argument('--screen',type=Path,required=True)
    ap.add_argument('--baseline-gcode',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--expected-islands',type=int,required=True)
    a=ap.parse_args();h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    screen=json.loads(a.screen.read_text());assert screen['gcode_sha256']==h(a.baseline_gcode)
    with ZipFile(a.project) as z:base={n:z.read(n) for n in z.namelist()}
    xml=base['3D/3dmodel.model'].decode();assert 'unit="millimeter"' in xml
    items=re.findall(r'<item\b[^>]*>',xml);assert len(items)==1
    parent=re.search(r'objectid="(\d+)"',items[0]).group(1)
    pose=[float(x) for x in re.search(r'transform="([^"]+)"',items[0]).group(1).split()]
    assert pose[:9]==[1,0,0,0,1,0,0,0,1] and len(pose)==12
    assert not re.search(r'<component\b[^>]*transform=',xml), 'Component transforms require a different mapper'
    cfg=E.fromstring(base['Metadata/model_settings.config'])
    obj=cfg.find(f"object[@id='{parent}']");assert obj is not None
    oldmods=[p for p in obj.findall('part') if p.get('subtype')=='modifier_part']
    first=max(int(i) for i in re.findall(r'<object\s+id="(\d+)"',xml))+1
    mods=[]
    for row in screen['rows']:
        for item in row['no_prior_overlap_components']:
            bb=np.asarray(item['bounds_XY'])-np.asarray([pose[9],pose[10],pose[9],pose[10]])
            mods.append({'id':first+len(mods),'native_z':row['z'],'baseline_area_mm2':item['area_mm2'],'bounds_local_mm':[float(bb[0]-1),float(bb[1]-1),-pose[11],float(bb[2]+1),float(bb[3]+1),round(row['z']-pose[11]+.08,5)]})
    assert len(mods)==a.expected_islands and 0<len(mods)<=64
    a.output.mkdir(exist_ok=False)
    contract={'status':'DECLARED_LOCAL_INFILL_TRIAL_NOT_APPROVED','project':{'path':str(a.project.resolve()),'sha256':h(a.project)},'actual_path_screen':{'path':str(a.screen.resolve()),'sha256':h(a.screen)},'baseline_gcode_sha256':h(a.baseline_gcode),'hypothesis':'Local dense underlay inside existing normal geometry may anchor the classified native patches. It cannot fill true geometry voids.','modifiers_added':mods,'settings':{'sparse_infill_density':'100%','sparse_infill_pattern':'zig-zag'},'existing_modifiers_retained':len(oldmods),'fixed':'Normal meshes, global process/material profile, existing modifiers, colors, thermal settings and geometry unchanged; no extrusion override on new modifiers.','required':'Native readback; exact normal identity; full ordered actual-layer screen at original and new loci; cavities/roofs; color/heat; principal-form paths; actual cost. Fewer islands alone never approves the trial.','stop':'Hold or roll back a regression. Never silently increase global density, add support geometry, flatten/crop sculpture or suppress the failed evidence.','print_authorized':False}
    cf=a.output/'PRE-TRIAL-CONTRACT.json';cf.write_text(json.dumps(contract,indent=2)+'\n')
    objects=[];refs=[]
    for m in mods:
        bb=m['bounds_local_mm'];lo,hi=np.asarray(bb[:3]),np.asarray(bb[3:]);q=tm.creation.box(hi-lo,transform=tm.transformations.translation_matrix((lo+hi)/2));oid=str(m['id'])
        sv=''.join('<vertex x="%.17g" y="%.17g" z="%.17g"/>'%tuple(v) for v in q.vertices)
        sf=''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(f) for f in q.faces)
        objects.append(f'<object id="{oid}" type="model"><mesh><vertices>{sv}</vertices><triangles>{sf}</triangles></mesh></object>');refs.append(f'<component objectid="{oid}"/>')
        part=E.SubElement(obj,'part',id=oid,subtype='modifier_part')
        for k,v in {'name':f'Declared local underlay {oid} at Z{m["native_z"]:.2f}',**contract['settings']}.items():E.SubElement(part,'metadata',key=k,value=v)
        E.SubElement(part,'mesh_stat',face_count='12',edges_fixed='0',degenerate_facets='0',facets_removed='0',facets_reversed='0',backwards_edges='0')
    marker=f'<object id="{parent}" type="model"><components>';assert xml.count(marker)==1 and xml.count('</components>')==1
    outxml=xml.replace(marker,''.join(objects)+marker).replace('</components>',''.join(refs)+'</components>')
    original_objects=re.findall(r'<object id="\d+".*?</object>',xml)
    assert all(x in outxml for x in original_objects if not x.startswith(f'<object id="{parent}"'))
    assert all(E.tostring(x)==E.tostring(y) for x,y in zip(oldmods,[p for p in obj.findall('part') if p.get('subtype')=='modifier_part']))
    d=base.copy();d['3D/3dmodel.model']=outxml.encode();d['Metadata/model_settings.config']=E.tostring(cfg,encoding='utf-8',xml_declaration=True)
    project=a.output/'Local-Infill-Trial-DIAGNOSTIC.3mf'
    with ZipFile(project,'w',ZIP_DEFLATED) as z:
        for n,b in d.items():z.writestr(n,b)
    cmd=['/Applications/BambuStudio.app/Contents/MacOS/BambuStudio','--slice','0','--orient','0','--arrange','0','--outputdir',str(a.output.resolve()),'--export-3mf','Local-Infill-Trial-Sliced-DIAGNOSTIC.3mf',str(project.resolve())]
    (a.output/'PACKAGE-REPORT.json').write_text(json.dumps({'contract_sha256':h(cf),'native_sha256':h(project),'all_original_resource_objects_except_parent_component_list_byte_identical':True,'global_profile_bytes_identical':d['Metadata/project_settings.config']==base['Metadata/project_settings.config'],'modifier_count':len(oldmods)+len(mods),'command':cmd,'print_authorized':False},indent=2)+'\n')
    start=time.monotonic()
    with (a.output/'slice.log').open('w') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
    (a.output/'CLI-STATUS.json').write_text(json.dumps({'returncode':r.returncode,'seconds':time.monotonic()-start,'print_authorized':False},indent=2)+'\n');print('Local infill trial exit',r.returncode,flush=True)

if __name__=='__main__':main()
