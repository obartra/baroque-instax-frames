"""Restore a retired duplicate from its unchanged engine-native archive."""
from pathlib import Path
import argparse,hashlib,json,os
from zipfile import ZipFile
from frame_factory import bound,ROOT
from frame_storage_budget import check_budget

def restore(record_path,target):
    record_path=Path(record_path).resolve();target=Path(target).resolve()
    record=json.loads(record_path.read_text())
    entries=[x for x in record['duplicates']if Path(x['retired']['path']).resolve()==target]
    if len(entries)!=1:raise ValueError('Exactly one recorded duplicate required')
    entry=entries[0];item=bound(ROOT,entry['retained_embedded'])
    if target.exists():
        h=hashlib.sha256(target.read_bytes()).hexdigest()
        if h!=entry['retired']['sha256']:raise ValueError('Existing file differs; never overwrite it')
        return {'status':'ALREADY_PRESENT','path':str(target),'sha256':h}
    check_budget(reserve_bytes=entry['retired']['bytes'])
    target.parent.mkdir(parents=True,exist_ok=True)
    temporary=target.with_name(target.name+'.restoring')
    if temporary.exists():raise ValueError('Prior restore temporary exists')
    try:
        h=hashlib.sha256()
        with ZipFile(item['path'])as z,z.open(item['zip_member'])as src,temporary.open('xb')as dst:
            for block in iter(lambda:src.read(1048576),b''):h.update(block);dst.write(block)
        if h.hexdigest()!=entry['retired']['sha256']:raise ValueError('Restored bytes differ')
        # Fail if another process created the destination during the copy.
        os.link(temporary,target)
        temporary.unlink()
    except BaseException:
        temporary.unlink(missing_ok=True);raise
    return {'status':'RESTORED_EXACT_DUPLICATE','path':str(target),'sha256':h.hexdigest()}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('record',type=Path);p.add_argument('target',type=Path)
    args=p.parse_args();print(json.dumps(restore(args.record,args.target),indent=2))
