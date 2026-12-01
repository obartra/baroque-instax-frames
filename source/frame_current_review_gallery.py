#!/usr/bin/env python3
"""Render the saved current-status record without inferring any approvals."""
from pathlib import Path
import argparse,html,json

def validate_subjects(record):
    """Catch a real prior mix-up between the model and its preview binding."""
    for row in record['designs']:
        if Path(row['front']['path']).suffix.lower() not in {'.npz','.stl','.obj','.ply','.3mf'}:
            raise ValueError('Expected a mesh in front for '+row['design'])
        for key in ['image','section','low_pair','rear','ellipse_overlay']:
            if row.get(key) and Path(row[key]['path']).suffix.lower() not in {'.png','.jpg','.jpeg','.webp'}:
                raise ValueError('Expected an image in '+key+' for '+row['design'])

def render(status, output):
    k=json.loads(Path(status).read_text());out=Path(output)
    if out.exists():raise ValueError('Preserve earlier gallery revisions')
    validate_subjects(k)
    H=html.escape
    text='''<!doctype html><meta charset="utf-8"><title>Current frame architecture review</title><style>body{font:16px/1.5 system-ui;margin:30px auto;padding:0 24px;max-width:1500px;background:#f4f1eb;color:#222}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:24px}article{background:white;padding:22px;border-radius:12px}img{width:100%;height:auto}.note{padding:14px;background:#fff1cc}details,p{overflow-wrap:anywhere}</style><h1>Mat and moulded frame beneath the flowers</h1>'''
    text+='<p>'+str(k['digital_pairs_complete'])+' digital packages · '+str(k['physically_validated_pairs'])+' physically validated pairs.</p>'
    text+='<p class="note">Actual current mesh renders, fitted individually; not equal physical size. No print or publication release.</p><p>'+H(k.get('presentation_summary',k.get('scope','')) )+'</p><div class="grid">'
    links=[('current_underflower_audit','Architectural review'),('current_architecture','Current mat and moulding sections'),('current_sculpture','Current sculpture review'),('current_manufacturing_review','Manufacturing review'),('current_native_packet','Current native capture'),('current_native_mask','Current film-border masking evidence'),('current_historian_review','Historical review and limits'),('latest_source_mask','Source film-mask scope'),('author_handoff','Current mesh facts'),('repair_plan','Current repair decision')]
    for r in k['designs']:
        state='Digital package complete; physical validation pending' if r['digital_package_complete'] else 'Developing; not released'
        p=H(r['image']['path']);text+='<article><h2>'+H(r['title'])+'</h2><p><b>'+state+'</b></p><a href="'+p+'"><img src="'+p+'" alt="Actual '+H(r['title'])+' current mesh"></a><p>'+H(r['finding'])+'</p><p><b>Remaining:</b> '+H(r['remaining'])+'</p>'
        if r.get('section'):
            text+='<details><summary>Sections and scope</summary><img src="'+H(r['section']['path'])+'"><p>'+H(r.get('architecture_scope','Bounded section evidence; physical acceptance separate.'))+'</p></details>'
        for key,label in [('low_pair','Actual low view'),('rear','Actual rear view'),('ellipse_overlay','Registered ellipse guides')]:
            if r.get(key):
                text+='<details><summary>'+label+'</summary><a href="'+H(r[key]['path'])+'"><img src="'+H(r[key]['path'])+'" alt="'+H(r['title'])+' — '+label+'"></a></details>'
        for key,label in links:
            if r.get(key):text+='<p><a href="'+H(r[key]['path'])+'">'+label+'</a></p>'
        text+='</article>'
    out.write_text(text+'</div>')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--status',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();render(a.status,a.output)
