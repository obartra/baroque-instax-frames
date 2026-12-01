#!/usr/bin/env python3
"""Non-executing, source-bound G90/M83 underlay itinerary and state checks.

Writes JSON only. It neither writes G-code nor packages, slices or dispatches.
Geometry/source/ancestry/physical acceptance are external, separately scoped.
"""
from pathlib import Path
from decimal import Decimal as D
import argparse, hashlib, json, math, re


def binding(p):
    return dict(path=str(p.resolve()), sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def parameters(line):
    text=line.split(';', 1)[0].strip().split()
    if not text:
        return None, {}
    q={}
    for word in text[1:]:
        if re.fullmatch(r'[A-Z][-+]?(?:\d+(?:\.\d*)?|\.\d+)', word):
            value=D(word[1:])
            if not value.is_finite():
                raise ValueError('Nonfinite number')
            if word[0] in q and text[0] in ('G0','G1','G2','G3','G92','M204'):
                raise ValueError('Duplicate numeric motion parameter: '+word[0])
            q[word[0]]=value
        elif text[0] in ('G0','G1','G2','G3','G92','M204') and word and word[0] in 'XYZEFIJRKSPT':
            raise ValueError('Malformed or nonfinite motion parameter: '+word)
    return text[0], q


class State:
    def __init__(self):
        self.xyz={k:None for k in 'XYZ'}
        self.mode=None; self.e_mode=None; self.units='G21'; self.plane='G17'
        self.feed=None; self.accel=None; self.tool=None; self.depth=0
        self.debt={}; self.logical=None; self.role=None; self.width=None; self.height=None
        self.future_absolute_e=False; self.max_model_top=None
        self.object_controls=0

    def apply(self, line):
        for prefix,attr in [('; Z_HEIGHT:','logical'),('; FEATURE:','role'),
                            ('; LINE_WIDTH:','width'),('; LAYER_HEIGHT:','height')]:
            if line.startswith(prefix):
                value=line.split(':',1)[1].strip()
                setattr(self,attr,value if attr=='role' else D(value))
        cmd,q=parameters(line)
        if cmd is None:return
        if cmd=='M622':self.depth+=1
        elif cmd=='M623':
            self.depth-=1
            if self.depth<0:raise ValueError('Unbalanced conditional')
        if cmd in ('M624','M625','M486'):self.object_controls+=1
        if cmd in ('G90','G91'):self.mode=cmd
        if cmd in ('M82','M83'):
            self.e_mode=cmd
            if cmd=='M82':self.future_absolute_e=True
        if cmd in ('G20','G21'):self.units=cmd
        if cmd in ('G17','G18','G19'):self.plane=cmd
        if re.fullmatch(r'T\d+',cmd):self.tool=int(cmd[1:])
        if cmd=='M620.6' and 'I'in q:self.tool=int(q['I'])
        if cmd=='M204':self.accel=line.split(';',1)[0].strip()
        if cmd=='G92':
            for key in 'XYZ':
                if key in q:self.xyz[key]=q[key]
        if cmd not in ('G0','G1','G2','G3'):return
        old=dict(self.xyz)
        for key in 'XYZ':
            if key in q:
                if self.mode=='G91':
                    self.xyz[key]=None if self.xyz[key] is None else self.xyz[key]+q[key]
                else:self.xyz[key]=q[key]
        if 'F'in q:self.feed=q['F']
        if 'E'in q and self.e_mode=='M83':
            debt=self.debt.get(self.tool,D(0))
            self.debt[self.tool]=max(D(0),debt-q['E'])
        moving=old['X']!=self.xyz['X'] or old['Y']!=self.xyz['Y'] or cmd in ('G2','G3')
        if moving and q.get('E',D(0))>0 and self.logical is not None and self.role not in (None,'Custom','Flush','Prime tower'):
            z=self.xyz['Z']
            if z is None:raise ValueError('Unknown model Z')
            self.max_model_top=z if self.max_model_top is None else max(self.max_model_top,z)

    def snapshot(self):
        return dict(XYZ={k:str(v) if v is not None else None for k,v in self.xyz.items()},
                    xyz_mode=self.mode,e_mode=self.e_mode,units=self.units,plane=self.plane,
                    F=str(self.feed),acceleration=self.accel,tool=self.tool,
                    retract_debt=str(self.debt.get(self.tool,D(0))),conditional_depth=self.depth,
                    max_model_TOP=str(self.max_model_top),object_controls=self.object_controls,
                    logical_TOP=str(self.logical),role=self.role,width=str(self.width),height=str(self.height))


def eligibility(state, target):
    if state.mode!='G90' or state.e_mode!='M83' or state.units!='G21' or state.plane!='G17':
        raise ValueError('V1 requires known G90/M83/G21/G17')
    if state.depth or state.object_controls:raise ValueError('Conditional/object scope needs another implementation')
    if state.tool is None or state.debt.get(state.tool,D(0))!=0:raise ValueError('Active tool must have zero nominal retract debt')
    if any(v is None for v in state.xyz.values()) or state.xyz['Z']!=target:
        raise ValueError('Anchor must be physically at target TOP')
    if state.max_model_top is None or state.max_model_top>target:
        raise ValueError('Prior model stock exceeds target TOP')
    if state.feed is None or state.accel is None:raise ValueError('Feed/acceleration unknown')


def itinerary(snapshot, donor, target):
    """JSON intent, deliberately not command text or machine output."""
    before=donor['snapshot_before_first']; start=before['XYZ']; recipe=[]
    recipe.append(dict(action='retract',filament_mm='0.8',feed_mm_min='1800'))
    recipe.append(dict(action='set_travel_acceleration',acceleration='M204 S10000'))
    recipe.append(dict(action='lift',Z_mm=str(target+D('.4')),feed_mm_min='60000'))
    recipe.append(dict(action='traverse',X_mm=start['X'],Y_mm=start['Y'],feed_mm_min='60000'))
    recipe.append(dict(action='descend',Z_mm=str(target),feed_mm_min='60000'))
    recipe.append(dict(action='unretract',filament_mm='0.8',feed_mm_min='1800'))
    recipe.append(dict(action='set_donor_feed_acceleration',feed_mm_min=before['F'],acceleration=before['acceleration']['text']))
    recipe.append(dict(action='copy_complete_donor_motion_bytes',commands=donor['commands'],
                       native_role=before['role'],native_width_mm=before['width'],native_height_mm=before['layer_height']))
    recipe.extend([dict(action='retract',filament_mm='0.8',feed_mm_min='1800'),
                   dict(action='set_travel_acceleration',acceleration='M204 S10000'),
                   dict(action='lift',Z_mm=str(target+D('.4')),feed_mm_min='60000'),
                   dict(action='traverse',X_mm=snapshot['XYZ']['X'],Y_mm=snapshot['XYZ']['Y'],feed_mm_min='60000'),
                   dict(action='descend',Z_mm=str(target),feed_mm_min='60000'),
                   dict(action='unretract',filament_mm='0.8',feed_mm_min='1800'),
                   dict(action='restore_feed_acceleration_and_metadata',snapshot=snapshot)])
    return recipe


def plan(anchors, output):
    expected=json.loads(anchors.read_text());g=Path(expected['baseline'])
    if binding(g)['sha256']!=expected['sha256']:raise ValueError('Stale baseline')
    rows={x['before_line_1based']:x for x in expected['rows']}
    donor_by_top={D(d['snapshot_before_first']['logical_TOP']):d for d in expected['donors']}
    state=State();result=[];offset=0;prefix=hashlib.sha256();seen_insertion=False
    with g.open('rb') as f:
        for number,raw in enumerate(f,1):
            line=raw.decode('utf-8')
            if number in rows:
                row=rows[number];target=D(row['target_TOP']);eligibility(state,target)
                if not raw.startswith(b'; CHANGE_LAYER'):raise ValueError('Not exact prior-layer boundary')
                if offset!=row['before_byte_0based'] or prefix.hexdigest()!=row['original_prefix_sha256']:
                    raise ValueError('Stale byte anchor')
                ss=state.snapshot();own=row['snapshot']
                for key in ['XYZ','xyz_mode','e_mode','units','plane','F','tool','conditional_depth']:
                    if ss[key]!=own[key]:raise ValueError('Independent snapshot disagreement: '+key)
                if ss['acceleration']!=own['acceleration']['text']:raise ValueError('Acceleration mismatch')
                donor=donor_by_top[D(row['terminal_TOP'])]
                if donor['snapshot_before_first']['tool']!=state.tool:raise ValueError('Tool mismatch')
                for command in donor['commands']:
                    cmd,q=parameters(command)
                    if cmd!='G1' or set(q)-set('XYEF') or not {'X','Y','E'}<=q.keys() or q['E']<=0:
                        raise ValueError('Donor is not simple complete XY/E stroke')
                result.append(dict(terminal_TOP=row['terminal_TOP'],target_TOP=row['target_TOP'],before_line=number,before_byte=offset,
                                   independently_replayed_snapshot=ss,itinerary=itinerary(ss,donor,target),
                                   nominal_travel_model='Entire rigid head lies at/above installed tip; all prior model TOPs at/below target; lift=.4; deposition/descent tangency0; no measured ooze/warp guarantee'))
                seen_insertion=True
            cmd,_=parameters(line)
            if cmd=='M82':raise ValueError('V1 refuses any M82; no automatic E rebasing')
            state.apply(line);prefix.update(raw);offset+=len(raw)
    if len(result)!=6:raise ValueError('Incomplete fixed six')
    output.mkdir(parents=True,exist_ok=False)
    report=dict(status='JSON_ITINERARY_ONLY_NOT_GCODE_NOT_APPROVAL',baseline=binding(g),anchors=binding(anchors),producer=binding(Path(__file__)),
                fixed_sites=result,assumptions=['Tip is lowest installed rigid head point.','Physical model deposited TOP represented by recorded physical extrusion endpoint, not measured material.','Nonmodel purge stock and all added later/native suffix contacts need separate review.'],
                not_established=['Executable semantic suffix equivalence','Nozzle clearance from nonmodel purge stock','Exact deposited bead shape','Recursive physical bed ancestry','Package loadability','Physical acceptance'],
                print_authorized=False,modified_gcode_written=False)
    (output/'STATE-ITINERARY.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--anchors',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=plan(a.anchors,a.output);print(json.dumps(dict(status=r['status'],sites=len(r['fixed_sites']))))
