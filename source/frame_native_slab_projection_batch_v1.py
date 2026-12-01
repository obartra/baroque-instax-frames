"""Bounded group orchestration of the frozen conservative slab helper.

The exact original projection loop body is retained. Only its stop index and
the post-loop return are changed; union/cases use the original full-prefix path.
"""
from pathlib import Path
import argparse,ast,hashlib,inspect,json
import frame_native_combined_positive_mid_subset_v1 as m
import frame_native_full_slab_conservative_subset_v1 as frozen
import frame_native_paired_subject_adapter_v1 as adapter

def batch_function():
    source=ast.parse(inspect.getsource(frozen.run_view));node=source.body[0]
    original=ast.dump(source,include_attributes=False)
    loops=[(i,x)for i,x in enumerate(node.body)if isinstance(x,ast.For)]
    m.require(len(loops)==1,'Unexpected frozen projection loop structure')
    index,loop=loops[0];before=ast.dump(loop.body,include_attributes=False)if isinstance(loop.body,ast.AST)else ast.dump(ast.Module(body=loop.body,type_ignores=[]),include_attributes=False)
    m.require(isinstance(loop.iter,ast.Subscript)and isinstance(loop.iter.slice,ast.Slice)and loop.iter.slice.upper is None,'Unexpected frozen open-ended group slice')
    loop.iter.slice.upper=ast.Name(id='batch_stop',ctx=ast.Load())
    node.args.args.append(ast.arg(arg='batch_stop'));node.args.defaults.append(ast.Constant(None))
    # Keep all original context, existing-prefix validation, checkpointing and
    # the entire unchanged inner projection/exception body.
    stopcheck=ast.parse("validation.require(type(batch_stop) is int and len(records) < batch_stop <= min(len(j['groups']), len(records)+40), 'Fixed batch must add1..40new group slots')").body
    node.body[index:index]=stopcheck;index+=len(stopcheck)
    suffix=ast.parse("partial = {**j, 'groups': j['groups'][:len(records)]}\npartial_omitted = {vi: [i for i in omitted[vi] if i < len(records)]}\nvalidation.records_contract(k, partial, vi, records, partial_omitted, lookup)\nreturn {'prefix': frozen.binding(out / 'GROUP-PROJECTION-PREFIX.json'), 'groups_saved': len(records), 'batch_stop': batch_stop}\n").body
    node.body=node.body[:index+1]+suffix
    after=ast.dump(ast.Module(body=loop.body,type_ignores=[]),include_attributes=False);m.require(before==after,'Projection loop body changed')
    ast.fix_missing_locations(source);scope={};exec(compile(source,frozen.__file__,'exec'),frozen.__dict__,scope)
    proof=dict(frozen_producer=m.binding(frozen.__file__),original_function_AST_sha256=hashlib.sha256(original.encode()).hexdigest(),batch_function_AST_sha256=hashlib.sha256(ast.dump(source,include_attributes=False).encode()).hexdigest(),projection_loop_body_AST_sha256=hashlib.sha256(before.encode()).hexdigest(),projection_loop_body_exact=True,changes=['append batch_stop orchestration argument','bound original group slice upper by batch_stop','require1..40new slots','return validated partial prefix before original union/cases'],geometry_math_changed=False)
    return scope['run_view'],proof

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--subject-contract',type=Path,required=True);p.add_argument('--config',type=Path,required=True);p.add_argument('--bank',type=Path,required=True);p.add_argument('--affine-map',type=Path,required=True);p.add_argument('--view-index',type=int,required=True);p.add_argument('--resume-prefix',type=Path);p.add_argument('--stop-group',type=int,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    adapter.install_config_guard(m.read(m.binding(a.subject_contract)));fn,proof=batch_function();result=fn(a.config.resolve(),a.bank.resolve(),a.affine_map.resolve(),a.view_index,a.output.resolve(),None if a.resume_prefix is None else a.resume_prefix.resolve(),a.stop_group)
    m.atom(a.output/'BATCH-ORCHESTRATION-PROOF.json',dict(producer=m.binding(__file__),proof=proof,result=result));print(json.dumps(result))
