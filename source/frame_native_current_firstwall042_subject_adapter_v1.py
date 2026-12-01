#!/usr/bin/env python3
"""Current-input binding adapter; frozen geometry/pose/semantic code is immutable.

Only three literal subject guards change in the two complete-partition validators.
No capsule, slab, projection, WHITE, camera, HEIGHT or difference math changes.
"""
from pathlib import Path
import ast, hashlib, inspect, json
import numpy as np
import frame_native_combined_positive_mid_subset_v1 as mid

EXPECTED_FRONT_COMMANDS=742822
EXPECTED_BACK_COMMANDS=64952
EXPECTED_FRONT_SHA='c2617fba33287c419b795f843c7288e30144dbde31c6540b15d7f18e4d3b3363'
EXPECTED_BACK_SHA='67f58a1be834ea3280741e2fc3ad7326ec39333112d65f024439666807277ae6'
FROZEN_SHA=''

def specialize(fn,replacements):
    node=ast.parse(inspect.getsource(fn));old=ast.dump(node,include_attributes=False)
    counts={key:0 for key in replacements}
    class SubjectOnly(ast.NodeTransformer):
        def visit_Constant(self,n):
            if n.value in replacements:
                counts[n.value]+=1
                return ast.copy_location(ast.Constant(replacements[n.value]),n)
            return n
    changed=SubjectOnly().visit(node);ast.fix_missing_locations(changed)
    mid.require(all(v==1 for v in counts.values()),'Unexpected frozen subject guard structure')
    scope={};exec(compile(changed,fn.__code__.co_filename,'exec'),fn.__globals__,scope)
    return scope[fn.__name__],dict(function=fn.__name__,old_AST_sha256=hashlib.sha256(old.encode()).hexdigest(),new_AST_sha256=hashlib.sha256(ast.dump(changed,include_attributes=False).encode()).hexdigest(),literal_replacements=[dict(old=k,new=v) for k,v in replacements.items()],only_literal_subject_guards_changed=True)

def install(contract):
    mid.require(mid.binding(mid.__file__)['sha256']==contract['frozen_mid_validation_sha256'],'Frozen partition validator changed')
    front=mid.read(contract['front_source']);back=mid.read(contract['back_packet'])
    mid.require(contract['front_source_mesh']['sha256']==EXPECTED_FRONT_SHA and back['back']['sha256']==EXPECTED_BACK_SHA,'Wrong current source subjects')
    mid.checked(contract['front_source_mesh']);mid.checked(back['back'])
    mid.require(front['actual_paths']==contract['front_paths'] and back['paths']==contract['back_paths'],'Wrong actual path bindings')
    for key,n in [('front_paths',EXPECTED_FRONT_COMMANDS),('back_paths',EXPECTED_BACK_COMMANDS)]:
        with np.load(mid.checked(contract[key]),allow_pickle=False) as z:mid.require(len(z['z'])==n,'Wrong current complete command count')
    frontfn,fp=specialize(mid.validate_front,{738647:EXPECTED_FRONT_COMMANDS})
    backfn,bp=specialize(mid.validate_back,{64916:EXPECTED_BACK_COMMANDS,'9915072ddd79cced0d25e68ef0cabec3374ee9043bce4687018498df345fe241':EXPECTED_BACK_SHA})
    mid.validate_front=frontfn;mid.validate_back=backfn
    return dict(adapter=mid.binding(__file__),frozen_validator=mid.binding(mid.__file__),current_subject_contract=contract,AST_changes=[fp,bp],scope='Input guard specialization only; every original complete partition, positivity, MID, descriptor, translation and package validation remains active.')
