#!/usr/bin/env python3
"""V2 explicit native_float32_9g multipart archive; never performs CSG or slices.

Sources remain high precision and hash bound. Decimal XML roundtrips the native
float32 coordinates bitwise; it does not preserve literal source float64 values.
V1 remains immutable. Full editable/native readback is separately required.

This parameterized adapter preserves immutable single-body helpers. Every supplied
positive normal volume remains an independent mesh in one assembly, tool1. Actual
native overlap behavior and manufacture are unproved by archive construction.
"""
import argparse, copy, hashlib, json, os, zlib
import numpy as np
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as ET
import frame_native_single_body_project_stream_v2 as shared

SCHEMA='frame-native-positive-volumes-project/v2'
SERIALIZATION='native_float32_9g'
MODEL=shared.MODEL;META=shared.META;SETTINGS=shared.SETTINGS;EVENT=shared.EVENT
def save(path,x):Path(path).write_text(json.dumps(x,indent=2)+'\n')
def checked(x,msg):shared.require(x,msg)
def digest(data):return hashlib.sha256(data).hexdigest()
def load_config(path):
 p=Path(path).resolve();b=p.read_bytes();k=json.loads(b)
 checked(k['schema']==SCHEMA and k['diagnostic_only'] is True,'Explicit diagnostic schema required')
 checked(k.get('serialization_contract')==SERIALIZATION,'Explicit native_float32_9g contract required; float64 identity is not claimed')
 checked(k['extruder']==1,'All normal volumes must start tool1')
 parts=k['positive_volumes'];ids=[str(p['resource_id'])for p in parts];aid=str(k['assembly_id'])
 checked(parts and all(type(p['resource_id'])is int and p['resource_id']>0 for p in parts),'Positive resource IDs required')
 checked(len(ids)==len(set(ids))and aid not in ids and type(k['assembly_id'])is int and k['assembly_id']>0,'Distinct assembly/part IDs required')
 checked(len({p['name']for p in parts})==len(parts),'Unique volume names required')
 return k,dict(path=str(p),sha256=digest(b))
def native_coordinate_rows(v):
 """Finite native float32 values; immutable high precision master is untouched."""
 for start in range(0,len(v),shared.ROWS):
  source=v[start:start+shared.ROWS]
  native=source.astype(np.float32)
  checked(np.isfinite(native).all(),'Source outside finite native float32 range')
  yield native

def write_mesh(out,v,f):
 out.write(b'<mesh><vertices>');chunk=bytearray()
 for native in native_coordinate_rows(v):
  for xyz in native:
   chunk.extend(('<vertex x="{}" y="{}" z="{}" />'.format(*(format(float(a),'.9g')for a in xyz))).encode('ascii'))
   if len(chunk)>=shared.CHUNK:out.write(chunk);chunk.clear()
 out.write(chunk);out.write(b'</vertices><triangles>');chunk.clear()
 for tri in f:
  chunk.extend(('<triangle v1="{}" v2="{}" v3="{}" />'.format(*(str(int(a))for a in tri))).encode('ascii'))
  if len(chunk)>=shared.CHUNK:out.write(chunk);chunk.clear()
 out.write(chunk);out.write(b'</triangles></mesh>')

class DeflateCounter:
 """Count the actual ZIP raw-deflate stream without retaining model bytes."""
 def __init__(self):self.z=zlib.compressobj(6,zlib.DEFLATED,-15);self.raw=0;self.compressed=0;self.hash=hashlib.sha256()
 def write(self,data):self.raw+=len(data);self.hash.update(data);self.compressed+=len(self.z.compress(data))
 def finish(self):self.compressed+=len(self.z.flush());return dict(uncompressed_bytes=self.raw,compressed_bytes=self.compressed,sha256=self.hash.hexdigest())

