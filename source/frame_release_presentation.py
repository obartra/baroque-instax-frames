"""Render the frozen eight fronts and repaired backs without changing their CAD.

Reuses the approved rasterizer, camera motion, easing, crop and encoder settings.
Only model geometry and its measured film registration replace the old scene.
"""
from pathlib import Path
from zipfile import ZipFile
import argparse, ast, gc, json, math, os, shutil, subprocess
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import trimesh as tm
import manifold3d as mf
from frame_lightweight_mesh_preview import Sink, sha
from frame_height_material_preview_v2 import Facets, partition
from frame_native_source_readback import mesh_arrays, transform
from frame_storage_budget import check_budget

ROOT=Path(__file__).resolve().parents[1]
RELEASE=ROOT/'publishing/v0.4.0-rc.2'
GOLD=np.array([.76,.55,.23]); WHITE=np.array([.96,.95,.92])
BG=np.array([.965,.956,.934]); METAL=np.array([.61,.65,.68])
H=json.loads((ROOT/'deliverables/slide-in-back-repair-2026-12-02/BACK-REPAIR-HANDOFF.json').read_text())
F=json.loads((ROOT/'quality/existing-eight-back-repair-2026-12-02/EXISTING-EIGHT-FRONTS-FREEZE.json').read_text())

def runtime():
    env=dict(np=np,tm=tm,math=math,Image=Image,ROOT=ROOT,Path=Path,BG=BG,METAL=METAL)
    for file,names in [('render_utils.py',{'camera','cylinder'}),('render_floral_utils.py',{'render'})]:
        tree=ast.parse((ROOT/'source'/file).read_text())
        exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),file,'exec'),env)
    tree=ast.parse((ROOT/'source/render_insertion_animation.py').read_text())
    names={'FPS','SECONDS','SIZE','FRONT_ANGLE','REAR_ANGLE'}
    nodes=[n for n in tree.body if (isinstance(n,ast.FunctionDef) and n.name in {'ease','pose','crop'}) or (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in names for t in n.targets))]
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'approved-motion','exec'),env)
    return env

E=runtime()

def facets(t):
    # The original relief-lighting sampler also uses these mesh attributes.
    m=Facets(t);m.vertices=m.triangles.reshape(-1,3)
    m.faces=np.arange(len(m.vertices),dtype=np.int32).reshape(-1,3)
    m.bounds=np.array([m.vertices.min(0),m.vertices.max(0)])
    return m

def source(ref):
    p=Path(ref['path']);assert sha(p)==ref['sha256'],p
    with np.load(p,allow_pickle=False) as n:return n['vertices'].copy(),n['faces'].copy()

def registration(slug):
    p=RELEASE/'PHOTO-REGISTRATION.json'
    if not p.exists():raise ValueError('Need bound current PHOTO-REGISTRATION.json before rendering')
    data=json.loads(p.read_text());rows=data.get('designs',data.get('frames',data.get('rows',data)))
    r=rows[slug] if isinstance(rows,dict) else next(d for d in rows if d.get('design_id',d.get('id'))==slug)
    r=dict(r);r['sheet_mm']=r['sheet_xy_mm'];r['image_mm']=r['image_xy_mm']
    audit=json.loads((ROOT/'quality/current-eight-photo-entry-audit-2026-12-01/REPORT.json').read_text())
    r['magnet_centers_xy_mm']=next(d for d in audit['designs'] if d['design_id']==slug)['magnet_centers_mm']
    return r

