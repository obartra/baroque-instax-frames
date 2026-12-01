#!/usr/bin/env python3
"""Freeze/replay editable ZIP packaging from any explicit retained normal-master list.
No native execution, geometry operation, print, publication, or pair approval.
"""
import argparse,base64,hashlib,json,os,platform,struct,sys,zlib,zipfile
from pathlib import Path
R=Path('/Users/os/repos/baroque-instax-frames');sys.path.insert(0,str(R/'source'))
import frame_native_positive_volumes_project_stream_v2 as producer
MODEL=producer.MODEL;META=producer.META
ATTRS=('date_time','compress_type','comment','extra','create_system','create_version','extract_version','reserved','flag_bits','volume','internal_attr','external_attr')
def require(ok,msg):
 if not ok:raise ValueError(msg)
def b64(b):return base64.b64encode(b).decode('ascii')
def deb64(s):return base64.b64decode(s)
def streamhash(f):
 h=hashlib.sha256()
 for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=streamhash(f)
 return dict(path=str(p),sha256=h)
def checked(b):require(binding(b['path'])==b,'Stale bound file: '+b['path']);return Path(b['path'])
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def runtime():return dict(python=sys.version,executable=sys.executable,zlib_compile=zlib.ZLIB_VERSION,zlib_runtime=zlib.ZLIB_RUNTIME_VERSION,zipfile=binding(zipfile.__file__),numpy_version=producer.np.__version__)
def small_model_envelope(stream,expected_meshes):
 # Only bytes outside complete <mesh>...</mesh> blocks retained. No vertex or
 # triangle text from the original model becomes a reconstruction source.
 segments=[];buf=b'';outside=True;envelope=bytearray();h=hashlib.sha256();size=0
 for chunk in iter(lambda:stream.read(1048576),b''):
  h.update(chunk);size+=len(chunk);buf+=chunk
  while True:
   token=b'<mesh>' if outside else b'</mesh>';p=buf.find(token)
   if p<0:
    keep=len(token)-1
    if len(buf)>keep:
     if outside:envelope.extend(buf[:-keep]);require(len(envelope)<65536,'Envelope unexpectedly large')
     buf=buf[-keep:]
    break
   if outside:
    envelope.extend(buf[:p]);segments.append(bytes(envelope));envelope.clear()
   outside=not outside;buf=buf[p+len(token):]
 require(outside,'Unclosed mesh');envelope.extend(buf);segments.append(bytes(envelope))
 require(len(segments)==expected_meshes+1,'Model mesh-gap count differs from explicit master count')
 require(all(b'<vertex' not in s and b'<triangle' not in s for s in segments),'Geometry in envelope')
 return segments,h.hexdigest(),size

