# Direct-Gcode variant of frame_native_parse.py. Motion loop is unchanged.
# Optional archive provenance is explicit; absent export is never fabricated.
#!/usr/bin/env python3
"""Generic Bambu line/IJ-arc evidence parser; no printer or slicing operations.

Derived from the retained independent compact parser. Positions honor G90/G91;
extrusion honors M82/M83. Unsupported model arcs fail instead of becoming lines.
Nominal paths and heat/material evidence are not manufacturing approval.
"""
from pathlib import Path
import json,re,math,hashlib,zipfile,collections,time
import numpy as np,shapely
from shapely.geometry import LineString,Point
import argparse
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',type=Path,required=True);p.add_argument('--sliced',type=Path);p.add_argument('--gcode',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
PROJECT=args.project.resolve();SLICED=args.sliced.resolve() if args.sliced else None;G=args.gcode.resolve();O=args.output.resolve()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def validate_archive(archive):
 names=archive.namelist()
 if len(names)!=len(set(names)):raise ValueError('Duplicate archive member names are ambiguous; refuse evidence.')
 if archive.testzip() is not None:raise ValueError('Corrupt evidence archive.')
with zipfile.ZipFile(PROJECT)as zz:
 validate_archive(zz);cfg=json.loads(zz.read('Metadata/project_settings.config'))
if SLICED is not None:
 with zipfile.ZipFile(SLICED)as zz:
  validate_archive(zz)
  if zz.read('Metadata/plate_1.gcode')!=G.read_bytes():raise ValueError('Embedded Gcode differs from the supplied paths.')
O.mkdir(parents=True,exist_ok=False)
# Bambu's three-decimal millimetre coordinates round arc endpoints/centres.
# This bounds that numerical radius discrepancy, NOT physical bead tolerance.
ARC_RADIUS_ROUNDING_MM=.0025
KNOWN_MODEL_G_COMMANDS={'G0','G1','G2','G3','G4','G17','G18','G19','G20','G21','G90','G91','G90.1','G91.1','G92'}
roles=collections.Counter();tools=collections.Counter();toolzs=collections.defaultdict(list);heat=[];trans=[];layerrows=[];flags=[];allmeta=[];points=[];offset=[0];geom=[];meta=[];prev=None;firstfoot=[];strokeid=0;needstart=True;lastde=False;logical=0.;height=.2;width=.42;role='Custom';tool=-1;x=y=z=ee=0.;relE=True;relativeXYZ=False;arcPlane='G17';absoluteCenter=False;inchUnits=False;arcnum=0;starttime=time.monotonic();prevZ=None;TARGETS={.2,.28,.36,.44,.92,1.,1.08,1.16,1.64,1.72,1.8,1.88,1.96,2.04,2.12,2.36,2.44,2.52,3.08,3.16,3.24,3.48,3.56,3.64,3.72,4.04,4.12,4.2,2.84,2.92,3.,3.32,4.52,4.6,4.68,4.76,4.84,4.92,5.,5.08,5.16,5.24}
# Own per-layer nominal-bead footprint screen. It is a geometric sensitivity screen, not physical bead calibration.
def flush():
 global geom,meta
 geom=[];meta=[]
