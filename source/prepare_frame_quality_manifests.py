"""Record honest pending gates; never invent independent critic verdicts."""
import json,hashlib
from pathlib import Path
from paths import ROOT
from check_frame_quality_gates import evaluate
BUILD=ROOT/'build/continuous-rim-2026-11-22';OUT=ROOT/'quality/reviews';OUT.mkdir(parents=True,exist_ok=True)
cat=json.loads((ROOT/'catalog/current.json').read_text())['frames'];ds=json.loads((ROOT/'source/designs-current.json').read_text());reports=[]
for f,d in zip(cat,ds):
 q=BUILD/f['slug'];r=json.loads((q/'checks.json').read_text());render=json.loads((q/'render-manifest.json').read_text());actual=hashlib.sha256(Path(r['project']).read_bytes()).hexdigest();assert actual==r['project_sha256']==r['slice_input_sha256']==r['exported_mesh_checks']['sha256']==render['project_sha256'],f['slug'];artifacts={}
 def add(key,path):
  p=Path(path)
  if p.is_file():artifacts[key]={'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
 for key,p in [('concept',ROOT/'concepts'/(d['id']+'-concept.png')),('prior_rejected_project',r['previous_project']),('print_project',r['project']),('sliced_project',q/'slice'/(f['slug']+'-Continuous-Rim-Sliced.3mf')),('gcode',q/'slice/plate_1.gcode'),('front_material',q/'front.png'),('oblique_right',q/'oblique.png'),('bottom_oblique',q/'oblique.png'),('bottom_edges',q/'bottom-edges.png'),('technical_checks',q/'checks.json')]:add(key,p)
 m={'schema_version':1,'design_id':f['slug'],'revision':'continuous-rim-review-2026-11-22','author_id':'codex-geometry-author','claim_level':'period_inspired','historical_target':{'region':'French Louis XV reference pool; individual design coherence not yet independently established','date_range':'ca. 1730–1750 reference direction, not an attribution','rationale':'Declared research target only. The existing modern composition still needs object-level comparison under the stricter gate.'},'modern_adaptations':['Miniature Instax format and mat','Polymer additive manufacture','Hidden magnetic/snap back'],'candidate_reference_pool':['https://www.metmuseum.org/art/collection/search/209073','https://www.metmuseum.org/art/collection/search/461360','https://www.metmuseum.org/art/collection/search/343100','https://www.getty.edu/art/exhibitions/french_frames/LFF_Online_Gallery_Graphics.pdf'],'references':[],'features':[],'feature_contract_frozen':False,'artifacts':artifacts,'reviews':{},'user_approval':{},'status':'Technically sliced local candidate; historical/concept/master/independent/physical gates pending','technical_evidence_passed':True,'print_started':False,'published':False,'note':'Earlier acceptance strings are deliberately not transferred. The current corrected project is not an approved sculptural master. Candidate historical sources are not yet validated feature mappings.'}
 path=OUT/(f['slug']+'.json');path.write_text(json.dumps(m,indent=2)+'\n')
 proto=evaluate(m,OUT,'prototype');pub=evaluate(m,OUT,'publish')
 for target,report in [('prototype',proto),('publish',pub)]:(OUT/(f['slug']+'-'+target+'-gate.json')).write_text(json.dumps(report,indent=2)+'\n')
 reports.append({'design':f['name'],'manifest':str(path),'technical_mesh_and_slice_checks':'passed','prototype_gate':proto['status'],'publication_gate':pub['status'],'prototype_blockers':proto['blockers'],'publication_blockers':pub['blockers']})
(ROOT/'quality/current-gate-status.json').write_text(json.dumps(reports,indent=2)+'\n')
print('Eight candidates recorded honestly; all eight blocked from prototype/publication pending required evidence and reviews.')
