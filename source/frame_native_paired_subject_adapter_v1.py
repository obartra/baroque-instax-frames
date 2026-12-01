"""Data-driven subject and finite-cohort guards around frozen paired mask math.

Only recorded literal inventory guards are specialized. Geometry, projection,
HEIGHT, positivity, cameras, WHITE construction and difference math are frozen.
"""
import ast,hashlib,inspect
import numpy as np
import frame_native_combined_positive_mid_subset_v1 as mid
import frame_native_common_height_back_positive_prism_v1 as common
import frame_native_paired_pose_positive_mask_v1 as paired
import frame_native_oblique_film_mask as optical
import frame_native_full_slab_film_mask as slab
import frame_native_full_slab_film_mask_cached_v2 as cached

def install_config_guard(c):
    mid.require(mid.binding(optical.__file__)==c['frozen_modules']['optical'],'Frozen optical module changed')
    fn=optical.validate_config;tree=ast.parse(inspect.getsource(fn));before=ast.dump(tree,include_attributes=False);edits=[]
    class PoseClearanceOnly(ast.NodeTransformer):
        def visit_Call(self,node):
            if isinstance(node.func,ast.Name)and node.func.id=='zip'and len(node.args)==3:
                target=node.args[2]
                if isinstance(target,ast.Subscript)and isinstance(target.value,ast.Name)and target.value.id=='k'and isinstance(target.slice,ast.Constant)and target.slice.value=='room_mm':
                    edits.append(dict(line=target.lineno,old='room_mm',new='pose_clearance_xy_mm',context='third argument of pose-containment zip only'));target.slice=ast.Constant('pose_clearance_xy_mm')
            return self.generic_visit(node)
    tree=PoseClearanceOnly().visit(tree);ast.fix_missing_locations(tree);mid.require(len(edits)==1,'Unexpected pose domain guard structure')
    scope={};exec(compile(tree,fn.__code__.co_filename,'exec'),fn.__globals__,scope);new=scope[fn.__name__]
    optical.validate_config=slab.validate_config=cached.validate_config=new
    return dict(function=fn.__module__+'.'+fn.__name__,old_AST_sha256=hashlib.sha256(before.encode()).hexdigest(),new_AST_sha256=hashlib.sha256(ast.dump(tree,include_attributes=False).encode()).hexdigest(),literal_edits=edits,nominal_working_room_guard_unchanged=True,stock_and_projection_math_unchanged=True)

def specialize(fn,replacements,expected_counts):
    tree=ast.parse(inspect.getsource(fn));before=ast.dump(tree,include_attributes=False)
    counts={k:0 for k in replacements};edits=[]
    class OnlyConstants(ast.NodeTransformer):
        def visit_Constant(self,node):
            if node.value in replacements:
                old=node.value;counts[old]+=1;edits.append(dict(line=node.lineno,old=old,new=replacements[old]))
                return ast.copy_location(ast.Constant(replacements[old]),node)
            return node
    tree=OnlyConstants().visit(tree);ast.fix_missing_locations(tree)
    mid.require(counts==expected_counts,'Unexpected subject/cohort guard AST structure: '+fn.__name__)
    scope={};exec(compile(tree,fn.__code__.co_filename,'exec'),fn.__globals__,scope)
    return scope[fn.__name__],dict(function=fn.__module__+'.'+fn.__name__,old_AST_sha256=hashlib.sha256(before.encode()).hexdigest(),new_AST_sha256=hashlib.sha256(ast.dump(tree,include_attributes=False).encode()).hexdigest(),literal_edits=edits,only_recorded_literal_guards_changed=True)

def install(c):
    for module,key in [(mid,'mid'),(common,'common'),(paired,'paired')]:
        mid.require(mid.binding(module.__file__)['sha256']==c['frozen_modules'][key]['sha256'],'Frozen module changed: '+key)
    f=mid.read(c['front_config']);b=mid.read(c['back_packet'])
    mid.checked(c['front_source_mesh']);mid.checked(c['back_source_mesh'])
    mid.require(b['back']['sha256']==c['back_source_mesh']['sha256'],'Wrong BACK source')
    mid.require(f['actual_paths']==c['front_paths']and b['paths']==c['back_paths'],'Wrong paths')
    mid.require(len(f['poses'])==c['pose_count']and len(f['views'])==10,'Wrong finite cohort')
    for key,n in [('front_paths',c['front_commands']),('back_paths',c['back_commands'])]:
        with np.load(mid.checked(c[key]),allow_pickle=False)as a:mid.require(len(a['z'])==n,'Wrong complete path count')
    changes=[install_config_guard(c)]
    mid.validate_front,q=specialize(mid.validate_front,{738647:c['front_commands'],138:c['front_groups']},{738647:1,138:3});changes.append(q)
    old_sha='9915072ddd79cced0d25e68ef0cabec3374ee9043bce4687018498df345fe241'
    mid.validate_back,q=specialize(mid.validate_back,{64916:c['back_commands'],old_sha:c['back_source_mesh']['sha256'],'all79courses':c['back_course_key']},{64916:1,old_sha:1,'all79courses':2});changes.append(q)
    common.stock_depth_bound,q=specialize(common.stock_depth_bound,{10:c['pose_count']},{10:1});changes.append(q)
    for name,count in [('validate_result',2),('pure_back',1),('run',2)]:
        fn,q=specialize(getattr(paired,name),{10:c['pose_count']},{10:count});setattr(paired,name,fn);changes.append(q)
    return dict(adapter=mid.binding(__file__),subject_contract=c,AST_changes=changes,scope='Only exact subject counts/hash/schema and finite pose-count guards/slices specialized; all original complete inventory, positivity, HEIGHT, geometry and WHITE tests remain active. Ten camera views unchanged.')
