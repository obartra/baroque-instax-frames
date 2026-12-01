#!/usr/bin/env python3
"""Config-driven bounded actual-triangle film-border screen.

Digital orthographic raster evidence, not measured stock, mechanical pose
validation, native quantization, all-angle concealment or print approval.
Front and back inputs are in their common installed coordinates.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import numpy as np
import trimesh as tm
from critic_mesh_renderer import render
from render_utils import plt, extent

GRAY=np.array([.16,.17,.18])
VIEWS=[['Front',90,-90],['Bottom20',20,-90],['Top20',20,90],
       ['Left20',20,180],['Right20',20,0],['Left35',35,-125],
       ['Bottom15',15,-90],['Right15',15,0],['Left15',15,180],['Top15',15,90]]
POSES=[[x,y,z] for x,y in [(0,0),(-.15,-.15),(-.15,.15),(.15,-.15),(.15,.15)]
       for z in [0,-.15]]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def mesh(base,item):
    p=Path(item['path']);p=p if p.is_absolute() else base/p
    if sha(p)!=item['sha256']:raise ValueError(f'Stale mesh: {p}')
    a=np.load(p)
    return tm.Trimesh(a['vertices'],a['faces'],process=False)
def stock(k,thickness,pose,epsilon=0):
    x,y,z=pose;center=np.asarray(k['sheet_center_xy'])+[x,y]
    floor=k['floor_z']+z+epsilon
    sm=tm.creation.box([*k['sheet_xy_mm'],thickness])
    sm.apply_translation([*center,floor+thickness/2])
    c=np.asarray(k['image_center_xy'])+[x,y];w,h=np.asarray(k['image_xy_mm'])/2
    q=floor+thickness+1e-5
    im=tm.Trimesh([[c[0]-w,c[1]-h,q],[c[0]+w,c[1]-h,q],
                   [c[0]+w,c[1]+h,q],[c[0]-w,c[1]+h,q]],[[0,1,2],[0,2,3]],process=False)
    return sm,im
def validate(k):
    def finite(v):return type(v) in (int,float) and math.isfinite(v)
    room=k['room_mm']
    if len(room)!=3 or sorted(room[:2])!=[54.3,86.3] or room[2]!=1.2:
        raise ValueError('Do not shrink the working room; portrait may rotate XY.')
    if sorted(k['sheet_xy_mm'])!=[54,86] or sorted(k['image_xy_mm'])!=[46,62]:
        raise ValueError('Declare the complete sheet and image, not only a visible crop.')
    if k['image_xy_mm'] != ([62,46] if k['sheet_xy_mm']==[86,54] else [46,62]):
        raise ValueError('The image and sheet must share the same portrait/landscape pose.')
    for key in ['sheet_center_xy','image_center_xy','thickness_probes_mm']:
        if not all(type(v) in (int,float) and math.isfinite(v) for v in k[key]):
            raise ValueError(f'Nonfinite or invalid {key}')
    if not k['thickness_probes_mm'] or any(t<=0 or t>room[2] for t in k['thickness_probes_mm']):
        raise ValueError('Declare positive stock probes that fit the unchanged room.')
    if not finite(k['floor_z']):raise ValueError('Use a finite installed sheet floor.')
    if not k['views'] or any(len(v)!=3 or not isinstance(v[0],str)
            or not finite(v[1]) or not 0<v[1]<=90 or not finite(v[2]) for v in k['views']):
        raise ValueError('Declare nonempty named finite front/oblique views above the bed.')
    if not k['poses']:raise ValueError('Declare nonempty physically bounded poses.')
    if any(not finite(e) or e<=0 or e>=room[2] for e in k['epsilon_floor_controls_mm']):
        raise ValueError('Use finite positive sub-room floor-epsilon controls.')
    delta=np.asarray(k['image_center_xy'])-np.asarray(k['sheet_center_xy'])
    if any(abs(v)+i/2>s/2 for v,i,s in zip(delta,k['image_xy_mm'],k['sheet_xy_mm'])):
        raise ValueError('The printed image must lie inside the complete physical sheet.')
    if not all(e in k['epsilon_floor_controls_mm'] for e in (.001,.01)):
        raise ValueError('Retain both positive floor-epsilon controls; coplanar concealment is ambiguous.')
    for x,y,z in k['poses']:
        if not all(type(v) in (float,int) and math.isfinite(v) for v in (x,y,z)) or z>0:
            raise ValueError('Invalid pose; back and sheet move rearward together.')
        if any(abs(v)+(s/2)>r/2+1e-8 for v,s,r in zip((x,y),k['sheet_xy_mm'],room)):
            raise ValueError('Sheet XY pose exceeds its working room.')
    if type(k['width_px']) is not int or not 100<=k['width_px']<=4000:
        raise ValueError('Declare raster width in100..4000px; inspect convergence separately.')
def screen(config,output):
    k=json.loads(config.read_text());validate(k)
    F=mesh(config.parent,k['front']);B=mesh(config.parent,k['back'])
    output.mkdir(parents=True,exist_ok=False)
    contract={**k,'config_sha256':sha(config),'script_sha256':sha(__file__),
              'renderer_sha256':sha(Path(__file__).with_name('critic_mesh_renderer.py')),
              'render_utils_sha256':sha(Path(__file__).with_name('render_utils.py')),
              'scope':__doc__,'physical_stock_measured':False,'print_authorized':False}
    save(output/'PRETRIAL.json',contract)
    fig,ax=plt.subplots();rows=[];controls=[];worst=None
    def depth(items,e,a,limits):
        ax.clear()
        return render(ax,items,e,a,limits=limits,width=k['width_px'],return_buffers=True)
    for name,e,a in k['views']:
        # Include stock poses in limits: an exposed sheet must never be cropped
        # out merely because it extends beyond the enclosure's projection.
        bounds=[(F,GRAY),(B,GRAY)]+[(stock(k,t,p)[0],GRAY)
            for t in k['thickness_probes_mm'] for p in k['poses']]
        lo,hi=extent(bounds,e,a);limits=(lo-1,hi+1)
        fd=depth([(F,GRAY)],e,a,limits)['depth'];backs={}
        for z in sorted({p[2] for p in k['poses']}|{0}):
            b=B.copy();b.apply_translation([0,0,z]);backs[z]=depth([(b,GRAY)],e,a,limits)['depth']
        def evaluate(t,p,eps=0,control=False):
            nonlocal worst
            sm,im=stock(k,t,p,eps)
            sd=depth([(sm,np.array([.98]*3))],e,a,limits)
            imd=depth([(im,np.array([.3,.5,.6]))],e,a,limits)['depth']
            white=np.isfinite(sd['depth'])&(sd['depth']>np.maximum(np.maximum(fd,backs[p[2]]),imd)+1e-6)
            row={'view':name,'elevation':e,'azimuth':a,'thickness_mm':t,
                 'sheet_dx_dy_mm':p[:2],'back_and_sheet_dz_mm':p[2],
                 'visible_white_pixels':int(white.sum()),
                 'projected_white_mm2':float(white.sum()*np.prod(limits[1]-limits[0])/white.size)}
            if control:row['epsilon_floor_control_mm']=eps
            else:
                if worst is None or row['visible_white_pixels']>worst['row']['visible_white_pixels']:
                    worst={'row':row,'limits':limits,'white':white,'depth':sd['depth'],'camera':sd['camera']}
            return row
        for t in k['thickness_probes_mm']:
            for pose in k['poses']:rows.append(evaluate(t,pose))
        for eps in k['epsilon_floor_controls_mm']:controls.append(evaluate(.0001,[0,0,0],eps,True))
        # Deliberately remove enclosure: this must expose real 3D white stock.
        sm,im=stock(k,k['thickness_probes_mm'][0],[0,0,0])
        sd=depth([(sm,np.array([.98]*3))],e,a,limits)['depth'];imd=depth([(im,np.array([.3,.5,.6]))],e,a,limits)['depth']
        controls.append({'view':name,'control':'enclosure_removed_expected_exposure',
            'visible_white_pixels':int((np.isfinite(sd)&(sd>imd+1e-6)).sum())})
        print(name,len(rows),'cases',flush=True)
    plt.close(fig)
    summary=[{'thickness_mm':t,'cases':len(q:=[r for r in rows if r['thickness_mm']==t]),
              'cases_visible':sum(r['visible_white_pixels']>0 for r in q),
              'worst_case':max(q,key=lambda r:r['visible_white_pixels'])} for t in k['thickness_probes_mm']]
    positive=all(r['visible_white_pixels']>0 for r in controls if r.get('control'))
    passed=positive and all(r['visible_white_pixels']==0 for r in rows)
    report={'decision':'PASS_BOUNDED_DIGITAL_MASKING_ONLY' if passed else 'REVISE_OR_INSUFFICIENT_EVIDENCE',
            'contract':contract,'summary':summary,'rows':rows,'controls':controls,
            'exposure_controls_detected':positive,'worst_case':worst['row'],
            'not_established':['physical stock thickness','actual retention play','assembly collision/motion',
                               'native floor/wall quantization','all-angle/all-thickness guarantee','independent approval'],
            'print_authorized':False}
    save(output/'REPORT.json',report)
    np.savez_compressed(output/'WORST-CASE.npz',white=worst['white'],sheet_depth=worst['depth'],
        camera=worst['camera'],lo=worst['limits'][0],hi=worst['limits'][1])
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=screen(a.config,a.output);print(json.dumps(r['summary'],indent=2))
    raise SystemExit(0 if r['decision']=='PASS_BOUNDED_DIGITAL_MASKING_ONLY' else 2)