def freeze(config,p,preparation_report,recipepath,expected_sha):
 config,p,preparation_report,recipepath=map(lambda x:Path(x).resolve(),(config,p,preparation_report,recipepath))
 k=json.loads(config.read_text());evidence=json.loads(preparation_report.read_text())
 require(k['schema']=='frame-native-positive-volumes-project/v2'and k['serialization_contract']=='native_float32_9g','Supported exercised serialization required')
 require(k['positive_volumes']and len({r['resource_id']for r in k['positive_volumes']})==len(k['positive_volumes']),'Explicit unique complete normal list required')
 for b in [k['base_project'],*[r['source_mesh']for r in k['positive_volumes']]]:checked(b)
 require(binding(config)['sha256']==evidence['config']['sha256'],'Preparation config content differs; path relocation is explicit only')
 expected=binding(p);require(expected['sha256']==evidence['project']['sha256']==expected_sha,'Wrong original archive')
 require(not recipepath.exists(),'Preserve earlier recipe')
 recipe=dict(schema='frame-native-editable-byte-exact-reconstruction/v1',runtime=runtime(),original=expected,original_size=p.stat().st_size,original_allocated_bytes=p.stat().st_blocks*512,config=binding(config),producer=binding(producer.__file__),shared_producer=binding(producer.shared.__file__),replay_script=binding(__file__),preparation_report=binding(preparation_report),original_reported_project=evidence['project'],original_reported_config=evidence['config'],master_count=len(k['positive_volumes']),base=k['base_project'],positive_volumes=k['positive_volumes'],serialization='native_float32_9g',compression_level=6,source_evidence='Only original small model metadata and geometry-free model envelope retained; complete model XML and archive are regenerated from bound actual master arrays; no original model data copied.',native_executed=False,geometry_operation=False,print_authorized=False,publication_authorized=False,pair_approved=False)
 for x in [recipe['base'],*[p['source_mesh']for p in recipe['positive_volumes']]]:checked(x)
 with zipfile.ZipFile(p)as z,zipfile.ZipFile(checked(recipe['base']))as base,p.open('rb')as raw:
  require(z.testzip() is None,'Original CRC failed');recipe['zip_comment']=b64(z.comment);members=[]
  for i in z.infolist():
   info={a:(b64(getattr(i,a))if a in ('comment','extra')else getattr(i,a))for a in ATTRS}
   raw.seek(i.header_offset);header=raw.read(30);fields=struct.unpack('<4s5H3I2H',header);raw.read(fields[-2]);local_extra=raw.read(fields[-1]);force64=b'\x01\x00' in local_extra
   row=dict(name=i.filename,zipinfo=info,force_zip64=force64,file_size=i.file_size,compress_size=i.compress_size,CRC=i.CRC,header_offset=i.header_offset)
   if i.filename==MODEL:
    with z.open(i)as f:segments,h,n=small_model_envelope(f,len(k['positive_volumes']))
    row.update(sha256=h,model_envelope_segments_base64=[b64(s)for s in segments]);require(n==i.file_size,'Size changed')
   elif i.filename==META:
    b=z.read(i);row.update(sha256=hashlib.sha256(b).hexdigest(),original_small_metadata_evidence_base64=b64(b))
   else:
    b=z.read(i);require(base.read(i.filename)==b,'Unchanged source member differs');row.update(sha256=hashlib.sha256(b).hexdigest(),source_base_member=i.filename)
   members.append(row)
  recipe['members']=members
 save(recipepath,recipe)
 print(json.dumps(dict(status='FROZEN',recipe=binding(recipepath)),indent=2))

