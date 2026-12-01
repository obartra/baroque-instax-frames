"""One explicitly authorized engine invocation; raw outputs saved before assertions."""
from pathlib import Path
import argparse,json,subprocess,time
from zipfile import ZipFile
import frame_native_single_body_project_stream_v2 as shared
import frame_native_positive_volumes_project_stream_v1 as prep

def run(config):
 k=json.loads(Path(config).read_text());shared.require(k['one_native_authorized_by_root']is True and k['no_retry']is True,'Explicit once-only root release required');out=Path(k['output_directory']);shared.require(not out.exists(),'Fresh native output required');engine=shared.checked(k['engine']);project=shared.checked(k['project']);shared.checked(k['strict_editable_readback']);shared.checked(k['full_process_contract']);out.mkdir(parents=True);argv=k['engine_argv'];shared.require(argv[0]==str(engine)and argv[-1]==str(project)and argv[argv.index('--outputdir')+1]==str(out),'Exact engine argv bindings required')
 for binding in k['bindings']:shared.checked(binding)
 with ZipFile(project)as z:shared.require(shared.stream_hash(z.open(shared.SETTINGS))==k['editable_settings_member_sha256']and shared.stream_hash(z.open(shared.EVENT))==k['height_event_member_sha256'],'Project settings/event changed')
 prep.save(out/'ENTRY-CONTRACT-BEFORE-ENGINE.json',dict(config=shared.binding(config),producer=shared.binding(__file__),engine=k['engine'],project=k['project'],engine_argv=argv,one_native_only=True,no_retry=True,print_authorized=False,publication_authorized=False));start=time.monotonic()
 with(out/'RAW-ENGINE-STDOUT-STDERR.log').open('wb')as log:completed=subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,check=False)
 raw=dict(status='RAW_NATIVE_OUTPUTS_SAVED_BEFORE_PARSE_OR_ASSERTIONS',config=shared.binding(config),producer=shared.binding(__file__),engine=k['engine'],project=k['project'],argv=argv,exit_code=completed.returncode,seconds=time.monotonic()-start,outputs={p.name:shared.binding(p)for p in out.iterdir()if p.is_file()},native_executed=True,adopted=False,print_authorized=False,publication_authorized=False);prep.save(out/'RAW-NATIVE-RESULT-BEFORE-ASSERTIONS.json',raw);shared.require(completed.returncode==0,'Native engine failed; raw output retained, do not retry');return shared.binding(out/'RAW-NATIVE-RESULT-BEFORE-ASSERTIONS.json')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);print(json.dumps(run(p.parse_args().config),indent=2))
