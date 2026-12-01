#!/usr/bin/env python3
"""Render the current collection index as a local review page, never approval."""
import argparse
from pathlib import Path
import hashlib, html, json

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--index',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();index=a.index.resolve();root=index.parents[2]
    d=json.loads(index.read_text());cards=[]
    for item in d['designs']:
        view=item['review_display'];q=Path(view['preview']['path'])
        if not q.is_absolute():q=root/q
        if hashlib.sha256(q.read_bytes()).hexdigest()!=view['preview']['sha256']:
            raise ValueError('Stale preview: '+str(q))
        esc=html.escape
        source_view=''
        extra=view.get('source_preview')
        if extra:
            s=Path(extra['path']);s=s if s.is_absolute() else root/s
            if hashlib.sha256(s.read_bytes()).hexdigest()!=extra['sha256']:
                raise ValueError('Stale source preview: '+str(s))
            source_view='<details><summary>Additional source or construction evidence</summary><a href="'+esc(s.as_uri(),quote=True)+'"><img src="'+esc(s.as_uri(),quote=True)+'" alt="'+esc(extra['caption'],quote=True)+'" loading="lazy"></a><p class="caption">'+esc(extra['caption'])+'</p></details>'
        details=[]
        for key in ['current_candidate','latest_affected_appearance_review','latest_manufacturing_review','latest_historian_review','latest_mechanical_preflight','current_optical_report']:
            entry=item.get(key)
            if isinstance(entry,dict) and entry.get('path'):
                r=Path(entry['path']);r=r if r.is_absolute() else root/r
                if entry.get('sha256') and hashlib.sha256(r.read_bytes()).hexdigest()!=entry['sha256']:
                    raise ValueError('Stale evidence: '+str(r))
                details.append('<li><a href="'+esc(r.as_uri(),quote=True)+'">'+esc(key.replace('_',' '))+'</a></li>')
        complete_item=item['design_id'] in d.get('digital_factory_complete_designs', [])
        files=''
        if complete_item:
            hp=Path(item['handoff']);hp=hp if hp.is_absolute() else root/hp
            if hashlib.sha256(hp.read_bytes()).hexdigest()!=item['handoff_sha256']:
                raise ValueError('Stale digital handoff: '+str(hp))
            handoff=json.loads(hp.read_text());links=[]
            for part,label in [('front_project','Front project'),('back_project','Matching back project')]:
                resource=handoff['artifacts'][part];fp=Path(resource['path'])
                fp=fp if fp.is_absolute() else hp.parent/fp
                if hashlib.sha256(fp.read_bytes()).hexdigest()!=resource['sha256']:
                    raise ValueError('Stale reviewed project: '+str(fp))
                links.append('<li><a href="'+esc(fp.as_uri(),quote=True)+'">'+label+'</a></li>')
            files='<details><summary>Reviewed Bambu Studio files</summary><p>Digital review complete; physical validation and permission to print remain separate.</p><ul>'+''.join(links)+'</ul></details>'
        state=('Digital package complete · physical test pending'
               if complete_item
               else 'Development · digital package incomplete')
        cards.append('<article id="'+esc(item['design_id'],quote=True)+'"><h2>'+esc(view['title'])+'</h2><p class="state">'+esc(state)+'</p><a href="'+esc(q.as_uri(),quote=True)+'"><img src="'+esc(q.as_uri(),quote=True)+'" alt="'+esc(view['preview_label'],quote=True)+'" loading="lazy"></a><p class="caption">'+esc(view['preview_label'])+'</p><p>'+esc(view['gain'])+'</p><p><strong>Remaining:</strong> '+esc(view['remaining'])+'</p>'+files+source_view+'<details><summary>Exact evidence</summary><ul>'+''.join(details)+'</ul></details></article>')
    text='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Frame renewal — current review</title><style>body{font:16px/1.5 system-ui,sans-serif;background:#eeeae2;color:#24231f;margin:0}main{max-width:1350px;margin:auto;padding:32px}h1{font-size:32px;margin:0 0 8px}header{max-width:1000px;margin-bottom:28px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:20px}article{background:#fffdf8;border:1px solid #c9c3b6;border-radius:12px;padding:18px}h2{margin:0;font-size:23px}.state{color:#81511d;margin:4px 0 16px;font-weight:600}img{width:100%;height:300px;object-fit:contain;background:#eae6dd;border-radius:4px}.caption{font-size:13px;color:#57534b}a{color:#205c74}summary{cursor:pointer}footer{margin-top:30px;font-size:14px;color:#57534b}</style><main><header><h1>Eight-frame renewal</h1><p>Current working candidates and the issues still being resolved. No collection frame is fully cleared for a new print. Printing and publication remain on hold.</p><p>The repeatable process has two stages: researched style and sculpture, then fitted frame, matching back, masking, actual mesh previews and native path checks. A successful script, attractive preview or lower flag count does not replace review.</p></header><section class="grid">'''+''.join(cards)+'''</section><footer>Generated from the current collection index. Previews are hash-checked original files; click to inspect at full resolution. Explicit concept images are illustrations; other named previews depict actual triangles. Physical stock, snap forces and print finish still require validation. Index updated: '''+html.escape(d['updated_at'])+'''</footer></main></html>'''
    known={x['design_id'] for x in d['designs']}
    complete=len(known.intersection(d.get('digital_factory_complete_designs',[])))
    text=text.replace('<h1>Eight-frame renewal</h1>', '<h1>Eight-frame renewal</h1><p><strong>'+str(complete)+' of '+str(len(known))+' digital packages complete.</strong> Physical validation and print authorization are separate.</p>',1)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(text)
    print(json.dumps({'page':str(a.output.resolve()),'cards':len(cards),'print_authorized':False},indent=2))

if __name__=='__main__':main()