def preflight(config):
 k,entry=load_config(config);producer=shared.binding(__file__);base=shared.checked(k['base_project']);shared.checked(k['frozen_alternate_plan'])
 rows=[]
 with ZipFile(base)as z:
  checked(z.testzip()is None,'Bad base ZIP')
  settings=shared.limited_read(z,SETTINGS);event=shared.limited_read(z,EVENT)
  checked(digest(settings)==k['settings_member_sha256']and json.loads(settings)==k['required_settings'],'Full effective settings changed')
  checked(digest(event)==k['height_event_member_sha256'],'Height event changed')
  root,resources,objects,meshids=shared.model_skeleton(z,k['base_structure'])
  shared.validated_metadata(z,str(k['base_structure']['assembly_id']),meshids)
  checked(len(meshids)==1,'One normal structural template required')
  checked(root.find(shared.CORE+"metadata[@name='Application']") is not None,'Bambu Application metadata required')
  # This is exact model-stream compression accounting. Metadata/ZIP overhead is separately bounded.
  root.remove(root.find(shared.CORE+'resources'));root.remove(root.find(shared.CORE+'build'))
  resources=ET.SubElement(root,shared.CORE+'resources')
  for p in k['positive_volumes']:
   target=ET.SubElement(resources,shared.CORE+'object',id=str(p['resource_id']),type='model');target.append(ET.Comment('POSITIVE-VOLUME-'+str(p['resource_id'])))
  assembly=ET.SubElement(resources,shared.CORE+'object',id=str(k['assembly_id']),type='model');components=ET.SubElement(assembly,shared.CORE+'components')
  for p in k['positive_volumes']:ET.SubElement(components,shared.CORE+'component',objectid=str(p['resource_id']))
  build=ET.SubElement(root,shared.CORE+'build');ET.SubElement(build,shared.CORE+'item',objectid=str(k['assembly_id']),transform=k['build_transform'],printable='1')
  tail=ET.tostring(root,encoding='UTF-8',xml_declaration=True);sink=DeflateCounter()
  for p in k['positive_volumes']:
   marker=('<!--POSITIVE-VOLUME-'+str(p['resource_id'])+'-->').encode('ascii');checked(tail.count(marker)==1,'Unique stream marker required');prefix,tail=tail.split(marker,1);sink.write(prefix)
   src=shared.checked(p['source_mesh']);v,f=shared.arrays(src);sourcehash=hashlib.sha256();parsedhash=hashlib.sha256();maximum=0.0
   for start in range(0,len(v),shared.ROWS):
    original=v[start:start+shared.ROWS];native=original.astype(np.float32);checked(np.isfinite(native).all(),'Nonfinite native coordinate')
    parsed=np.array([float(format(float(a),'.9g'))for a in native.flat],dtype=np.float32).reshape(native.shape)
    checked(np.array_equal(native.view(np.uint32),parsed.view(np.uint32)),'Nine digit serialization changes native coordinates')
    sourcehash.update(native.tobytes());parsedhash.update(parsed.tobytes());maximum=max(maximum,float(np.max(np.abs(original-native.astype(np.float64)))))
   rows.append(dict(name=p['name'],source_mesh=p['source_mesh'],vertices=len(v),faces=len(f),native_float32_sha256=sourcehash.hexdigest(),parsed_9g_float32_sha256=parsedhash.hexdigest(),bitwise_native_coordinate_mismatches=0,max_source_float64_to_native_float32_rounding_mm=maximum,triangle_indices_and_order='SERIALIZED_UNCHANGED_INTEGER_VALUES'))
   write_mesh(sink,v,f);del v,f
  sink.write(tail);model=sink.finish()
  unchanged_member_sizes={i.filename:dict(uncompressed_bytes=i.file_size,compressed_bytes=i.compress_size)for i in z.infolist()if i.filename not in (MODEL,META)}
 checked(shared.binding(config)==entry and shared.binding(__file__)==producer,'Config/producer changed during preflight')
 shared.checked(k['base_project']);shared.checked(k['frozen_alternate_plan'])
 for p in k['positive_volumes']:shared.checked(p['source_mesh'])
 return dict(status='READ_ONLY_FULL_MODEL_FLOAT32_9G_PREFLIGHT_PASS',config=entry,producer=producer,serialization_contract=SERIALIZATION,master_float64_identity_claimed=False,all_source_bindings_retained=True,parts=rows,model_raw_deflate=model,base_unchanged_member_sizes=unchanged_member_sizes,editable_archive_upper_bound_bytes=model['compressed_bytes']+1048576,native_executed=False,new_editable_archive=False,geometry_operation=False,adopted=False,print_authorized=False,publication_authorized=False)