def scene(slug):
    freeze=next(d for d in F['designs'] if d['design_id']==slug)
    handoff=next(d for d in H['designs'] if d['design_id']==slug)
    items=[];bindings=[]
    sources=[]
    if slug=='segmental-arch':
        ref=handoff['front']['project'];p=Path(ref['path']);assert sha(p)==ref['sha256']
        with ZipFile(p) as z:
            root=ET.fromstring(z.read('3D/3dmodel.model'));payload=z.read('3D/Objects/object_1.model')
            for c in root.findall('.//{*}component'):
                v,f=mesh_arrays(payload,c.attrib['objectid']);t=transform(c.attrib.get('transform'))
                sources.append((v@t[:3,:3].T+t[:3,3],f))
        bindings.append(ref)
    else:
        for part in freeze['front_positive_inputs']:
            sources.append(source(part['source']));bindings.append(part['source'])
    for v,f in sources:
        ts=v[f];parts,_=partition(ts,.36001)
        for t,c in zip(parts,[WHITE,GOLD]):
            if len(t):items.append((facets(t),c))
    del sources,parts,ts,v,f;gc.collect()
    rear=[];neg=[]
    for part in handoff['parts']:
        v,f=source(part['source']);v+=np.array(handoff['source_to_installed_translation_mm']);m=mf.Manifold(mf.Mesh64(np.ascontiguousarray(v),np.asarray(f,np.uint64)))
        assert m.status()==mf.Error.NoError
        (neg if part['role']=='negative_part' else rear).append(m);bindings.append(part['source'])
    cut=mf.Manifold.batch_boolean(neg,mf.OpType.Add) if neg else None
    rearitems=[]
    for m in rear:
        if cut is not None:m=m-cut
        assert m.status()==mf.Error.NoError and not m.is_empty()
        a=m.to_mesh64();rearitems.append((tm.Trimesh(np.asarray(a.vert_properties)[:,:3],a.tri_verts,process=False),WHITE))
    r=registration(slug)
    for x,y in r['magnet_centers_xy_mm']:
        rearitems.append((E['cylinder'](3,3,[x,y,-2.1+handoff['source_to_installed_translation_mm'][2]]),METAL))
    return items,rearitems,r,bindings

def film(r):
    sc=np.asarray(r['sheet_center_xy_mm']);ic=np.asarray(r['image_center_xy_mm']);wh=np.asarray(r['sheet_mm'])[:2];iw=np.asarray(r['image_mm'])
    def box(ext,center):
        m=tm.creation.box(ext);m.apply_translation(center);return m
    floor=r['evaluated_photo_floor_installed_z_mm'];top=r['evaluated_photo_top_installed_z_mm']
    items=[(box([*wh,top-floor],[*sc,(floor+top)/2]),np.array([.99,.985,.97])),(box([*iw,.002],[*ic,top+.001]),np.array([.46,.65,.76]))]
    # The approved illustrated landscape scene, mapped to the actual image box.
    xy=np.array([[-.5,-.5],[-.5,-.15],[-.25,.25],[0,-.15],[.2,.1],[.5,-.35],[.5,-.5]])*iw+ic
    from shapely.geometry import Polygon
    m=tm.creation.extrude_polygon(Polygon(xy),.002,engine='earcut');m.apply_translation([0,0,top+.004]);items.append((m,np.array([.24,.43,.36])))
    items.append((E['cylinder'](3.5,.002,[*(ic+iw*[.25,.28]),top+.008]),np.array([.93,.77,.46])))
    return items

def render(items,elev,azim,limits,width=1000,roll=0,shadows=True):
    sink=Sink();return E['render'](sink,items,elev,azim,limits=limits,width=width,camera_roll=roll,relief_shadows=shadows,return_buffers=True)

def save(path,data):
    Image.fromarray(np.rint(np.clip(data['rgb'][::-1],0,1)*255).astype('uint8')).save(path)

