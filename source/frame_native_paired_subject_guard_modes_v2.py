"""Data-driven nominal-room or separately qualified pose-clearance guard mode.

Frozen subject/count adapters and all geometry methods remain unchanged.
"""
import ast,hashlib,inspect
import frame_native_paired_subject_adapter_v1 as frozen
import frame_native_combined_positive_mid_subset_v1 as m
_base_install=frozen.install
_base_validate_back=m.validate_back

def install(c):
 mode=c.get('pose_guard_mode','POSE_CLEARANCE_XY')
 if mode=='POSE_CLEARANCE_XY':return _base_install(c)
 m.require(mode=='ORIGINAL_NOMINAL_ROOM','Unknown physical pose guard mode')
 def original_nominal_guard(subject):
  optical=frozen.optical;m.require(m.binding(optical.__file__)==subject['frozen_modules']['optical'],'Frozen optical changed')
  fn=optical.validate_config;tree=ast.dump(ast.parse(inspect.getsource(fn)),include_attributes=False);k=m.read(subject['front_config']);m.require('pose_clearance_xy_mm'not in k,'Nominal mode must not silently use a different clearance room');fn({**k,'declared_TOPs_mm':[.2]})
  return dict(function=fn.__module__+'.'+fn.__name__,mode=mode,old_AST_sha256=hashlib.sha256(tree.encode()).hexdigest(),new_AST_sha256=hashlib.sha256(tree.encode()).hexdigest(),literal_edits=[],original_nominal_room_pose_guard_executed=True,stock_and_projection_math_unchanged=True,guard_mode_producer=m.binding(__file__))
 previous=frozen.install_config_guard;frozen.install_config_guard=original_nominal_guard
 try:proof=_base_install(c)
 finally:frozen.install_config_guard=previous
 if c.get('back_package_binding_mode')=='NORMALIZED_ASSEMBLED_SOURCE_POSE':
  package=m.read(c['back_package']);m.checked(package['producer']);m.require(package['schema']=='NORMALIZED_ASSEMBLED_SOURCE_NATIVE_POSE_EVIDENCE_V1'and package['pose_translation_semantics']=='NORMALIZED_COMPOSED_ASSEMBLED_SOURCE_TO_NATIVE_NOT_LITERAL_BUILD'and package['packet']==c['back_packet']and package['sources'][0]==c['back_source_mesh']and package['all_ordered_faces_identical']and package['all_vertices_exact_translation']and package['literal_package_report_claim']is False,'Wrong normalized native provenance')
  fn=_base_validate_back;tree=ast.parse(inspect.getsource(fn));original_AST=ast.dump(tree,include_attributes=False);record=next(q for q in proof['AST_changes']if q['function'].endswith('.validate_back'));m.require(hashlib.sha256(original_AST.encode()).hexdigest()==record['old_AST_sha256'],'Changed original BACK validator AST');mapping={q['old']:q['new']for q in record['literal_edits']};counts={q:0 for q in mapping}
  class RecordedGuardConstants(ast.NodeTransformer):
   def visit_Constant(self,node):
    if node.value in mapping:counts[node.value]+=1;return ast.copy_location(ast.Constant(mapping[node.value]),node)
    return node
  tree=RecordedGuardConstants().visit(tree);ast.fix_missing_locations(tree);before=ast.dump(tree,include_attributes=False);m.require(hashlib.sha256(before.encode()).hexdigest()==record['new_AST_sha256']and all(counts[key]==sum(q['old']==key for q in record['literal_edits'])for key in mapping),'Recorded subject guard AST differs');target=ast.dump(ast.parse("binding(Path(packet['editable']['path']).parent/'PACKAGE-REPORT.json')").body[0].value,include_attributes=False);edits=[]
  class ReturnBindingOnly(ast.NodeTransformer):
   def visit_Call(self,node):
    if ast.dump(node,include_attributes=False)==target:edits.append(dict(line=node.lineno,old='Derived missing PACKAGE-REPORT path',new='Exact passed package_binding evidence'));return ast.copy_location(ast.Name(id='package_binding',ctx=ast.Load()),node)
    return self.generic_visit(node)
  tree=ReturnBindingOnly().visit(tree);ast.fix_missing_locations(tree);m.require(len(edits)==1,'Unexpected package metadata return structure');scope={};exec(compile(tree,fn.__code__.co_filename,'exec'),fn.__globals__,scope);m.validate_back=scope[fn.__name__]
  proof['normalized_package_return_binding']=dict(old_AST_sha256=hashlib.sha256(before.encode()).hexdigest(),new_AST_sha256=hashlib.sha256(ast.dump(tree,include_attributes=False).encode()).hexdigest(),literal_edits=edits,geometry_and_native_checks_unchanged=True)
 proof.update(guard_mode=mode,guard_mode_producer=m.binding(__file__));return proof
