#!/usr/bin/env python3
"""Compile resolved configured-pair stages; never execute geometry or approvals.

The input is frame-configured-pair-recipe/v1. This composes existing adapters,
not raw-master sculptural renewal. Missing downstream hashes remain explicit
inventory gaps; old pair files/reviews never become new construction evidence.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import sys

import frame_factory as factory
from frame_factory_configured_assembly import matrix

SOURCE = Path(__file__).resolve().parent
GEOMETRY = {
    'assembly': ('frame_factory_configured_assembly.py', 'frame-configured-assembly/v1',
                 'REPLAY-REPORT.json', ['numpy', 'trimesh', 'manifold3d']),
    'boolean': ('frame_factory_boolean_assembly.py', 'frame-ordered-boolean-assembly/v1',
                'BOOLEAN-REPLAY-REPORT.json', ['numpy', 'manifold3d']),
    'back': ('frame_factory_configured_back.py', 'frame-configured-original-snap-back/v1',
             'BACK-CONSTRUCTION-REPORT.json', ['numpy', 'shapely', 'manifold3d', 'trimesh', 'mapbox-earcut']),
}
OBLIGATIONS = ['complete_original_split_pegs_and_slots', 'rear_entry_blind_sockets_and_closed_roofs',
               'unscaled_hardware', 'three_magnets', 'photo_room_and_insertion_clearance',
               'even_nominal_mat_and_complete_film_border_masking', 'current_pair_native_paths',
               'current_whole_appearance_and_local_undersides']


def bind(path):
    p = Path(path).resolve(); h = hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''): h.update(block)
    return {'path': str(p), 'sha256': h.hexdigest()}


def compile_recipe(config, directory, interpreter=Path(sys.executable)):
    """Freeze a runner DAG and INCOMPLETE inventory; no stage is executed.

    Required: design_id/revision/claim, explicit execution_scope, source binding,
    resolved_pair_config binding, hardware {profile_manifest,scale,peg_height_mm},
    photo_room_mm, process {front,back}, and stages. Each stage has id, adapter,
    bound config (or null => IE), depends_on, and optional artifact/object_id.
    production additionally needs a bound base_recipe with current valid intake;
    diagnostic requires diagnostic_purpose. No silent production->diagnostic fallback.
    Existing optical/native stages require evidence_scope='existing_bound_evidence'.
    Their outputs never certify newly constructed pair outputs.
    """
    config = Path(config).resolve(); directory = Path(directory).resolve()
    interpreter = Path(interpreter).expanduser().absolute()  # preserve venv path
    if directory.exists(): raise ValueError('Preserve existing compiler output; choose a revision')
    k = factory.load(config); base = config.parent
    if k.get('schema') != 'frame-configured-pair-recipe/v1': raise ValueError('Unknown compiler schema')
    for field in ('design_id', 'revision', 'claim'):
        if not isinstance(k.get(field), str) or not k[field].strip(): raise ValueError('Missing '+field)
    if k['claim'] not in factory.CLAIMS: raise ValueError('Unknown claim')
    if k.get('print_authorized') is not False or k.get('publication_authorized') is not False:
        raise ValueError('Compiler cannot grant dispatch authority')
    if not interpreter.is_file(): raise ValueError('Existing absolute interpreter required')
    verified = {}

    def checked(rec, origin=base):
        if not isinstance(rec, dict) or not {'path', 'sha256'} <= rec.keys():
            raise ValueError('Explicit hash-bound current input required')
        p = Path(rec['path']); p = p if p.is_absolute() else origin/p
        key = (str(p.resolve()), rec['sha256'])
        if key not in verified:
            actual = bind(p)
            if actual['sha256'] != rec['sha256']: raise ValueError('Stale input: '+str(p))
            verified[key] = actual
        return verified[key]

    def freeze_bindings(value, origin):
        if isinstance(value, dict):
            out = {a: freeze_bindings(b, origin) for a,b in value.items()}
            if {'path','sha256'} <= value.keys(): out.update(checked(value, origin))
            return out
        if isinstance(value, list): return [freeze_bindings(v, origin) for v in value]
        return value

    source = checked(k['source']); resolved = checked(k['resolved_pair_config'])
    refs = {key: checked(v) for key,v in k.get('reference_pair', {}).items()}
    if set(refs)-{'front_mesh','back_mesh'}: raise ValueError('Only reference front/back mesh identities supported')
    room = k['photo_room_mm']
    if len(room)!=3 or sorted(room[:2]) != [54.3,86.3] or room[2]!=1.2:
        raise ValueError('Keep original photo room, portrait may rotate XY')
    hardware = k['hardware']
    if hardware['scale'] != 1 or hardware['peg_height_mm'] != 8:
        raise ValueError('Full original unscaled hardware required')
    profile = checked(hardware['profile_manifest'])
    master = factory.load(profile['path'])
    if master.get('profile_id') != 'original-instax-split-snap-8mm-v1': raise ValueError('Unknown original profile master')
    hardware_inputs=[checked(rec,Path(profile['path']).parent) for rec in [master['peg'],master['socket'],*master['source_helpers']]]
    original_profile_hashes = {master[role]['sha256'] for role in ('peg', 'socket')}
    process = k['process']
    for role in ('front','back'):
        p = process[role]
        if not all(x in p for x in ('infill_percent','pattern','min_bead_percent')):
            raise ValueError('Explicit per-part process choice required')
        if not 0<=p['infill_percent']<=100 or not 0<p['min_bead_percent']<=100 or not isinstance(p['pattern'],str) or not p['pattern'].strip():
            raise ValueError('Invalid process choice')
    process = freeze_bindings(process,base)
    gaps, notes, states, planned = [], [], [], {}
    scope = k.get('execution_scope')
    recipe = None
    if scope == 'production':
        if not k.get('base_recipe'):
            gaps.append('Production requires a current base_recipe and reviewed-master intake; no recipe emitted')
        else:
            b = checked(k['base_recipe']); original = factory.load(b['path'])
            if factory.execution_policy(original)['execution_scope']!='production': raise ValueError('Production base must itself be production')
            if original['design_id'] != k['design_id'] or original['stage1']['claim'] != k['claim']:
                raise ValueError('Base recipe design/claim mismatch')
            if checked(original['source'],Path(b['path']).parent)!=source: raise ValueError('Base recipe source differs from selected master')
            try:
                from frame_factory_master_intake import validate_intake
                validate_intake(Path(b['path']), original)
            except ValueError as exc:
                gaps.append('Current production master intake unresolved: '+str(exc))
            else:
                relative_brief_paths=[]
                def inspect_brief(value):
                    if isinstance(value,dict):
                        if {'path','sha256'}<=value.keys() and not Path(value['path']).is_absolute():
                            relative_brief_paths.append(value['path'])
                        for v in value.values():inspect_brief(v)
                    elif isinstance(value,list):
                        for v in value:inspect_brief(v)
                inspect_brief(original['stage1'])
                if relative_brief_paths:
                    gaps.append('Reviewed style brief has relative file paths; relocation needs an explicit same-brief binding solution, no recipe emitted')
                else:
                    recipe = freeze_bindings(original,Path(b['path']).parent)
                    # Canonical brief hash includes literal path spelling: even
                    # /tmp -> /private/tmp would invalidate a reviewed intake.
                    recipe['stage1']=copy.deepcopy(original['stage1'])
    elif scope == 'diagnostic':
        if not isinstance(k.get('diagnostic_purpose'),str) or not k['diagnostic_purpose'].strip():
            raise ValueError('Explicit bounded diagnostic purpose required')
    else: raise ValueError('Explicit production or diagnostic scope required')

    # Paths/poses are bound statements, not evidence of native fit or approval.
    seat = k.get('installed_seat')
    if seat is None:
        gaps.append('Current native-derived installed seat not supplied')
    else:
        if seat.get('state') not in ('provisional','native_derived_claim') or seat.get('qualified') or seat.get('approved'):
            raise ValueError('Seat state is a scoped claim, never automatic qualification')
        matrix(seat['source_to_installed_4x4'],hardware=True)
        seat = freeze_bindings(seat,base)
        if seat['state']=='native_derived_claim':
            if not seat.get('evidence') or not seat.get('subjects'):
                raise ValueError('Native seat claim requires bound evidence and exact pair subjects')
            if seat['subjects'] != refs: raise ValueError('Seat evidence subjects differ from reference pair')
        else: gaps.append('Installed seat remains provisional; no new functional optical/fit qualification')
    common_inputs=list(verified.values())
    directory.mkdir(parents=True)
    if scope == 'diagnostic':
        path=directory/'recipe.json'
        factory.init(path,k.get('style','Resolved components; style review external'),k['design_id'],k['claim'],
                     diagnostic_purpose=k['diagnostic_purpose'])
        recipe=factory.load(path)
    if recipe is not None:
        recipe.update(revision=k['revision'], source=source, stages=[], handoff=None)
        recipe['stage2']['photo_room_mm']=[86.3,54.3,1.2] # runner canonical platform; original XY pose remains in component configs
        recipe['stage2']['resolved_process_choice']=process
        recipe['compiled_from']=bind(config)
        recipe['scope']='Resolved component construction and explicitly existing-evidence diagnostics; not raw-master renewal or approval'
    seen=set(); completed={}
    for spec in k['stages']:
        sid=spec['id'];kind=spec['adapter'];deps=spec.get('depends_on',[])
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]*',sid) or sid in seen: raise ValueError('Invalid/duplicate stage id')
        if any(d not in seen for d in deps): raise ValueError('Stages must be topologically ordered; no forward/cyclic dependency')
        seen.add(sid)
        if spec.get('config') is None or any(d not in completed for d in deps) or recipe is None:
            gaps.append(sid+': unresolved config/dependency or production intake')
            states.append({'id':sid,'status':'IE_NOT_EMITTED'});continue
        resolved_deps=[terminal for dep in deps for terminal in completed[dep]]
        bound_config=checked(spec['config']); cp=Path(bound_config['path']); cfg=freeze_bindings(factory.load(cp),cp.parent)
        sd=directory/'stages'/sid;sd.mkdir(parents=True)
        frozen=sd/'CONFIG.json'; out=sd/'result'; inputs=[bound_config,*common_inputs,bind(config)]
        # Every nested frozen binding is also a current runner input.
        def records(value):
            if isinstance(value,dict):
                if {'path','sha256'}<=value.keys(): inputs.append(checked(value,cp.parent))
                for v in value.values():records(v)
            elif isinstance(value,list):
                for v in value:records(v)
        records(cfg)
        script=None;outputs=[];argv=[];code=[];packages=[]
        artifact=spec.get('artifact')
        if artifact is not None and artifact not in ('front_mesh','back_mesh'): raise ValueError('Construction artifact must be front/back mesh')
        if kind in GEOMETRY:
            name,schema,report,packages=GEOMETRY[kind]
            if cfg.get('schema') != schema: raise ValueError(sid+': adapter/config schema mismatch')
            if cfg.get('claim')!=k['claim']: raise ValueError('Construction claim differs from recipe')
            operands=[]
            if kind=='assembly':
                from frame_factory_configured_assembly import validate
                validate(cfg) # numeric dimensions/hash/transforms only; no arrays/build
                if not cfg['objects']: raise ValueError('Empty mechanical-envelope replay is not front construction')
                for obj in cfg['objects']:
                    if obj['operation']=='literal_concat':operands.extend(obj['parts'])
                obj_id=spec.get('object_id')
                if artifact and obj_id not in [o['id']for o in cfg['objects']]:raise ValueError('Declare exact artifact object_id')
                if artifact:planned[artifact]=str(out/(obj_id+'.npz'))
            elif kind=='boolean':
                if cfg.get('operation')!='left_fold_binary_add' or len(cfg.get('operands',[]))<2:raise ValueError('Ordered2+operand Boolean required')
                operands=cfg['operands']
                if artifact:planned[artifact]=str(out/'ACTUAL-BOOLEAN-RESULT.npz')
            else:
                p=cfg['platform']
                if p['room_mm']!=[86.3,54.3,1.2] or p['hardware_scale']!=1 or p['peg_height_mm']!=8:raise ValueError('Back changes original platform')
                if checked(p['canonical_profile_manifest'])!=profile:raise ValueError('Back uses different profile master')
                matrix(p['to_installed_4x4'],hardware=True)
                code=[SOURCE/'frame_factory_back_invariants.py']
                if artifact:planned[artifact]=str(out/'ACTUAL-CONSTRUCTED-BACK.npz')
            for operand in operands:
                # A role label cannot make a known original profile art-scalable.
                is_original_profile = operand['source']['sha256'] in original_profile_hashes
                matrix(operand['to_assembly_4x4'],hardware=(operand.get('role')=='hardware' or is_original_profile))
                if any(operand['source']['sha256']==v['sha256'] for v in refs.values()):
                    raise ValueError('Finished current pair cannot masquerade as construction input')
            cfg['emit_meshes']=True # same geometry; explicitly request actual outputs
            outputs=[str(out/report)]+([planned[artifact]]if artifact else [])
            script=SOURCE/name;argv=[str(frozen),'--out',str(out)]
            code += [SOURCE/'frame_factory_configured_assembly.py'] if kind!='assembly' else []
        elif kind=='layout':
            architecture=Path(cfg['architecture']);architecture=architecture if architecture.is_absolute()else cp.parent/architecture
            inputs.append(bind(architecture));cfg['architecture']=str(architecture)
            script=SOURCE/'frame_factory_layout_stage.py';argv=['--config',str(frozen),'--output',str(out/'LAYOUT.json')]
            outputs=[str(out/'LAYOUT.json')];code=[SOURCE/'frame_layout.py'];packages=['numpy','shapely']
        elif kind in ('optical','native_existing'):
            if spec.get('evidence_scope')!='existing_bound_evidence':raise ValueError('Existing optical/native evidence needs explicit bounded scope')
            if artifact:raise ValueError('Evidence parse/screen cannot produce a constructed mesh')
            factory.save(frozen,cfg)
            if kind=='optical':
                from frame_factory_optical_recipe import prepare
                generator=SOURCE/'frame_factory_optical_recipe.py'
            else:
                from frame_factory_native_recipe import prepare
                generator=SOURCE/'frame_factory_native_recipe.py'
            generated=sd/'generated'
            prepare(frozen,generated,interpreter)
            sub=factory.load(generated/'recipe.json')
            for stage in sub['stages']:
                stage=copy.deepcopy(stage);stage['id']=sid+'-'+stage['id']
                stage['depends_on']=[sid+'-'+d for d in stage.get('depends_on',[])]+([]if stage.get('depends_on')else resolved_deps)
                stage['inputs'] += inputs
                stage['code_dependencies'] += [bind(generator),bind(__file__)]
                stage['evidence_scope']='Existing bound archives/meshes only; not computed construction outputs'
                recipe['stages'].append(stage)
            notes.append(sid+': existing-input diagnostic; cannot establish newly generated pair fit/native/appearance')
            nonterminals={d for stage in sub['stages'] for d in stage.get('depends_on',[])}
            completed[sid]=[sid+'-'+stage['id'] for stage in sub['stages'] if stage['id'] not in nonterminals]
            states.append({'id':sid,'status':'COMPILED_EXISTING_EVIDENCE_ONLY'});continue
        else:raise ValueError('Unknown adapter: '+str(kind))
        if artifact and any(s.get('artifact')==artifact for s in states):raise ValueError('Duplicate artifact owner')
        factory.save(frozen,cfg);inputs.append(bind(frozen))
        inputs=list({(v['path'],v['sha256']):v for v in inputs}.values())
        stage=dict(id=sid,kind='local_processing',script=bind(script),argv=[str(interpreter),str(script),*argv],
                   cwd=str(SOURCE.parent),inputs=inputs,outputs=outputs,depends_on=resolved_deps,
                   code_dependencies=[bind(p)for p in dict.fromkeys([*code,Path(__file__)])],packages=packages,
                   no_printer_or_network_actions=True,
                   compilation_scope='Resolved configuration only; adapter runtime checks and actual evidence remain required')
        recipe['stages'].append(stage);completed[sid]=[sid]
        states.append({'id':sid,'adapter':kind,'artifact':artifact,'status':'COMPILED_NOT_RUN',
                       'original_config':bound_config,'execution_config':bind(frozen),
                       'geometry_edit':'None; binding paths absolute and emit_meshes=True only'})
    if recipe is not None:
        recipe_path=directory/'recipe.json';factory.execution_policy(recipe);factory.save(recipe_path,recipe)
        # Validate cache contract on roots only: dependent execution requires real
        # COMPLETE caches, which are deliberately not invented during compilation.
        for s in recipe['stages']:
            if not s.get('depends_on'):factory.stage_contract(recipe_path,s['id'])
        recipe_binding=bind(recipe_path)
    else:recipe_binding=None
    for role in ('front_mesh','back_mesh'):
        if role not in planned:gaps.append(role+': no construction adapter output resolved')
    inventory=dict(schema='frame-configured-pair-incomplete-inventory/v1',design_id=k['design_id'],revision=k['revision'],claim=k['claim'],
        status='INCOMPLETE_NOT_HANDOFF',recipe=recipe_binding,execution_scope=scope,source=source,config=bind(config),
        artifacts={key:{'state':'NOT_PRODUCED_OR_VERIFIED','planned_path':planned.get(key),'sha256':None}for key in factory.ARTIFACTS},
        reference_pair_only=refs,hardware_obligations={key:'REQUIRED_NOT_QUALIFIED'for key in OBLIGATIONS},
        process_choice=process,installed_seat_claim=seat,
        checks={key:{'decision':'INSUFFICIENT EVIDENCE','report':None}for key in factory.CHECKS},
        reviews={key:{'decision':'INSUFFICIENT EVIDENCE','report':None}for key in factory.review_roles(k['claim'])},
        print_authorized=False,publication_authorized=False)
    factory.save(directory/'INCOMPLETE-INVENTORY.json',inventory)
    report=dict(schema='frame-configured-pair-compile-report/v1',status='IE'if gaps else'COMPILED_RESOLVED_PORTION_NOT_RUN',
        scope='Compiler metadata/preflight only; not raw-master conversion or whole pair/quality/native/fit approval',
        recipe=recipe_binding,inventory=bind(directory/'INCOMPLETE-INVENTORY.json'),config=bind(config),compiler=bind(__file__),
        stages=states,gaps=gaps,notes=notes,verified_inputs=list(verified.values()),
        limitations=['No geometry, renderer, slicer or stage executed','Full adapter geometry/invariant validation occurs only at actual execution',
                     'Independent root cache contracts checked; dependent stages require real predecessor caches',
                     'No resource-release guard added to runner; actual jobs still need separate reviewed resource/release control',
                     'Any native-derived seat is an exact-subject evidence claim, not compiler qualification',
                     'Process choices preserved but not applied to existing sliced evidence or independently verified'],
        print_authorized=False,publication_authorized=False)
    factory.save(directory/'COMPILE-REPORT.json',report)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);p.add_argument('--python',type=Path,default=Path(sys.executable));a=p.parse_args()
    try:
        r=compile_recipe(a.config,a.directory,a.python)
        print(json.dumps({'status':r['status'],'recipe':r['recipe'],'report':bind(a.directory/'COMPILE-REPORT.json')}))
        raise SystemExit(3 if r['status']=='IE'else 0)
    except (ValueError,KeyError,OSError)as e:p.exit(2,str(e)+'\n')
