"""Quiet technical-fit finish from actual source depth masks, not a CAD change."""
from pathlib import Path
import argparse, gc, json
import numpy as np
from PIL import Image, ImageFilter
import frame_release_gallery as g
p=g.p

def finish(slug,out):
    path=out/(slug+'-bindings.json');binding=json.loads(path.read_text())
    prior=p.sha(path)
    front,rear,r,refs=p.scene(slug)
    df,fr=g.render(front,-90,90)
    dr,rr=g.render(rear+p.film(r),-90,90)
    mask=np.isfinite(df['depth']);closer=mask&(df['depth']>=dr['depth']-1e-8)
    # The complete source silhouette is uniformly subdued, as in the retained
    # original technical drawing. Occlusion still comes from literal depth.
    rgb=np.tile(p.BG,(*mask.shape,1))
    rgb[closer]=np.array([.86,.85,.82])
    bitmap=Image.fromarray(mask.astype('uint8')*255)
    edge=mask & (np.asarray(bitmap.filter(ImageFilter.MinFilter(5)))==0)
    rgb[edge&closer]=np.array([.66,.60,.44])
    foreground=np.isfinite(dr['depth'])&(dr['depth']>df['depth']+1e-8)
    rgb[foreground]=dr['rgb'][foreground]
    image=Image.fromarray(np.rint(np.clip(rgb[::-1],0,1)*255).astype('uint8'))
    overlay=g.technical_fit(image,df,rear,r,slug)
    target=out/(slug+'-fit.png');image.save(target)
    row=next(v for v in binding['views'] if v['view']=='fit')
    row.update(sha256=p.sha(target),technical_overlay=overlay,
        diagram_finish='Uniform actual-front silhouette and literal depth-tested back/photo, original technical palette',
        finish_producer_sha256=p.sha(__file__),previous_binding_sha256=prior,
        front_projection=fr,rear_projection=rr)
    binding['fit_diagram_finish']={'producer':'source/frame_release_fit_diagrams.py',
        'sha256':p.sha(__file__),'no_geometry_changes':True,
        'unchanged_other_view_hashes':{v['view']:v['sha256'] for v in binding['views'] if v['view']!='fit'}}
    path.write_text(json.dumps(binding,indent=2)+'\n')
    print(slug,'technical fit',flush=True)
    del front,rear,df,dr;gc.collect()

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--design');a=ap.parse_args()
    p.check_budget(reserve_bytes=8*1024**2)
    for row in p.F['designs']:
        if not a.design or row['design_id']==a.design:finish(row['design_id'],a.output)
    p.check_budget()