def gallery(slug,out):
    front,rear,r,bindings=scene(slug);allitems=front+rear+film(r);out.mkdir(parents=True,exist_ok=True)
    views=[]
    for name,e,a,lim,roll in [('front',90,-90,[[-80,-80],[80,80]],0),('angle',30,0,[[-48,-82],[48,82]],90),('back',-90,90,[[-80,-80],[80,80]],0),('fit',-90,90,[[-80,-80],[80,80]],0)]:
        data=render(allitems,e,a,lim,width=1000,roll=roll,shadows=e>0)
        p=out/(slug+'-'+name+'.png');save(p,data)
        if name=='fit':
            im=Image.open(p);draw=ImageDraw.Draw(im);W,HH=im.size;T=data['camera'];lo=data['lo'];hi=data['hi']
            def pix(xy):
                q=np.array([*xy,-.04])@T
                return ((q[0]-lo[0])/(hi[0]-lo[0])*W,(hi[1]-q[1])/(hi[1]-lo[1])*HH)
            sc=np.array(r['sheet_center_xy_mm']);wh=np.array(r['sheet_mm'])[:2];corners=[sc+wh*np.array(k)/2 for k in [(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]]
            draw.line([pix(k) for k in corners],fill='#b94f3c',width=2)
            axis=0 if hand_side(slug) in ['left','right'] else 1;sign={'left':-1,'right':1,'bottom':-1,'top':1}[hand_side(slug)]
            tip=sc.copy();tip[axis]+=sign*(wh[axis]/2+2);tail=tip.copy();tail[axis]+=sign*13
            a=np.array(pix(tail));b=np.array(pix(tip));draw.line([tuple(a),tuple(b)],fill='#b94f3c',width=3);v=(a-b)/np.linalg.norm(a-b);n=np.array([-v[1],v[0]]);draw.polygon([tuple(b),tuple(b+v*10+n*4),tuple(b+v*10-n*4)],fill='#b94f3c');im.save(p)
        views.append({'view':name,'path':str(p),'sha256':sha(p),'camera':data['camera'].tolist()});print(slug,name,flush=True)
    (out/(slug+'-bindings.json')).write_text(json.dumps({'design':slug,'bindings':bindings,'registration':r,'views':views,'display_only':True,'geometry_changes':0},indent=2)+'\n')

def hand_side(slug):return next(d for d in H['designs'] if d['design_id']==slug)['entry_side']

def compose(data,angle,r,texture,offset=0):
    # Same original orthographic moving-box compositor, parameterized by the
    # measured current film/image datums instead of hardcoding the old seat.
    depth=data['depth'];lo=data['lo'];hi=data['hi'];height,width=depth.shape
    xx=lo[0]+(np.arange(width)+.5)*(hi[0]-lo[0])/width;yy=lo[1]+(np.arange(height)+.5)*(hi[1]-lo[1])/height
    U,Y=np.meshgrid(xx,yy);theta=math.radians(angle);sn=math.sin(theta);cs=math.cos(theta)
    ox=U*cs;oz=-U*sn;ss=math.copysign(max(abs(sn),1e-10),sn);cc=math.copysign(max(abs(cs),1e-10),cs)
    sc=np.array(r['sheet_center_xy_mm']);wh=np.array(r['sheet_mm'])[:2];ic=np.array(r['image_center_xy_mm']);iw=np.array(r['image_mm']);zlo=r['evaluated_photo_floor_installed_z_mm']+3.6;zhi=r['evaluated_photo_top_installed_z_mm']+3.6
    tx1=(sc[0]-wh[0]/2-ox)/ss;tx2=(sc[0]+wh[0]/2-ox)/ss;tz1=(zlo-oz)/cc;tz2=(zhi-oz)/cc
    near=np.minimum(np.maximum(tx1,tx2),np.maximum(tz1,tz2));far=np.maximum(np.minimum(tx1,tx2),np.minimum(tz1,tz2));local_y=Y-offset
    visible=(far<=near)&(local_y>=sc[1]-wh[1]/2)&(local_y<=sc[1]+wh[1]/2)&(near>=depth-1e-6)
    X=ox+near*sn;Z=oz+near*cs;front=np.isclose(Z,zhi,atol=1e-6)&visible;back=np.isclose(Z,zlo,atol=1e-6)&visible;side=visible&~front&~back
    eye=data['camera'][:,2];u=data['camera'][:,0];v=data['camera'][:,1];light=-.36*u+.48*v+.80*eye;light/=np.linalg.norm(light)
    paper=np.array([.99,.985,.97]);rgb=data['rgb'].copy();ff=.23+.77*max(0,float(light[2]))
    for mask,factor in [(front,ff),(back,.23+.77*max(0,float(-light[2]))),(side,.23+.77*max(0,float(light[0]*math.copysign(1,sn))))]:rgb[mask]=np.clip(paper*factor+.035,0,1)
    image=front&(np.abs(X-ic[0])<=iw[0]/2)&(np.abs(local_y-ic[1])<=iw[1]/2)
    rr=np.clip(((ic[1]+iw[1]/2-local_y[image])/iw[1]*texture.shape[0]).astype(int),0,texture.shape[0]-1);cols=np.clip(((X[image]-ic[0]+iw[0]/2)/iw[0]*texture.shape[1]).astype(int),0,texture.shape[1]-1)
    rgb[image]=np.clip(texture[rr,cols]/255*ff+.035,0,1)
    return Image.fromarray(np.rint(np.flipud(rgb)*255).astype('uint8'))

def animation(out,poster_only=False):
    front,rear,r,bindings=scene('segmental-arch');out.mkdir(parents=True,exist_ok=True)
    assert hand_side('segmental-arch')=='bottom', 'Do not borrow bottom-entry motion for another physical opening'
    # Presentation finish, independent of the manufacturing height/color split:
    # gold on the carved front, white on rear-facing surfaces and the carrier.
    # A coated reverse is a camera-independent face material, not a new plate,
    # geometry cover, or recoloring tied to the current camera view.
    coated=[]
    for m,c in front:
        reverse=m.face_normals[:,2]<-1e-6
        for keep,color in [(reverse,WHITE),(~reverse,c)]:
            if keep.any():coated.append((facets(m.triangles[keep]),color))
    front=coated

    # Same display-only common +3.6mm translation as the approved animation.
    items=[]
    for m,c in front+rear:
        if isinstance(m,Facets):t=m.triangles.copy();t[:,:,2]+=3.6;items.append((facets(t),c))
        else:q=m.copy();q.apply_translation([0,0,3.6]);items.append((q,c))
    del front,rear;gc.collect()
    texture=np.asarray(Image.open(ROOT/'assets/brand/simulated-coastal-photo.png').convert('RGB'))
    ffmpeg=shutil.which('ffmpeg');jobs=[];size=E['SIZE'];fps=E['FPS'];seconds=E['SECONDS']
    if not poster_only:
        base=[ffmpeg,'-y','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{size}x{size}','-r',str(fps),'-i','-','-an']
        for ext,codec in [('mp4',['-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart']),('webm',['-c:v','libvpx-vp9','-crf','28','-b:v','0','-pix_fmt','yuv420p'])]:jobs.append(subprocess.Popen(base+codec+[str(out/('photo-insertion.'+ext))],stdin=subprocess.PIPE))
    last_angle=None;first=None;shots=[];count=1 if poster_only else round(fps*seconds)
    try:
        for i in range(count):
            t=i/fps;angle,offset,_=E['pose'](t)
            if angle!=last_angle:data=render(items,90-angle,0,[[-140,-190],[140,110]],width=1200,roll=90,shadows=True);last_angle=angle
            frame=E['crop'](compose(data,angle,r,texture,offset),t);a=np.asarray(frame)
            if first is None:first=a.copy();frame.save(out/'photo-insertion-poster.png')
            if i in {0,90,120,150,162,180,195,210,222,235,255,270,285,300,375,479}:shots.append((i,frame.copy()))
            if i==count-1 and not poster_only:assert np.array_equal(first,a),'Animation endpoints differ'
            for job in jobs:job.stdin.write(a.tobytes())
            if i%30==0:print('animation',i,'/',count,flush=True)
    finally:
        for job in jobs:job.stdin.close()
        codes=[job.wait()for job in jobs]
    assert not any(codes)
    if shots:
        contact=Image.new('RGB',(size*4,size*4),tuple((BG*255).astype(int)))
        for n,(i,im)in enumerate(shots):contact.paste(im,((n%4)*size,(n//4)*size))
        contact.save(out/'animation-review.webp',quality=90)
    (out/'render-record.json').write_text(json.dumps({'bindings':bindings,'registration':r,'original_motion_source_sha256':sha(ROOT/'source/render_insertion_animation.py'),'fps':fps,'seconds':seconds,'size':size,'frame_count':count,'original_pose_easing_crop_unchanged':True,'reverse_finish':'White rear-facing front facets and white carrier, gold front; illustrative finish independent of actual print layer assignments','film_source_z_bounds_mm':[r['evaluated_photo_floor_installed_z_mm'],r['evaluated_photo_top_installed_z_mm']],'entry_side':'bottom','withdrawal_vector_mm':[0,-105,0],'insertion_vector_mm':[0,105,0],'physical_fit_demonstration':False,'geometry_changes':0,'outputs':[{'path':p.name,'sha256':sha(p),'bytes':p.stat().st_size}for p in out.iterdir()if p.suffix in {'.png','.mp4','.webm','.webp'}]},indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['gallery','animation','poster']);p.add_argument('--design');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    check_budget(reserve_bytes=20*1024**2)
    if a.mode=='gallery':
        for row in F['designs']:
            if not a.design or row['design_id']==a.design:gallery(row['design_id'],a.output)
    else:animation(a.output,a.mode=='poster')
    check_budget()
