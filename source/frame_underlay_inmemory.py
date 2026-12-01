#!/usr/bin/env python3
"""Build and audit an in-memory diagnostic insertion; writes reports, NEVER G-code.

Not a slicer, emitter, sender, physical simulation or manufacturing approval.
The source and complete six donors are immutable; original spans are not serialized.
"""
from pathlib import Path
from decimal import Decimal as D
import argparse, copy, hashlib, io, json, math
from frame_underlay_state_plan import State, parameters, eligibility, binding

BEGIN=b'; SOURCE_BOUND_UNDERLAY_BEGIN '
END=b'; SOURCE_BOUND_UNDERLAY_END\n'


def same_exit(a,b):
    fields=['XYZ','xyz_mode','e_mode','units','plane','F','acceleration','tool',
            'retract_debt','conditional_depth','max_model_TOP','object_controls','logical_TOP','role','width','height']
    def equal(k):
        if k=='XYZ':return all(D(a[k][axis])==D(b[k][axis])for axis in 'XYZ')
        if k in ('F','retract_debt','max_model_TOP','logical_TOP','width','height'):
            return D(a[k])==D(b[k])
        return a[k]==b[k]
    return {k:[a[k],b[k]] for k in fields if not equal(k)}


def make_block(row, donor):
    s=row['snapshot'];d=donor['snapshot_before_first'];top=D(row['target_TOP']);hop=top+D('.4')
    def line(x):return (x+'\n').encode('ascii')
    out=[BEGIN+row['terminal_TOP'].encode('ascii')+b' DIAGNOSTIC_NOT_FOR_PRINT\n',
         b'; postprocessed addition; original baseline estimates are stale\n',
         line('G1 E-0.8 F1800'),line('M204 S10000'),line('G1 Z'+str(hop)+' F60000'),
         line('G1 X'+d['XYZ']['X']+' Y'+d['XYZ']['Y']+' F60000'),
         line('G1 Z'+str(top)+' F60000'),line('G1 E0.8 F1800'),
         line(d['acceleration']['text']),line('G1 F'+d['F']),
         line('; FEATURE: Internal solid infill'),line('; LINE_WIDTH: '+d['width']),
         line('; LAYER_HEIGHT: '+d['layer_height'])]
    out.extend(x.encode('ascii') for x in donor['commands'])
    out.extend([line('G1 E-0.8 F1800'),line('M204 S10000'),line('G1 Z'+str(hop)+' F60000'),
                line('G1 X'+s['XYZ']['X']+' Y'+s['XYZ']['Y']+' F60000'),
                line('G1 Z'+str(top)+' F60000'),line('G1 E0.8 F1800'),
                line(s['acceleration']['text']),line('G1 F'+s['F']),
                line('; FEATURE: '+s['role']),line('; LINE_WIDTH: '+s['width']),
                line('; LAYER_HEIGHT: '+s['layer_height']),END])
    return b''.join(out)


