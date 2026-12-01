#!/usr/bin/env python3
"""Explicit normal-part replacement + declared native layer bands.

Experimental local diagnostic adapter. Preserves existing pose, materials and
process settings. It neither selects a repair nor sends a job or approves one.
Only the simple inline-mesh package form already exercised by package_native.py
is accepted; unsupported archive structures fail rather than being repaired.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import argparse,hashlib,json,re,subprocess,time
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
import numpy as np

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def checked(record):
    p=Path(record['path']).resolve()
    if digest(p)!=record['sha256']:raise ValueError('Stale explicit input: '+str(p))
    return p

def run(config,output):
    k=json.loads(config.read_text());base=checked(k['base_project']);slicer=checked(k['slicer'])
    if output.exists():raise ValueError('Preserve previous evidence; choose a new output directory.')
    replacements=k['normal_part_replacements']
    if not replacements or len({r['id']for r in replacements})!=len(replacements):
        raise ValueError('Use nonempty uniquely identified normal parts.')
    sources=[checked(r['mesh'])for r in replacements]
    with ZipFile(base)as z:
        if z.testzip() or len(z.namelist())!=len(set(z.namelist())):raise ValueError('Invalid source archive.')
        resources={n:z.read(n)for n in z.namelist()}
    if any(n in resources for n in ['Metadata/layer_config_ranges.xml','Metadata/layer_heights_profile.txt']):
        raise ValueError('Do not silently combine inherited layer profiles.')
    original={n:hashlib.sha256(v).hexdigest()for n,v in resources.items()}
    model=resources['3D/3dmodel.model'];settings=ET.fromstring(resources['Metadata/model_settings.config'])
    objects=settings.findall('object')
    if len(objects)!=1 or len(settings.findall('./plate/model_instance'))!=1:raise ValueError('Expected one model instance.')
    obj=objects[0];oldcount=0;newcount=0;records=[]
    for spec,p in zip(replacements,sources):
        identifier=spec['id']
        if type(identifier)is not int or identifier<=0:raise ValueError('Use positive literal resource IDs.')
        part=obj.find(f"part[@id='{identifier}']")
        if part is None or part.get('subtype')!='normal_part':raise ValueError('The selected resource is not a normal part.')
        metadata={e.get('key'):e.get('value')for e in part.findall('metadata')}
        if metadata.get('extruder')!=str(spec['extruder']) or metadata.get('source_file')!=spec['expected_old_source_file']:
            raise ValueError('Part identity/material does not match declared source.')
        marker=f'<object id="{identifier}" type="model">'.encode()
        start=model.find(marker)
        if start<0 or model.find(marker,start+1)>=0:raise ValueError('Expected one canonical inline object.')
        stop=model.find(b'</object>',start)
        old=model[start:stop+len(b'</object>')]
        if stop<0 or not old.startswith(marker+b'<mesh>') or b'<components>'in old:
            raise ValueError('Unsupported inline mesh object.')
        a=np.load(p);v=a['vertices'];f=a['faces']
        if v.ndim!=2 or v.shape[1]!=3 or not np.isfinite(v).all() or f.ndim!=2 or f.shape[1]!=3 or f.dtype.kind not in'iu' or f.min()<0 or f.max()>=len(v):
            raise ValueError('Invalid explicit normal mesh arrays.')
        sv=''.join('<vertex x="%.17g" y="%.17g" z="%.17g"/>'%tuple(x)for x in v)
        sf=''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(x)for x in f)
        replacement=marker+('<mesh><vertices>'+sv+'</vertices><triangles>'+sf+'</triangles></mesh></object>').encode()
        model=model[:start]+replacement+model[stop+len(b'</object>'):]
        stat=part.find('mesh_stat');oldcount+=int(stat.get('face_count'));newcount+=len(f);stat.set('face_count',str(len(f)))
        for e in part.findall('metadata'):
            if e.get('key')=='source_file':e.set('value',str(p))
            elif e.get('key')=='name':e.set('value',p.name)
        records.append({'id':identifier,'mesh':spec['mesh'],'extruder':spec['extruder'],'vertices':len(v),'faces':len(f),'source_object_sha256':hashlib.sha256(old).hexdigest(),'new_object_sha256':hashlib.sha256(replacement).hexdigest()})
    total=obj.find('metadata[@face_count]')
    if total is not None:total.set('face_count',str(int(total.get('face_count'))-oldcount+newcount))
    resources['3D/3dmodel.model']=model
    resources['Metadata/model_settings.config']=ET.tostring(settings,encoding='utf-8',xml_declaration=True)
    ranges=k['layer_bands'];last=-float('inf');root=ET.Element('objects');object_ranges=ET.SubElement(root,'object',id='1')
    for lo,hi,height in ranges:
        if not all(type(x)in(int,float)and np.isfinite(x)for x in[lo,hi,height])or lo<last or hi<=lo or height<=0 or height>.28:
            raise ValueError('Declare finite positive nonoverlapping bounded layer bands.')
        last=hi;band=ET.SubElement(object_ranges,'range',min_z=format(lo,'.17g'),max_z=format(hi,'.17g'))
        ET.SubElement(band,'option',opt_key='layer_height').text=format(height,'.17g')
    if ranges:resources['Metadata/layer_config_ranges.xml']=ET.tostring(root,encoding='utf-8',xml_declaration=True)
    stale=[n for n in resources if n.startswith(('Metadata/plate_','Metadata/top_','Metadata/pick_'))]
    for n in stale:del resources[n]
    assert hashlib.sha256(resources['Metadata/project_settings.config']).hexdigest()==original['Metadata/project_settings.config']
    output.mkdir(parents=True);editable=output/'Process-Trial-Editable-UNAPPROVED.3mf';sliced=output/'Process-Trial-Sliced-UNAPPROVED.3mf'
    with ZipFile(editable,'w',ZIP_DEFLATED)as z:
        for n,data in resources.items():z.writestr(n,data)
    argv=[str(slicer),'--slice','0','--orient','0','--arrange','0','--outputdir',str(output),'--export-3mf',sliced.name,str(editable)]
    report={'status':'EXPERIMENTAL_NORMAL_MESH_NATIVE_DIAGNOSTIC_NOT_APPROVAL','config_sha256':digest(config),'producer_sha256':digest(__file__),'base_project':k['base_project'],'slicer':k['slicer'],'normal_part_replacements':records,'source_resources_sha256':original,'output_resources_sha256':{n:hashlib.sha256(v).hexdigest()for n,v in resources.items()},'process_settings_unchanged':True,'layer_bands':ranges,'removed_stale_resources':stale,'command':argv,'print_authorized':False}
    (output/'PROCESS-TRIAL.json').write_text(json.dumps(report,indent=2)+'\n');t=time.monotonic()
    with(output/'slice.log').open('w')as log:child=subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT)
    report.update(exit_code=child.returncode,seconds=time.monotonic()-t)
    report['outputs']=[{'path':str(p),'sha256':digest(p)}for p in[editable,sliced,output/'plate_1.gcode',output/'result.json']if p.is_file()]
    (output/'PROCESS-TRIAL.json').write_text(json.dumps(report,indent=2)+'\n')
    if child.returncode or len(report['outputs'])!=4:raise RuntimeError('Native trial failed; retained partial evidence.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.config.resolve(),a.output.resolve())