def expected_structure(k):
 return dict(assembly_id=k['assembly_id'],part_id=k['positive_volumes'][0]['resource_id'],expected_resource_ids=[str(p['resource_id'])for p in k['positive_volumes']]+[str(k['assembly_id'])],expected_components=[dict(objectid=str(p['resource_id']))for p in k['positive_volumes']],expected_build_items=[dict(objectid=str(k['assembly_id']),transform=k['build_transform'],printable='1')])
def prepare(config):
 k,entry=load_config(config);producer=shared.binding(__file__)
 base=shared.checked(k['base_project']);shared.checked(k['frozen_alternate_plan']);out=Path(k['output_directory']).resolve()
 checked(not out.exists(),'Preserve existing outputs');out.mkdir(parents=True)
 # Save the interpreted contract before any mesh read or archive mutation.
 save(out/'ENTRY-CONTRACT.json',dict(config=entry,producer=producer,inputs=k['positive_volumes'],base=k['base_project'],diagnostic_only=True,native_executed=False))
 selected={MODEL,META};counts=[]
 with ZipFile(base)as z:
  names=z.namelist();checked(len(names)==len(set(names))and z.testzip()is None,'Bad source ZIP')
  checked(not any('layer_config_ranges'in n or 'layer_heights_profile'in n for n in names),'Layer override unsupported')
  settings=shared.limited_read(z,SETTINGS);event=shared.limited_read(z,EVENT)
  checked(digest(settings)==k['settings_member_sha256']and json.loads(settings)==k['required_settings'],'Full effective settings changed')
  checked(digest(event)==k['height_event_member_sha256'],'Height event changed')
  root,resources,objects,meshids=shared.model_skeleton(z,k['base_structure'])
  checked(root.find(shared.CORE+"metadata[@name='Application']") is not None,'Bambu Application metadata required')
  meta,obj,parts=shared.validated_metadata(z,str(k['base_structure']['assembly_id']),meshids)
  checked(len(parts)==1,'Exercised one-normal template required')
  template=copy.deepcopy(parts[0]);root.remove(root.find(shared.CORE+'resources'));root.remove(root.find(shared.CORE+'build'))
  resources=ET.SubElement(root,shared.CORE+'resources')
  for p in k['positive_volumes']:
   target=ET.SubElement(resources,shared.CORE+'object',id=str(p['resource_id']),type='model');target.append(ET.Comment('POSITIVE-VOLUME-'+str(p['resource_id'])))
  assembly=ET.SubElement(resources,shared.CORE+'object',id=str(k['assembly_id']),type='model');components=ET.SubElement(assembly,shared.CORE+'components')
  for p in k['positive_volumes']:ET.SubElement(components,shared.CORE+'component',objectid=str(p['resource_id']))
  build=ET.SubElement(root,shared.CORE+'build');ET.SubElement(build,shared.CORE+'item',objectid=str(k['assembly_id']),transform=k['build_transform'],printable='1')
  obj.set('id',str(k['assembly_id']))
  for p in list(obj.findall('part')):obj.remove(p)
  for node in obj.findall('metadata'):
   if node.get('key')=='name':node.set('value',k['label'])
  for instance in meta.findall('plate/model_instance'):
   for node in instance.findall("metadata[@key='object_id']"):node.set('value',str(k['assembly_id']))
  for node in meta.findall("plate/metadata[@key='plater_name']"):node.set('value',k['label'])
  for p in k['positive_volumes']:
   src=shared.checked(p['source_mesh']);v,f=shared.arrays(src);counts.append(dict(name=p['name'],resource_id=p['resource_id'],source_mesh=p['source_mesh'],vertices=len(v),faces=len(f)))
   part=copy.deepcopy(template);part.set('id',str(p['resource_id']))
   for node in part.findall('metadata'):
    if node.get('key')=='name':node.set('value',p['name'])
    if node.get('key')=='source_file':node.set('value',str(src))
   stat=part.find('mesh_stat');checked(stat is not None,'Mesh stat required');stat.set('face_count',str(len(f)));obj.append(part);del v,f
  for node in obj.findall('metadata'):
   if 'face_count'in node.attrib:node.set('face_count',str(sum(c['faces']for c in counts)))
  meta_bytes=ET.tostring(meta,encoding='UTF-8',xml_declaration=True);model_bytes=ET.tostring(root,encoding='UTF-8',xml_declaration=True)
  stale=[n for n in names if n.startswith(('Metadata/plate_','Metadata/top_','Metadata/pick_'))];unchanged={}
  project=out/'Exact-Positive-Volumes-Editable-UNAPPROVED.3mf'
  with ZipFile(project,'w',ZIP_DEFLATED)as result:
   for name in names:
    if name in stale:continue
    if name==MODEL:
     with result.open(name,'w',force_zip64=True)as dst:
      tail=model_bytes
      for p in k['positive_volumes']:
       marker=('<!--POSITIVE-VOLUME-'+str(p['resource_id'])+'-->').encode('ascii');checked(tail.count(marker)==1,'Unique stream marker required');prefix,tail=tail.split(marker,1);dst.write(prefix)
       src=shared.checked(p['source_mesh']);v,f=shared.arrays(src);write_mesh(dst,v,f);del v,f
      dst.write(tail)
    elif name==META:result.writestr(name,meta_bytes)
    else:
     h=hashlib.sha256()
     with z.open(name)as src,result.open(name,'w',force_zip64=True)as dst:
      for chunk in iter(lambda:src.read(shared.CHUNK),b''):h.update(chunk);dst.write(chunk)
     unchanged[name]=h.hexdigest()
  raw=dict(status='RAW_MULTIPART_ARCHIVE_SAVED_BEFORE_OUTPUT_ASSERTIONS',config=entry,producer=producer,project=shared.binding(project),counts=counts,settings_member_sha256=digest(settings),height_event_member_sha256=digest(event),unchanged_members=unchanged,removed_stale_members=stale,expected_structure=expected_structure(k),native_executed=False,print_authorized=False)
  save(out/'RAW-PREPARATION-OUTPUTS-BEFORE-ASSERTIONS.json',raw)
  with ZipFile(project)as result:
   checked(result.testzip()is None and result.namelist()==[n for n in names if n not in stale],'Generated ZIP changed inventory/CRC')
   checked(shared.limited_read(result,META)==meta_bytes,'Generated metadata differs')
   for name,h in unchanged.items():
    with result.open(name)as f:checked(shared.stream_hash(f)==h,'Unselected member changed: '+name)
  checked(shared.binding(config)==entry and shared.binding(__file__)==producer,'Contract/producer changed')
  shared.checked(k['base_project']);shared.checked(k['frozen_alternate_plan'])
  for p in k['positive_volumes']:shared.checked(p['source_mesh'])
 save(out/'PREPARATION-REPORT.json',dict(raw, status='NORMAL_MULTIPART_PREPARED_STRICT_EDITABLE_READBACK_REQUIRED',no_geometry_operation=True,serialization_contract=SERIALIZATION,master_float64_identity_claimed=False,native_float32_array_readback='PENDING_SEPARATE_CHILD',adopted=False,publication_authorized=False))
 return dict(project=shared.binding(project),report=shared.binding(out/'PREPARATION-REPORT.json'))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--preflight',action='store_true');a=p.parse_args();print(json.dumps(preflight(a.config)if a.preflight else prepare(a.config),indent=2))
