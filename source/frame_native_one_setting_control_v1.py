#!/usr/bin/env python3
"""One frozen slicer-setting control; preserves mesh members and never prints."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,re,subprocess,sys,time

def bind(p):
    p=Path(p).resolve();h=hashlib.sha256()
    with p.open('rb')as f:
        for x in iter(lambda:f.read(1048576),b''):h.update(x)
    return dict(path=str(p),sha256=h.hexdigest())

def run(cfg):
    k=json.loads(Path(cfg).read_text());assert k['diagnostic_only'] and not k['print_authorized']
    for b in k['bindings']:assert bind(b['path'])==b
    out=Path(k['output']);out.mkdir(exist_ok=False)
    setting=k['change']['key'];beforevalue=k['change']['before'];aftervalue=k['change']['after']
    member='Metadata/project_settings.config';preserved={}
    editable=out/'One-Setting-Control-Editable-UNAPPROVED.3mf'
    with ZipFile(k['base_project']['path'])as zi:
        assert zi.testzip() is None and len(zi.namelist())==len(set(zi.namelist()))
        raw=zi.read(member);before=json.loads(raw);assert before[setting]==beforevalue
        pattern=rb'('+re.escape(json.dumps(setting).encode())+rb'\s*:\s*)'+re.escape(json.dumps(beforevalue).encode())
        matches=list(re.finditer(pattern,raw));assert len(matches)==1
        m=matches[0];changed=raw[:m.end(1)]+json.dumps(aftervalue).encode()+raw[m.end():];after=json.loads(changed)
        delta={x:[before.get(x),after.get(x)]for x in before.keys()|after.keys()if before.get(x)!=after.get(x)}
        assert delta=={setting:[beforevalue,aftervalue]} and after==k['all_prospective_settings']
        with ZipFile(editable,'w',ZIP_DEFLATED)as zo:
            for name in zi.namelist():
                data=changed if name==member else zi.read(name)
                if name!=member:preserved[name]=hashlib.sha256(data).hexdigest()
                zo.writestr(name,data)
    with ZipFile(editable)as z:
        assert z.testzip() is None
        for name,h in preserved.items():assert hashlib.sha256(z.read(name)).hexdigest()==h
    argv=[k['engine']['path'],'--load-custom-gcodes',k['custom_gcodes']['path'],'--slice','0','--orient','0','--arrange','0','--outputdir',str(out),'--export-3mf',k['sliced_name'],str(editable)]
    r=dict(status='ONE_SETTING_CONTROL_PREPARED_NOT_APPROVAL',config=bind(cfg),producer=bind(__file__),editable=bind(editable),only_setting_delta=delta,all_other_settings_literal_bytes_unchanged=True,preserved_members=preserved,argv=argv,print_authorized=False)
    (out/'PREPARATION-READBACK.json').write_text(json.dumps(r,indent=2)+'\n')
    t=time.monotonic()
    with(out/'native.log').open('x')as f:p=subprocess.run(argv,stdout=f,stderr=subprocess.STDOUT)
    r.update(exit_code=p.returncode,seconds=time.monotonic()-t,outputs=[bind(out/name)for name in [editable.name,k['sliced_name'],'plate_1.gcode','result.json']if(out/name).is_file()])
    (out/'NATIVE-OUTPUTS-SAVED-BEFORE-PARSE.json').write_text(json.dumps(r,indent=2)+'\n')
    assert p.returncode==0 and len(r['outputs'])==4
    print(json.dumps(dict(status='ONE_SETTING_CONTROL_NATIVE_EXITED_NOT_APPROVAL',seconds=r['seconds'],only_delta=delta)))

if __name__=='__main__':run(sys.argv[1])