def replay(recipepath,output,reportpath,maximum_output_bytes,minimum_free_bytes):
 recipepath,output,reportpath=map(lambda x:Path(x).resolve(),(recipepath,output,reportpath));recipe=json.loads(recipepath.read_text());require(runtime()==recipe['runtime'],'Runtime differs; do not silently regenerate different ZIP bytes')
 for b in [recipe['config'],recipe['producer'],recipe['shared_producer'],recipe['replay_script'],recipe['base'],*[p['source_mesh']for p in recipe['positive_volumes']]]:checked(b)
 require(not output.exists(),'Preserve existing replay');require(output.parent.exists(),'Parent must be precreated by bounded lease');require(0<recipe['original_size']<=maximum_output_bytes and minimum_free_bytes>0,'Explicit positive replay limits required');require(os.statvfs(output.parent).f_bavail*os.statvfs(output.parent).f_frsize>=recipe['original_size']+minimum_free_bytes,'Replay plus free floor does not fit');require(not reportpath.exists(),'Preserve earlier proof')
 generated_model=hashlib.sha256();counts=[]
 class Sink:
  def __init__(self,out):self.out=out
  def write(self,b):generated_model.update(b);return self.out.write(b)
 with zipfile.ZipFile(checked(recipe['base']))as base,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=recipe['compression_level'])as z:
  z.comment=deb64(recipe['zip_comment'])
  for row in recipe['members']:
   info=zipfile.ZipInfo(row['name'],tuple(row['zipinfo']['date_time']))
   for a,v in row['zipinfo'].items():
    if a=='date_time':v=tuple(v)
    elif a in ('comment','extra'):v=deb64(v)
    setattr(info,a,v)
   info._compresslevel=recipe['compression_level']
   with z.open(info,'w',force_zip64=row['force_zip64'])as dst:
    if row['name']==MODEL:
     segments=[deb64(s)for s in row['model_envelope_segments_base64']];sink=Sink(dst)
     for segment,p in zip(segments,recipe['positive_volumes']):
      sink.write(segment);v,f=producer.shared.arrays(checked(p['source_mesh']));producer.write_mesh(sink,v,f)
      counts.append(dict(name=p['name'],source_mesh=p['source_mesh'],vertices=len(v),faces=len(f),native_float32_sha256=hashlib.sha256(v.astype(producer.np.float32).tobytes()).hexdigest(),faces_array_sha256=hashlib.sha256(f.tobytes()).hexdigest()));del v,f
     sink.write(segments[-1]);require(generated_model.hexdigest()==row['sha256'],'Regenerated model bytes differ')
    elif row['name']==META:dst.write(deb64(row['original_small_metadata_evidence_base64']))
    else:
     with base.open(row['source_base_member'])as src:
      for b in iter(lambda:src.read(1048576),b''):dst.write(b)
 require(output.stat().st_size==recipe['original_size'],'Archive length differs');actual=binding(output);require(actual['sha256']==recipe['original']['sha256'],'Full archive byte SHA differs')
 results=[]
 with zipfile.ZipFile(output)as z:
  require(z.testzip()is None,'Replay CRC failure');require(z.namelist()==[r['name']for r in recipe['members']],'Member order differs')
  for i,row in zip(z.infolist(),recipe['members']):
   with z.open(i)as f:h=streamhash(f)
   require(h==row['sha256']and i.CRC==row['CRC']and i.file_size==row['file_size']and i.compress_size==row['compress_size']and i.header_offset==row['header_offset'],'Member differs: '+i.filename)
   results.append(dict(name=i.filename,sha256=h,CRC=i.CRC,file_size=i.file_size,compress_size=i.compress_size,exact=True))
 for b in [recipe['config'],recipe['producer'],recipe['shared_producer'],recipe['replay_script'],recipe['base'],*[p['source_mesh']for p in recipe['positive_volumes']]]:checked(b)
 report=dict(status='WHOLE_ARCHIVE_BYTE_EXACT_RECONSTRUCTION_PROVED',recipe=binding(recipepath),script=binding(__file__),original=recipe['original'],replay=actual,replay_size=output.stat().st_size,members=results,source_arrays=counts,original_archive_opened_during_replay=False,whole_archive_SHA_equal=True,CRC_all_members_pass=True,all_source_bindings_revalidated=True,model_regenerated_from_actual_bound_master_arrays=True,original_geometry_bytes_retained=False,small_original_META_bytes_retained=sum(len(deb64(r['original_small_metadata_evidence_base64']))for r in recipe['members']if r['name']==META),geometry_free_model_envelope_retained=True,runtime=runtime(),native_executed=False,geometry_operation=False,print_authorized=False,publication_authorized=False,pair_approved=False)
 save(reportpath,report);print(json.dumps(report,indent=2))
if __name__=='__main__':
 a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest='action',required=True)
 f=sub.add_parser('freeze');f.add_argument('--preparation-config',type=Path,required=True);f.add_argument('--original',type=Path,required=True);f.add_argument('--preparation-report',type=Path,required=True);f.add_argument('--recipe',type=Path,required=True);f.add_argument('--expected-sha256',required=True)
 q=sub.add_parser('replay');q.add_argument('--recipe',type=Path,required=True);q.add_argument('--output',type=Path,required=True);q.add_argument('--report',type=Path,required=True);q.add_argument('--maximum-output-bytes',type=int,required=True);q.add_argument('--minimum-free-bytes',type=int,required=True)
 args=a.parse_args()
 if args.action=='freeze':freeze(args.preparation_config,args.original,args.preparation_report,args.recipe,args.expected_sha256)
 else:replay(args.recipe,args.output,args.report,args.maximum_output_bytes,args.minimum_free_bytes)