with G.open()as f:
 for ln,line in enumerate(f,1):
  if line.startswith('; FEATURE:'):role=line.split(':',1)[1].strip()
  if line.startswith('; Z_HEIGHT:'):
   flush();logical=float(line.split(':',1)[1]);needstart=True
  if line.startswith('; LAYER_HEIGHT:'):height=float(line.split(':',1)[1])
  if line.startswith('; LINE_WIDTH:'):width=float(line.split(':',1)[1])
  ss=line.split(';',1)[0].strip().split()
  if not ss:continue
  cmd=ss[0];q={}
  for t in ss[1:]:
   try:q[t[0]]=float(t[1:])
   except ValueError:pass
  if not all(math.isfinite(v)for v in q.values()):raise ValueError(f'Nonfinite parameter at Gcode line {ln}.')
  if logical>0 and role not in ['Custom','Flush','Prime tower'] and cmd.startswith('G') and cmd not in KNOWN_MODEL_G_COMMANDS:
   raise ValueError(f'Unsupported model motion or coordinate command {cmd} at line {ln}; refuse to skip it.')
  if re.fullmatch(r'T\d+',cmd):tool=int(cmd[1:]);trans.append({'line':ln,'tool':tool,'logical_z':logical});needstart=True
  if cmd=='M620.6'and'I'in q:tool=int(q['I'])
  if cmd in ['M104','M109','M140','M190','M141','M191']:heat.append({'line':ln,'command':ss,'logical_z':logical,'role':role})
  if cmd in ['G17','G18','G19']:arcPlane=cmd
  if cmd=='G90.1':absoluteCenter=True
  if cmd=='G91.1':absoluteCenter=False
  if cmd=='G20':inchUnits=True
  if cmd=='G21':inchUnits=False
  if cmd=='G90':relativeXYZ=False
  if cmd=='G91':relativeXYZ=True
  if cmd=='M83':relE=True
  if cmd=='M82':relE=False
  if cmd=='G92':
   ee=q.get('E',ee);x=q.get('X',x);y=q.get('Y',y);z=q.get('Z',z)
  if cmd not in ['G0','G1','G2','G3']:continue
  nx,ny,nz=([x+q.get('X',0),y+q.get('Y',0),z+q.get('Z',0)] if relativeXYZ else [q.get('X',x),q.get('Y',y),q.get('Z',z)]);de=q.get('E',0)if relE else q.get('E',ee)-ee
  if 'E'in q:ee=ee+q['E']if relE else q['E']
  moving=nx!=x or ny!=y or cmd in ['G2','G3'];positive=de>0 and moving and logical>0 and role not in ['Custom','Flush','Prime tower']
  if positive:
   if inchUnits:raise ValueError('Unsupported inch-unit model paths; frame geometry is millimetres.')
   if cmd in ['G2','G3'] and (arcPlane!='G17' or absoluteCenter):raise ValueError('Unsupported model arc plane or absolute IJ centre mode.')
   if cmd in ['G2','G3'] and not ('I' in q or 'J' in q):raise ValueError('Unsupported model arc without IJ centre; do not approximate it as a straight line.')
   if cmd in ['G2','G3']and('I'in q or'J'in q):
    cx,cy=x+q.get('I',0),y+q.get('J',0);rad=math.hypot(x-cx,y-cy);endrad=math.hypot(nx-cx,ny-cy)
    if rad<=0 or endrad<=0 or abs(rad-endrad)>ARC_RADIUS_ROUNDING_MM:
     raise ValueError(f'Invalid IJ arc radius at line {ln}; endpoint mismatch exceeds coordinate-rounding bound.')
    a0=math.atan2(y-cy,x-cx);a1=math.atan2(ny-cy,nx-cx);da=(a1-a0)%(2*math.pi)if cmd=='G3'else-((a0-a1)%(2*math.pi));da=da or(2*math.pi if cmd=='G3'else-2*math.pi);aa=np.linspace(a0,a0+da,max(2,int(math.ceil(abs(da)*rad/.025))+1));co=np.c_[cx+rad*np.cos(aa),cy+rad*np.sin(aa)];co[0]=[x,y];co[-1]=[nx,ny];arcnum+=1
   else:co=np.array([[x,y],[nx,ny]])
   if np.linalg.norm(np.diff(co,axis=0),axis=1).sum()>1e-9:
    if needstart:strokeid+=1
    mm={'line':ln,'z':logical,'physical_z':nz,'height':height,'width':width,'role':role,'tool':tool,'stroke_first':needstart,'stroke_id':strokeid,'e':de};geom.append(LineString(co));meta.append(mm);allmeta.append(mm);points.extend(co);offset.append(len(points));roles[role]+=1;tools[tool]+=1;toolzs[tool].append(logical);needstart=False
  elif de<0 or moving or nz!=z:needstart=True
  x,y,z=nx,ny,nz

np.savez_compressed(O/'ACTUAL-PATHS.npz',points=np.array(points),offset=np.array(offset),line=np.array([q['line']for q in allmeta]),z=np.array([q['z']for q in allmeta]),width=np.array([q['width']for q in allmeta]),height=np.array([q['height']for q in allmeta]),tool=np.array([q['tool']for q in allmeta]),role=np.array([q['role']for q in allmeta]),stroke=np.array([q['stroke_id']for q in allmeta]),volume=np.array([q['e']*math.pi*1.75**2/4 for q in allmeta]))
out={'gcode_sha256':sha(G),'project_sha256':sha(PROJECT),'sliced_sha256':sha(SLICED) if SLICED else None,'roles':dict(roles),'tools':dict(tools),'logical_layers':len(set(q['z']for q in allmeta)),'tool_model_z_ranges':{str(k):[min(v),max(v)]for k,v in toolzs.items()},'heat_commands':heat,'actual_tool_commands':trans,'settings':{k:cfg.get(k)for k in ['wall_sequence','initial_layer_line_width','elefant_foot_compensation','wall_generator','enable_support','support_filament','support_interface_filament','raft_layers','brim_type','enable_prime_tower','layer_height','initial_layer_print_height','filament_type','filament_settings_id','nozzle_temperature','textured_plate_temp','sparse_infill_density']}}
out['parser_contract']={'model_motion':'G0/G1 and XY relative-IJ G2/G3; other model G commands outside the explicit mode whitelist fail','arc_radius_coordinate_rounding_bound_mm':ARC_RADIUS_ROUNDING_MM,'physical_tolerance':False,'duplicate_archive_members':'rejected_before_parsing','arc_commands':arcnum}
out['native_archive_readback_performed']=SLICED is not None
out['embedded_gcode_equal']=None;out['archive_crc_error']=None
if SLICED is not None:
 with zipfile.ZipFile(SLICED)as zz:out['embedded_gcode_equal']=zz.read('Metadata/plate_1.gcode')==G.read_bytes();out['archive_crc_error']=zz.testzip()
out['evidence_scope']='Actual Gcode motion/material evidence only. Without a sliced archive, no engine-export geometry or effective-setting archive readback is claimed.'
(O/'PARSE-AUDIT.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items()if k not in ['heat_commands','settings']},indent=2))

if SLICED is not None and (not out['embedded_gcode_equal'] or out['archive_crc_error'] is not None):raise SystemExit(2)
