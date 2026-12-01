#!/usr/bin/env python3
"""Lossless diagnostic ZIP member archive, not original ZIP-wrapper preservation.

Only generated diagnostic outputs are eligible. Original/master/current released
projects must remain at their canonical paths. This helper never deletes input.
Restoration creates a new wrapper with exact original member contents; it is not
an original-container SHA256 reconstruction and grants no print authorization.
"""
import argparse, hashlib, io, json, tarfile
from pathlib import Path
from zipfile import ZipFile, ZipInfo

def sha(data): return hashlib.sha256(data).hexdigest()
def binding(p):
    p=Path(p);return dict(path=str(p.resolve()),sha256=sha(p.read_bytes()),bytes=p.stat().st_size)
def payloads(archive):
    with tarfile.open(archive,'r:xz') as t:
        record=json.load(t.extractfile('SOURCE-CONTAINER-AND-MEMBERS.json'))
        assert t.getnames()==['SOURCE-CONTAINER-AND-MEMBERS.json',*[r['archive_name'] for r in record['members']]]
        for r in record['members']:
            data=t.extractfile(r['archive_name']).read()
            assert len(data)==r['bytes'] and sha(data)==r['sha256']
            yield record,r,data
def pack(source,output,report):
    assert not output.exists() and not report.exists()
    source_binding=binding(source)
    with ZipFile(source) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
        rows=[]
        for n,i in enumerate(z.infolist()):
            data=z.read(i.filename)
            rows.append(dict(name=i.filename,archive_name=f'members/{n:04d}.bin',bytes=len(data),sha256=sha(data),zip_metadata={k:getattr(i,k) for k in ['date_time','compress_type','create_system','create_version','extract_version','flag_bits','internal_attr','external_attr']},extra_hex=i.extra.hex(),comment_hex=i.comment.hex()))
        record=dict(scope='GENERATED_DIAGNOSTIC_MEMBER_CONTENTS_ONLY',source_container=source_binding,container_wrapper_recoverable_byte_exact=False,source_zip_comment_hex=z.comment.hex(),members=rows,no_geometry_or_process_rewrite=True,print_authorized=False,publication_authorized=False)
        raw=json.dumps(record,indent=2).encode()
        with tarfile.open(output,'w:xz',preset=6) as t:
            def put(name,data):
                i=tarfile.TarInfo(name);i.size=len(data);i.mtime=0;t.addfile(i,io.BytesIO(data))
            put('SOURCE-CONTAINER-AND-MEMBERS.json',raw)
            for r in rows:put(r['archive_name'],z.read(r['name']))
    count=sum(1 for _ in payloads(output));assert count==len(rows)
    assert binding(source)==source_binding
    result=dict(status='ALL_GENERATED_DIAGNOSTIC_MEMBER_BYTES_REOPENED_AND_HASH_VERIFIED',source_container=source_binding,archive=binding(output),member_count=count,all_members_preserved=True,original_zip_wrapper_preserved=False,input_deleted=False,restore_semantics='New ZIP wrapper with exact original member bytes; original container SHA is historical identity only.',print_authorized=False,publication_authorized=False)
    report.write_text(json.dumps(result,indent=2)+'\n')
def restore(archive,output,report):
    assert not output.exists() and not report.exists()
    count=0
    with ZipFile(output,'w') as z:
        for record,r,data in payloads(archive):
            info=ZipInfo(r['name'],tuple(r['zip_metadata']['date_time']))
            for k,v in r['zip_metadata'].items():
                if k!='date_time':setattr(info,k,v)
            info.extra=bytes.fromhex(r['extra_hex']);info.comment=bytes.fromhex(r['comment_hex']);z.writestr(info,data);count+=1
        z.comment=bytes.fromhex(record['source_zip_comment_hex'])
    with ZipFile(output)as z:
        assert z.testzip() is None
        for _,r,data in payloads(archive):assert z.read(r['name'])==data
    report.write_text(json.dumps(dict(status='NEW_ZIP_WRAPPER_ALL_ORIGINAL_MEMBER_BYTES_EXACT',archive=binding(archive),restored=binding(output),original_container=record['source_container'],member_count=count,original_container_byte_identity_claimed=False,print_authorized=False,publication_authorized=False),indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['pack','restore']);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    (pack if a.mode=='pack'else restore)(a.source,a.output,a.report)
