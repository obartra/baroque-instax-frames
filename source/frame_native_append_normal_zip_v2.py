#!/usr/bin/env python3
"""Append one exact positive normal resource, optionally changing one literal setting.

Existing mesh resources and component poses retain original uncompressed XML bytes.
This constructs an editable input, never slices, unions or changes source arrays.
"""
import argparse,copy,hashlib,io,json,sys,zlib,zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
import frame_native_positive_volumes_project_stream_v2 as meshwriter
from frame_native_single_body_project_stream_v2 import binding,checked,arrays,stream_hash,require
MODEL='3D/3dmodel.model';META='Metadata/model_settings.config';SETTINGS='Metadata/project_settings.config';EVENT='Metadata/custom_gcode_per_layer.xml'
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def make_archive(k,destination):
 base=checked(k['base_project']);new=k['positive_volumes'][-1];v,f=arrays(checked(new['source_mesh']));aid=k['assembly_id'];nid=new['resource_id'];needle=f'<object id="{aid}" type="model">'.encode();prefix_hash=hashlib.sha256();prefix_bytes=0
 with zipfile.ZipFile(base)as zb:
  require(zb.testzip()is None and len(zb.namelist())==len(set(zb.namelist())),'Bad base ZIP')
  settings=zb.read(SETTINGS)
  delta=k.get('literal_setting_delta')
  if delta is not None:
   old,newlit=delta;require(settings.count(old.encode())==1,'Literal setting must occur once');settings=settings.replace(old.encode(),newlit.encode())
  require(json.loads(settings)==k['required_settings'],'Settings complete dictionary differs')
  meta=zb.read(META);root=ET.fromstring(meta);parent=root.find('object');require(parent.get('id')==str(aid),'Own assembly required');oldparts=parent.findall('part');require([int(p.get('id'))for p in oldparts]==[x['resource_id']for x in k['positive_volumes'][:-1]],'Original resource order changed')
  part=copy.deepcopy(oldparts[-1]);part.set('id',str(nid))
  for n in part.findall('metadata'):
   if n.get('key')=='name':n.set('value',new['name'])
   if n.get('key')=='source_file':n.set('value',str(Path(new['source_mesh']['path']).resolve()))
  part.find('mesh_stat').set('face_count',str(len(f)));old_total=parent.find("metadata[@face_count]").get('face_count');m=f'<metadata face_count="{old_total}" />'.encode();require(meta.count(m)==1 and meta.count(b'</object>')==1,'Unique metadata boundaries required');meta=meta.replace(m,f'<metadata face_count="{int(old_total)+len(f)}" />'.encode()).replace(b'</object>',ET.tostring(part,encoding='UTF-8')+b'</object>')
  with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as out:
   for info in zb.infolist():
    zi=copy.copy(info);zi._compresslevel=6
    with out.open(zi,'w',force_zip64=True)as dst:
     if info.filename==MODEL:
      with zb.open(info)as src:
       carry=b'';found=False
       while True:
        data=src.read(1024*1024)
        if not data:break
        carry+=data;at=carry.find(needle)
        if at>=0:
         q=carry[:at];dst.write(q);prefix_hash.update(q);prefix_bytes+=len(q);tail=carry[at:]+src.read();require(len(tail)<1048576 and tail.count(needle)==1 and tail.count(b'</components>')==1,'Unexpected assembly tail');dst.write(f'<object id="{nid}" type="model">'.encode());meshwriter.write_mesh(dst,v,f);dst.write(b'</object>');dst.write(tail.replace(b'</components>',f'<component objectid="{nid}" /></components>'.encode()));found=True;break
        emit=max(0,len(carry)-len(needle));q=carry[:emit];carry=carry[emit:];dst.write(q);prefix_hash.update(q);prefix_bytes+=len(q)
       require(found,'Assembly marker absent')
     elif info.filename==META:dst.write(meta)
     elif info.filename==SETTINGS:dst.write(settings)
     else:
      with zb.open(info)as src:
       for chunk in iter(lambda:src.read(1024*1024),b''):dst.write(chunk)
 return dict(original_resource_XML_prefix_bytes=prefix_bytes,original_resource_XML_prefix_sha256=prefix_hash.hexdigest(),settings_member_sha256=hashlib.sha256(settings).hexdigest(),height_event_member_sha256=k['height_event_member_sha256'],appended_resource_id=nid,appended_vertices=len(v),appended_faces=len(f))
def run(config):
 config=Path(config).resolve();k=json.loads(config.read_text());D=config.parent
 for rec in k['dependency_bindings']:checked(rec)
 p=D/k['native_input_filename'];require(not p.exists(),'Fresh input required');facts=make_archive(k,p);actual=binding(p);require(p.stat().st_size<=k['input_max_bytes'],'Input size cap')
 save(D/'RAW-APPEND-BEFORE-ASSERTIONS.json',dict(project=actual,config=binding(config),producer=binding(__file__),facts=facts))
 second=io.BytesIO();secondfacts=make_archive(k,second);raw=second.getvalue();require(facts==secondfacts and hashlib.sha256(raw).hexdigest()==actual['sha256'],'Independent wholeZIP reconstruction differs')
 with zipfile.ZipFile(io.BytesIO(raw))as z:require(z.testzip()is None,'Second reconstruction CRC')
 with zipfile.ZipFile(checked(k['base_project']))as base,zipfile.ZipFile(p)as z:
  require(base.namelist()==z.namelist()and z.testzip()is None,'Archive inventory orCRC changed');identities=[]
  for info in base.infolist():
   with base.open(info)as stream:a=stream_hash(stream)
   with z.open(info.filename)as stream:b=stream_hash(stream)
   if info.filename not in (MODEL,META,SETTINGS):require(a==b,'Unselected ZIPmember differs')
   identities.append(dict(name=info.filename,base_sha256=a,output_sha256=b,base_ZipInfo={n:getattr(info,n)for n in ('date_time','compress_type','create_system','create_version','extract_version','flag_bits','internal_attr','external_attr')},extra_hex=info.extra.hex(),comment_hex=info.comment.hex()))
 recipe=dict(status='SECOND_IN_MEMORY_RECONSTRUCTION_WHOLE_SHA_AND_CRC_PASS',project=actual,base=k['base_project'],config=binding(config),producer=binding(__file__),Python=sys.version,zlib_compile=zlib.ZLIB_VERSION,zlib_runtime=zlib.ZLIB_RUNTIME_VERSION,algorithm='PreserveoriginalZIPentryorder/ZipInfo; stream originalmodelXML unchanged through resource1..9; append exact9gfloat32normal11 beforeassembly10, addcomponent11; appendnormalpart11 andupdateonlytotalfacecount; literalonekeysettingreplacement; rawdeflate6,force_zip64=True,1MiBstreamchunks. SecondwholeZIP constructedindependently inprocessmemoryonly.',second_whole_SHA256=hashlib.sha256(raw).hexdigest(),second_crc_error=None,facts=facts,member_identities=identities,no_CSG_or_source_array_rewrite=True,strict_all_parts_readback='PENDING',adopted=False,print_authorized=False,publication_authorized=False);save(D/'BYTE-EXACT-APPEND-RECONSTRUCTION.json',recipe);print(json.dumps(dict(project=actual,bytes=p.stat().st_size,facts=facts)))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);run(p.parse_args().config)
