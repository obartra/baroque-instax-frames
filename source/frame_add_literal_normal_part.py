#!/usr/bin/env python3
"""Add one same-extruder normal part without reserializing the existing mesh.

This is a diagnostic scene packager, not a geometry union or manufacturing pass.
The caller binds a qualified single-part editable scene and a positive operand.
"""
from pathlib import Path
import argparse, copy, hashlib, json, re, zipfile, xml.etree.ElementTree as ET
import numpy as np

def digest(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for q in iter(lambda: f.read(1048576), b''): h.update(q)
    return h.hexdigest()
def binding(p): return {'path':str(Path(p).resolve()),'sha256':digest(p)}
def checked(b):
    p = Path(b['path'])
    if digest(p) != b['sha256']: raise ValueError('Stale input: '+str(p))
    return p
def member_hash(z, name):
    h = hashlib.sha256()
    with z.open(name) as f:
        for q in iter(lambda:f.read(1048576), b''): h.update(q)
    return h.hexdigest()
def run(config):
    K = json.loads(Path(config).read_text())
    if not K['root_released_one_package'] or K['native_authorized'] or K['print_authorized'] or K['publication_authorized']:
        raise ValueError('This lease authorizes one package only')
    base, asset = checked(K['base_project']), checked(K['additional_normal_part'])
    out = Path(K['output_directory']); out.mkdir(exist_ok=False)
    with np.load(asset,allow_pickle=False) as z: v, f = z['vertices'],z['faces']
    if v.ndim!=2 or v.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3 or not len(v) or not len(f):
        raise ValueError('Nonempty triangle arrays required')
    if not np.issubdtype(f.dtype,np.integer) or not np.isfinite(v).all() or f.min()<0 or f.max()>=len(v):
        raise ValueError('Invalid indexed triangle arrays')
    part, assembly, oldpart = str(K['new_part_id']),str(K['assembly_id']),str(K['existing_part_id'])
    if len({part,assembly,oldpart})!=3: raise ValueError('Resource IDs must be distinct')
    needle = f'<object id="{assembly}" type="model"><components><component objectid="{oldpart}" /></components></object>'.encode()
    replacement = f'<object id="{assembly}" type="model"><components><component objectid="{oldpart}" /><component objectid="{part}" /></components></object>'.encode()
    with zipfile.ZipFile(base) as zin:
        meta = ET.fromstring(zin.read('Metadata/model_settings.config'))
        obj = meta.find(f"object[@id='{assembly}']")
        if obj is None: raise ValueError('Missing assembly metadata')
        if [(q.attrib.get('id'),q.attrib.get('subtype'))for q in obj.findall('part')] != [(oldpart,'normal_part')]:
            raise ValueError('Expected exactly one bound normal part')
        extr = obj.find("metadata[@key='extruder']")
        if extr is None or extr.attrib['value']!='1': raise ValueError('Expected extruder1')
        stock = ET.SubElement(obj,'part',id=part,subtype='normal_part')
        for k, value in [('name',K['new_part_name']),('extruder','1'),('source_file',str(asset))]:
            ET.SubElement(stock,'metadata',key=k,value=value)
        ET.SubElement(stock,'mesh_stat',face_count=str(len(f)),edges_fixed='0',degenerate_facets='0',facets_removed='0',facets_reversed='0',backwards_edges='0')
        count = obj.find("metadata[@face_count]")
        if count is None: raise ValueError('Missing original face-count metadata')
        oldfaces = int(count.attrib['face_count']); count.set('face_count',str(oldfaces+len(f)))
        meta_bytes = ET.tostring(meta,encoding='UTF-8',xml_declaration=True)
        dest = out/K['filename']
        if dest.exists(): raise ValueError('Preserve previous package')
        seen_ids = []; scan_carry = b''
        with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as zout:
            for info in zin.infolist():
                if info.filename=='3D/3dmodel.model':
                    with zin.open(info.filename) as src,zout.open(copy.copy(info),'w',force_zip64=True) as dst:
                        tail=b''
                        for q in iter(lambda:src.read(1048576),b''):
                            scan = scan_carry + q
                            for match in re.finditer(rb'<object\s+id="([^"]+)"', scan):
                                if match.end() > len(scan_carry): seen_ids.append(match[1].decode())
                            scan_carry = scan[-128:]
                            tail += q
                            if len(tail)>4096:
                                b=tail[:-4096];dst.write(b);tail=tail[-4096:]
                        if seen_ids != [oldpart,assembly]: raise ValueError('Expected exactly the original mesh and its assembly')
                        if tail.count(needle)!=1: raise ValueError('Unrecognized assembly footer')
                        lead,end=tail.split(needle)
                        if f'<object id="{part}"'.encode() in lead: raise ValueError('Existing new ID in footer')
                        dst.write(lead)
                        dst.write(f'<object id="{part}" type="model"><mesh><vertices>'.encode())
                        for x,y,z in v: dst.write(f'<vertex x="{x:.17g}" y="{y:.17g}" z="{z:.17g}" />'.encode())
                        dst.write(b'</vertices><triangles>')
                        for a,b,c in f: dst.write(f'<triangle v1="{int(a)}" v2="{int(b)}" v3="{int(c)}" />'.encode())
                        dst.write(b'</triangles></mesh></object>');dst.write(replacement);dst.write(end)
                elif info.filename=='Metadata/model_settings.config': zout.writestr(copy.copy(info),meta_bytes)
                else:
                    with zin.open(info.filename)as src,zout.open(copy.copy(info),'w',force_zip64=True)as dst:
                        for q in iter(lambda:src.read(1048576),b''):dst.write(q)
        before={i.filename:member_hash(zin,i.filename)for i in zin.infolist()if i.filename not in ['3D/3dmodel.model','Metadata/model_settings.config']}
    # Fresh readers avoid mutation of ZipInfo header offsets in an active writer.
    with zipfile.ZipFile(dest) as z:
        after={n:member_hash(z,n)for n in before}
        if before!=after: raise ValueError('An unchanged member changed')
        with z.open('3D/3dmodel.model')as r:
            # Stream to bind the exact retained old XML prefix independently.
            h=hashlib.sha256();remaining=K['old_mesh_prefix_bytes']
            while remaining:
                q=r.read(min(1048576,remaining))
                if not q:raise ValueError('Truncated output')
                h.update(q);remaining-=len(q)
            if h.hexdigest()!=K['old_mesh_prefix_sha256']:raise ValueError('Old mesh XML prefix changed')
    report={'status':'ONE_LITERAL_SCENE_PACKAGE_NOT_NATIVE_OR_GEOMETRY_APPROVAL','producer':binding(__file__),'config':binding(config),'base_project':binding(base),'additional_normal_part':binding(asset),'output':binding(dest),'old_mesh_prefix_sha256':h.hexdigest(),'old_mesh_prefix_bytes':K['old_mesh_prefix_bytes'],'additional_vertices':len(v),'additional_faces':len(f),'original_faces':oldfaces,'expected_total_faces':oldfaces+len(f),'normal_parts':[oldpart,part],'assembly':assembly,'unchanged_members':before,'new_part_bounds_mm':[v.min(0).tolist(),v.max(0).tolist()],'native_run':False,'print_authorized':False,'publication_authorized':False,'limits':['One assembled object, sameextruder normals. Actual native overlap/volume/geometry still requires strict readback and a separately released diagnostic.','No literal allpoint material identity or physical validation is claimed.']}
    (out/'REPORT.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'output':report['output'],'normal_parts':report['normal_parts'],'additional_faces':len(f),'all_other_members_equal':before==after}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',required=True);run(p.parse_args().config)