def audit_block(state, block, row, donor):
    if block != make_block(row,donor):raise ValueError('FIXED_RECIPE_BYTES differ')
    before=state.snapshot();trial=copy.deepcopy(state);positive=[];extra_e=D(0);service=D(0);service_events=[];min_tip=None
    lower=D(row['target_TOP']);origin=dict(trial.xyz);last_z=trial.xyz['Z'];total_distance=0.;minimum_time=0.
    donor_xy={k:D(donor['snapshot_before_first']['XYZ'][k])for k in 'XY'}
    for raw in block.splitlines(keepends=True):
        line=raw.decode('utf-8');cmd,q=parameters(line)
        if cmd is not None:
            if cmd not in ('G1','M204'):raise ValueError('Unexpected added command')
            if cmd=='M204' and set(q)!={'S'}:raise ValueError('Unexpected acceleration word')
            if cmd=='G1' and set(q)-set('XYZEF'):raise ValueError('Unexpected motion word')
        prior=dict(trial.xyz);trial.apply(line)
        if cmd=='G1':
            if trial.xyz['Z']<lower:raise ValueError('Added motion below target TOP')
            min_tip=trial.xyz['Z'] if min_tip is None else min(min_tip,trial.xyz['Z'])
            moved=any(prior[k]!=trial.xyz[k]for k in 'XYZ')
            if q.get('E',D(0))>0 and moved:
                if raw.decode('ascii') not in donor['commands']:raise ValueError('Unexpected positive moving extrusion')
                if trial.xyz['Z']!=lower:raise ValueError('Donor at wrong physical Z')
                if any(prior[k]!=donor_xy[k]for k in 'XY'):raise ValueError('Donor start geometry differs')
                if trial.feed!=D(donor['snapshot_before_first']['F']) or trial.accel!=donor['snapshot_before_first']['acceleration']['text']:raise ValueError('Donor feed/acceleration differs')
                if trial.width!=D(donor['snapshot_before_first']['width']) or trial.height!=D(donor['snapshot_before_first']['layer_height']):raise ValueError('Donor width/height differs')
                donor_xy={k:trial.xyz[k]for k in 'XY'}
                positive.append(raw.decode('ascii'));extra_e+=q['E']
            elif 'E'in q:
                if moved:raise ValueError('Service extrusion travels')
                service+=q['E'];service_events.append(q['E'])
            dx=float(trial.xyz['X']-prior['X']);dy=float(trial.xyz['Y']-prior['Y']);dz=float(trial.xyz['Z']-prior['Z'])
            distance=math.sqrt(dx*dx+dy*dy+dz*dz);total_distance+=distance
            if distance and trial.feed:minimum_time+=distance/float(trial.feed)*60
            elif 'E'in q and trial.feed:minimum_time+=abs(float(q['E']/trial.feed))*60
            if moved and 'E'not in q:
                if trial.feed!=D(60000) or trial.accel!='M204 S10000':raise ValueError('Travel feed/acceleration differs')
                if prior['Z'] not in (lower,lower+D('.4')) or trial.xyz['Z'] not in (lower,lower+D('.4')):raise ValueError('Unexpected route height')
            if (dx or dy) and 'E'not in q and (prior['Z']!=lower+D('.4') or trial.xyz['Z']!=lower+D('.4')):
                raise ValueError('Unhopped traverse')
    if positive!=donor['commands']:raise ValueError('Incomplete or reordered donor')
    if service!=0:raise ValueError('Unbalanced service E')
    if service_events!=[D('-.8'),D('.8'),D('-.8'),D('.8')]:raise ValueError('Unexpected service E recipe')
    diffs=same_exit(before,trial.snapshot())
    if diffs:raise ValueError('Exit-state difference: '+repr(diffs))
    return dict(exact_donor_commands=len(positive),added_relative_E_mm=str(extra_e),service_net_E_mm=str(service),
                exit_state_differences=diffs,minimum_tip_Z_mm=str(min_tip),nominal_traverse_clearance_mm='.4',
                nominal_descent_and_deposition_clearance_mm='0',motion_distance_mm=total_distance,
                ideal_feed_only_time_lower_bound_s=minimum_time,
                timing_limit='Ignores acceleration, firmware Z/E limits and dwell; not a revised print estimate.')


