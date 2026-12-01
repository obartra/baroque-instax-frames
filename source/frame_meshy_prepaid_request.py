#!/usr/bin/env python3
"""Selected-concept/layout/request identity gate; no network, spend or approval.

This applies AFTER a concept exists, before a Meshy master/repair request.
It binds approximate layout/reviewer/quote declarations, not actual service
behavior, authentic research, measured fit, or pixel-to-mm calibration.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from frame_factory import canonical, load
from frame_style_prompts import validate_stage1

SOURCE = Path(__file__).resolve().parent


def binding(path):
    p=Path(path).resolve();h=hashlib.sha256()
    with p.open('rb')as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return {'path':str(p),'sha256':h.hexdigest()}


def number(x):return type(x)in(int,float)and math.isfinite(x)


def validate_request(path):
    """Return a bound pre-paid identity record or raise ValueError, no mutation.

    frame-meshy-prepaid-request/v1 binds recipe, selected_concept, prompt_inputs,
    approximate layout_witness, current review, payload, and observed quote.
    Review subjects bind style brief/concept/layout/payload/quote, not request
    file itself (avoids circular hashes). Payload has explicit consumed inputs;
    image-only routes require actual_text_prompt:null, regardless of drafts.
    """
    path=Path(path).resolve();r=load(path);files=[]
    def check(rec,base):
        if not isinstance(rec,dict)or not {'path','sha256'}<=rec.keys():raise ValueError('Explicit file binding required')
        p=Path(rec['path']);p=p if p.is_absolute()else base/p
        actual=binding(p)
        if actual['sha256']!=rec['sha256']:raise ValueError('Stale input: '+str(p))
        files.append(actual);return actual
    def payload(value,base):
        required={'design_id','stage','operation','model','route','settings','images','models','actual_text_prompt'}
        if not isinstance(value,dict)or set(value)!=required:raise ValueError('Explicit exact consumed-payload fields required')
        v=dict(value)
        for key in ('design_id','operation','model'):
            if not isinstance(v[key],str)or not v[key].strip():raise ValueError('Missing payload '+key)
        if v['stage']not in ('master','repair')or not isinstance(v['settings'],dict):raise ValueError('Selected master/repair stage and settings required')
        # NaN/Infinity are not stable request subjects.
        json.dumps(v['settings'],allow_nan=False)
        for key in ('images','models'):
            if not isinstance(v[key],list):raise ValueError('Explicit consumed '+key+' required')
            if any(not isinstance(x,dict)or set(x)!={'path','sha256'}for x in v[key]):raise ValueError('Consumed inputs must be exact file bindings, not extra view claims')
            v[key]=[check(x,base)for x in v[key]]
            if len({x['sha256']for x in v[key]})!=len(v[key]):raise ValueError('Duplicate input cannot claim extra '+key)
        route=v['route'];text=v['actual_text_prompt']
        if route=='single-image-only':
            if len(v['images'])!=1 or text is not None:raise ValueError('Single-image-only consumes exactly1 image and null text')
        elif route=='multi-image-only':
            if len(v['images'])<2 or text is not None:raise ValueError('Multi-image-only needs2+ distinct images and null text')
        elif route=='images-and-text':
            if not v['images']or not isinstance(text,str)or not text.strip():raise ValueError('Text route requires exact nonempty consumed text and images')
        elif route=='model-only':
            if v['images']or text is not None:raise ValueError('Model-only route consumes no images or text')
        else:raise ValueError('Unknown consumed-input route')
        if 'multi_view'in v['settings']:
            multi=v['settings']['multi_view']
            if type(multi)is not bool or multi!=(len(v['images'])>1):raise ValueError('Consumed image count differs from actual multi_view setting')
        if v['stage']=='master'and (not v['images']or v['models']):raise ValueError('Master stage uses reviewed concept images, no model input')
        if v['stage']=='repair'and len(v['models'])!=1:raise ValueError('Repair requires exactly1 selected model input')
        return v
    if r.get('schema')!='frame-meshy-prepaid-request/v1':raise ValueError('Unknown pre-paid request schema')
    if r.get('print_authorized')is not False or r.get('publication_authorized')is not False:raise ValueError('Request cannot authorize dispatch')
    author=r.get('request_preparer_id')
    if not isinstance(author,str)or not author.strip():raise ValueError('Request preparer identity required')
    recipe=check(r['recipe'],path.parent);k=load(recipe['path']);brief=validate_stage1(k['stage1'],Path(recipe['path']).parent)
    if brief['master_method']!='meshy':raise ValueError('Direct CAD has no Meshy paid request')
    concept=check(r['selected_concept'],path.parent)
    concepts=[check(x,Path(recipe['path']).parent)for x in k['stage1'].get('concept_images',[])]
    if concept not in concepts:raise ValueError('Selected concept is not in frozen brief')
    p=payload(r['payload'],path.parent)
    if p['design_id']!=k['design_id']:raise ValueError('Request design differs from brief')
    if p['stage']=='master':
        if concept not in p['images']:raise ValueError('Selected concept not actually consumed')
        if r.get('selected_master')is not None:raise ValueError('New master cannot silently use a selected model')
    elif check(r['selected_master'],path.parent)!=p['models'][0]:raise ValueError('Repair model differs from selected master')
    prompt=check(r['prompt_inputs'],path.parent);pi=load(prompt['path'])
    if pi.get('recipe_sha256')!=recipe['sha256']or pi.get('features')!=brief['features']or pi.get('claim')!=brief['claim']or pi.get('master_method')!='meshy':raise ValueError('Draft prompt contract is stale/wrong brief')
    check({'path':str(SOURCE/'frame_style_prompts.py'),'sha256':pi['compiler_sha256']},path.parent)
    check({'path':str(SOURCE/'frame_factory.py'),'sha256':pi['factory_helper_sha256']},path.parent)
    master_brief=check(pi['master_brief'],Path(prompt['path']).parent)
    if p['actual_text_prompt']is None:
        if r.get('consumed_text')is not None:raise ValueError('Image-only/null-text route cannot claim draft text consumed')
    else:
        consumed=check(r['consumed_text'],path.parent)
        if consumed!=master_brief or Path(consumed['path']).read_text()!=p['actual_text_prompt']:raise ValueError('Consumed text differs from exact bound geometry brief')
    wb=check(r['layout_witness'],path.parent);w=load(wb['path'])
    if w.get('schema')!='frame-concept-layout-witness/v1'or w.get('basis')!='APPROXIMATE_CONCEPT_LAYOUT_NOT_MEASURED_FIT'or w.get('pixels_establish_mm')is not False:raise ValueError('Layout witness must explicitly remain approximate')
    if check(w['selected_concept'],Path(wb['path']).parent)!=concept:raise ValueError('Layout witness belongs to wrong concept')
    for key in ('units_and_scale_assumption','ornament_overlap_disclosure'):
        if not isinstance(w.get(key),str)or not w[key].strip():raise ValueError('Approximate layout disclosure missing '+key)
    check(w['overlay_image'],Path(wb['path']).parent)
    lc=check(w['layout_config'],Path(wb['path']).parent);lr=check(w['layout_report'],Path(wb['path']).parent)
    lcdata=load(lc['path']);layout=load(lr['path'])
    arch=Path(lcdata['architecture']);arch=arch if arch.is_absolute()else Path(lc['path']).parent/arch
    architecture=binding(arch);files.append(architecture)
    if layout.get('config_sha256')!=lc['sha256']or layout.get('architecture_sha256')!=architecture['sha256']:raise ValueError('Layout report differs from actual config/architecture')
    if layout.get('decision')!='PASS_2D_LAYOUT_ONLY'or layout.get('layout',{}).get('frontal_layout_pass')is not True:raise ValueError('Resolve approximate2D layout before selected-master request')
    fraction=layout.get('nominal_aperture_image_fraction');mat=layout.get('layout',{}).get('nominal_normal_border_mm')
    if not number(fraction)or not 0<=fraction<=1 or not number(mat)or mat<=0 or not isinstance(layout.get('aperture_wkt'),str)or not layout['aperture_wkt'].strip():raise ValueError('Finite aperture/mat/crop witness required')
    # No fixed70% rule; current reviewer assesses the actual declared tradeoff.
    qb=check(r['quote'],path.parent);quote=load(qb['path'])
    if quote.get('schema')!='frame-meshy-observed-quote/v1'or type(quote.get('credits'))is not int or quote['credits']<0:raise ValueError('Actual nonnegative integer quote required')
    observed=payload(quote['observed_payload'],Path(qb['path']).parent)
    if observed!=p:raise ValueError('Observed quote payload differs from planned consumed request')
    if quote.get('payload_sha256')!=canonical(p):raise ValueError('Quote payload subject mismatch')
    check(quote['observation'],Path(qb['path']).parent)
    subjects=dict(style_brief=canonical(k['stage1']),concept=concept['sha256'],layout=wb['sha256'],payload=canonical(p),quote=qb['sha256'])
    rb=check(r['review'],path.parent);review=load(rb['path'])
    reviewer=review.get('reviewer_id')
    if not isinstance(reviewer,str)or not reviewer.strip()or reviewer.strip()==author.strip():raise ValueError('Current reviewer identity distinct from preparer required')
    if review.get('criterion')!='selected_concept_layout_and_paid_request'or review.get('decision')!='PASS'or review.get('blockers')!=[]or review.get('subjects')!=subjects or review.get('design_id')!=p['design_id']:raise ValueError('Missing/wrong-subject current concept/layout/request review')
    if not isinstance(review.get('observations'),list)or not review['observations']or not all(isinstance(x,dict)and all(isinstance(x.get(key),str)and x[key].strip()for key in ['observation','comparison','reasoning'])for x in review['observations']):raise ValueError('Located current review observations required')
    if not isinstance(review.get('counterexample_search'),str)or not review['counterexample_search'].strip():raise ValueError('Current review countercase required')
    for x in review.get('evidence',[]):check(x,Path(rb['path']).parent)
    if not review.get('evidence'):raise ValueError('Review evidence required')
    return dict(status='PREPAID_REQUEST_IDENTITY_COMPLETE_NOT_SERVICE_OR_FIT_APPROVAL',request=binding(path),design_id=p['design_id'],stage=p['stage'],operation=p['operation'],payload=p,subjects=subjects,
     quoted_credits=quote['credits'],nominal_image_fraction_estimate=fraction,nominal_mat_estimate_mm=mat,verified_files=list({(x['path'],x['sha256']):x for x in files}.values()),
     limits=['Approximate concept layout only, no pixel-to-mm truth or measured master/pair fit','Exact declared input/quote/review identities only; not service execution/consumption authentication','No extra budget, repair, retry, print or publication authorization'],print_authorized=False,publication_authorized=False)


def validate_consumed(request, receipt):
    """Compare an actual reported receipt to frozen planned inputs; no history edit.

    A verified overcharge is reported, never hidden/rejected as if no charge
    happened. Budget settlement retains its existing independent history path.
    """
    result=validate_request(request);receipt=Path(receipt).resolve();r=load(receipt)
    if r.get('schema')!='frame-meshy-consumed-receipt/v1'or r.get('request_sha256')!=result['request']['sha256']:raise ValueError('Consumed receipt belongs to wrong request')
    if not isinstance(r.get('task_id'),str)or not r['task_id'].strip():raise ValueError('Actual task/action identity required')
    # Resolve only file spellings; all payload fields and ordered input lists
    # must match. No normalization of model/settings/text/view claims.
    p=dict(r['consumed_payload'])
    for key in ('images','models'):
        values=[]
        for x in p[key]:
            if not isinstance(x,dict)or set(x)!={'path','sha256'}:raise ValueError('Extra consumed view claims are not file bindings')
            path=Path(x['path']);path=path if path.is_absolute()else receipt.parent/path
            actual=binding(path)
            if actual['sha256']!=x['sha256']:raise ValueError('Stale consumed input')
            values.append(actual)
        p[key]=values
    if p!=result['payload']:raise ValueError('Actual reported consumed payload differs from reserved request')
    charged=r.get('charged_credits')
    if type(charged)is not int or charged<0:raise ValueError('Actual verified nonnegative charge required')
    return dict(status='CONSUMED_INPUT_IDENTITIES_MATCH_REPORTED_RECEIPT',request=result['request'],receipt=binding(receipt),task_id=r['task_id'],charged_credits=charged,quoted_credits=result['quoted_credits'],quote_exceeded=charged>result['quoted_credits'],
     limits='Reported input identity only; no independent service authentication. Overcharge remains actual history and must be reconciled through existing settlement.',print_authorized=False,publication_authorized=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--request',type=Path,required=True);p.add_argument('--consumed-receipt',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    try:
        if a.output.exists():raise ValueError('Preserve earlier report')
        result=validate_consumed(a.request,a.consumed_receipt)if a.consumed_receipt else validate_request(a.request)
        a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'report':binding(a.output)}))
    except (ValueError,KeyError,OSError)as e:p.exit(2,str(e)+'\n')
