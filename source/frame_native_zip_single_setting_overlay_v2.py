"""Byte-preserving ZIP overlay of one literal JSON setting; no model rewrite."""
import copy, hashlib, io, json, struct, zlib, zipfile

def overlay(base_bytes, member, old_literal, new_literal, expected_delta, expected_settings_count=637):
    with zipfile.ZipFile(io.BytesIO(base_bytes)) as z:
        infos=z.infolist(); assert len(infos)==len({i.filename for i in infos})
        target=z.getinfo(member); old=z.read(member)
        assert old.count(old_literal)==1 and target.flag_bits & 9 == 0
        new=old.replace(old_literal,new_literal)
        before,after=json.loads(old),json.loads(new)
        delta={k:[before.get(k),after.get(k)]for k in before.keys()|after.keys()if before.get(k)!=after.get(k)}
        assert len(delta)==1 and delta==expected_delta and len(before)==len(after)==expected_settings_count
        c=zlib.compressobj(6,zlib.DEFLATED,-15); payload=c.compress(new)+c.flush()
        output=io.BytesIO(); offsets={}; ordered=sorted(infos,key=lambda i:i.header_offset)
        assert ordered[0].header_offset==0 and target.compress_type==zipfile.ZIP_DEFLATED
        for n,i in enumerate(ordered):
            end=ordered[n+1].header_offset if n+1<len(ordered)else z.start_dir
            offsets[i.filename]=output.tell(); record=base_bytes[i.header_offset:end]
            if i.filename==member:
                fields=list(struct.unpack('<IHHHHHIIIHH',record[:30]));assert fields[0]==0x04034b50
                hlen=30+fields[9]+fields[10];assert hlen+i.compress_size==len(record)
                fields[6:9]=[zlib.crc32(new)&0xffffffff,len(payload),len(new)]
                record=struct.pack('<IHHHHHIIIHH',*fields)+record[30:hlen]+payload
            output.write(record)
        central_start=output.tell();at=z.start_dir
        for i in infos:
            header=bytearray(base_bytes[at:at+46]);assert struct.unpack_from('<I',header)[0]==0x02014b50
            fn,extra,comment=struct.unpack_from('<HHH',header,28);end=at+46+fn+extra+comment
            assert base_bytes[at+46:at+46+fn].decode('utf-8' if i.flag_bits&2048 else 'cp437')==i.filename
            struct.pack_into('<I',header,42,offsets[i.filename])
            if i.filename==member:struct.pack_into('<III',header,16,zlib.crc32(new)&0xffffffff,len(payload),len(new))
            output.write(header);output.write(base_bytes[at+46:end]);at=end
        tail=bytearray(base_bytes[at:]);assert struct.unpack_from('<I',tail)[0]==0x06054b50
        assert len(tail)==22+len(z.comment)
        struct.pack_into('<II',tail,12,output.tell()-central_start,central_start)
        output.write(tail)
    result=output.getvalue()
    with zipfile.ZipFile(io.BytesIO(result))as z:
        assert z.testzip()is None and z.read(member)==new
    return result,new,delta