def build_report(anchors, output):
    k=json.loads(anchors.read_text());source=Path(k['baseline']);raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=k['sha256']:raise ValueError('Stale source')
    if BEGIN in raw or END in raw:raise ValueError('Source marker collision')
    lines=raw.splitlines(keepends=True)
    for donor in k['donors']:
        a=donor['first_line']-1
        if b''.join(lines[a:a+donor['count']])!=b''.join(x.encode('ascii')for x in donor['commands']):
            raise ValueError('Donor bytes differ')
    donors={D(d['snapshot_before_first']['logical_TOP']):d for d in k['donors']}
    byline={r['before_line_1based']:r for r in k['rows']}
    if len(byline)!=6:raise ValueError('Require exactly six unique sites')
    state=State();prefix=hashlib.sha256();offset=0;cursor=0;pieces=[];manifest=[];rows=[];size=0
    for number,line in enumerate(lines,1):
        text=line.decode('utf-8');cmd,_=parameters(text)
        if cmd=='M82':raise ValueError('V1 refuses all M82')
        if number in byline:
            row=byline[number];eligibility(state,D(row['target_TOP']))
            if offset!=row['before_byte_0based'] or prefix.hexdigest()!=row['original_prefix_sha256']:
                raise ValueError('Byte boundary differs')
            if not line.startswith(b'; CHANGE_LAYER'):raise ValueError('Wrong anchor context')
            own=state.snapshot();want=row['snapshot']
            for key in ['XYZ','xyz_mode','e_mode','units','plane','F','tool','conditional_depth']:
                if own[key]!=want[key]:raise ValueError('Anchor snapshot differs:'+key)
            if own['acceleration']!=want['acceleration']['text']:raise ValueError('Anchor acceleration differs')
            donor=donors[D(row['terminal_TOP'])]
            block=make_block(row,donor);audit=audit_block(state,block,row,donor)
            original=raw[cursor:offset];pieces.append(original)
            manifest.append(dict(kind='original',candidate_offset=size,length=len(original),source_offset=cursor,sha256=hashlib.sha256(original).hexdigest()));size+=len(original)
            pieces.append(block);manifest.append(dict(kind='addition',candidate_offset=size,length=len(block),source_offset=None,sha256=hashlib.sha256(block).hexdigest(),terminal_TOP=row['terminal_TOP']));size+=len(block)
            cursor=offset;rows.append(dict(terminal_TOP=row['terminal_TOP'],target_TOP=row['target_TOP'],audit=audit))
        state.apply(text);prefix.update(line);offset+=len(line)
    tail=raw[cursor:];pieces.append(tail);manifest.append(dict(kind='original',candidate_offset=size,length=len(tail),source_offset=cursor,sha256=hashlib.sha256(tail).hexdigest()));size+=len(tail)
    candidate=b''.join(pieces)
    recovered=b''.join(candidate[m['candidate_offset']:m['candidate_offset']+m['length']] for m in manifest if m['kind']=='original')
    if recovered!=raw:raise ValueError('Original recovery failed')
    if sum(r['audit']['exact_donor_commands']for r in rows)!=14:raise ValueError('Wrong donor command count')
    added=sum((D(r['audit']['added_relative_E_mm'])for r in rows),D(0))
    if added!=D('.00894'):raise ValueError('Wrong total extra E')
    # No candidate file is written. This unit does not call an emitter or package tool.
    output.mkdir(parents=True,exist_ok=False)
    result=dict(status='IN_MEMORY_LOCAL_STATE_AND_BYTE_RECOVERY_PASS_NOT_FULL_ADAPTER_APPROVAL',source=binding(source),anchors=binding(anchors),producer=binding(Path(__file__)),state_helper=binding(Path(__file__).with_name('frame_underlay_state_plan.py')),
                original_bytes=len(raw),in_memory_candidate_bytes=len(candidate),candidate_sha256=hashlib.sha256(candidate).hexdigest(),recovered_source_sha256=hashlib.sha256(recovered).hexdigest(),
                added_relative_E_mm=str(added),nominal_added_volume_mm3=float(added)*math.pi*1.75**2/4,sites=rows,span_manifest=manifest,
                pending=['Independent complete original-event replay/suffix and native-arc/delta-collision verification','Nonmodel purge/macro reachability check','Current rounded model independent affected review','Whole-object ordered starts and source/neighbour review','Physical short-stroke, pressure, adhesion and surface fidelity','Separate explicitly enabled emitter and output readback, not implemented here'],
                modified_gcode_written=False,modified_archive_written=False,print_authorized=False,publication_authorized=False)
    (output/'IN-MEMORY-REPORT.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--anchors',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=build_report(a.anchors,a.output);print(json.dumps({k:r[k]for k in ['status','original_bytes','in_memory_candidate_bytes','candidate_sha256','added_relative_E_mm','modified_gcode_written']}))
