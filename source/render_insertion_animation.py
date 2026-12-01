# SPDX-License-Identifier: MIT
"""Render the renewed exact Segmental pair, not the superseded v0.3.0 model.

Every camera view uses all source triangles. Rearward part translations are
illustrative exploded assembly, not validated insertion or spring simulation.
Rebuild: python3 source/frame_factory_python.py source/render_insertion_animation.py
Outputs default to a caller-supplied RAM directory; publication is separate.
"""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, sys, time
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
# RAM execution during production: source location is supplied explicitly.
if not (ROOT/'source/frame_lightweight_mesh_preview.py').exists():
    ROOT = Path(os.environ.get('FRAME_REPO', '/Users/os/repos/baroque-instax-frames'))
sys.path.insert(0, str(ROOT/'source'))
from frame_lightweight_mesh_preview import Mesh, Sink, renderer, png, sha
from frame_height_material_preview_v2 import Facets, partition
from frame_storage_budget import check_budget
HANDOFF = ROOT/'quality/segmental-native-project-storage-migration-2026-12-01/r01-collected/FACTORY-HANDOFF.json'
COLORS = ROOT/'quality/segmental-current-whole-pair-views-2026-12-01/INTENDED-MATERIAL-CONFIG-v2.json'
REGISTRATION = ROOT/'quality/segmental-N3-independent-manufacturing-2026-11-30/current-pair-qualification/native-mask-N3/CONFIG.json'
FPS, SECONDS, SIZE = 12, 8, 448
BG = np.array([246,244,238])/255
LIMITS = ((-86,-76),(86,96))


def ease(x):
    x=float(np.clip(x,0,1)); return x*x*(3-2*x)


def pose(t):
    if t<.8: angle=15.
    elif t<2.2: angle=15+115*ease((t-.8)/1.4)
    elif t<6: angle=130.
    elif t<7.5: angle=130-115*ease((t-6)/1.5)
    else: angle=15.
    if t<2.2: back=0.
    elif t<3.1: back=-55*ease((t-2.2)/.9)
    elif t<5.2: back=-55.
    elif t<6: back=-55*(1-ease((t-5.2)/.8))
    else: back=0.
    if t<3.1: film=0.
    elif t<3.8: film=-24*ease((t-3.1)/.7)
    elif t<4.4: film=-24.
    elif t<5.2: film=-24*(1-ease((t-4.4)/.8))
    else: film=0.
    return round(angle,6), round(back,6), round(film,6)


class Moved:
    def __init__(self, mesh, dz):
        self.triangles=mesh.triangles+np.array([0,0,dz])
        self.face_normals=mesh.face_normals
        self.triangles_center=mesh.triangles_center+np.array([0,0,dz])


def film_box(data, dz, texture, sheet_center, image_center):
    """Analytic solid-box ray intersection, depth tested in the same camera."""
    rgb=data['rgb'].copy(); depth=data['depth']; h,w=depth.shape
    lo,hi=data['lo'],data['hi']; T=data['camera']
    sx=lo[0]+(np.arange(w)+.5)*(hi[0]-lo[0])/w
    sy=lo[1]+(np.arange(h)+.5)*(hi[1]-lo[1])/h
    xx,yy=np.meshgrid(sx,sy)
    origin=xx[:,:,None]*T[:,0]+yy[:,:,None]*T[:,1]
    eye=T[:,2]
    low=np.array([sheet_center[0]-27,sheet_center[1]-43,-1.2+dz])
    high=low+[54,86,1.2]
    near=np.full((h,w),np.inf); far=np.full((h,w),-np.inf)
    valid=np.ones((h,w),bool)
    for axis in range(3):
        if abs(eye[axis])<1e-12:
            valid &= (origin[:,:,axis]>=low[axis])&(origin[:,:,axis]<=high[axis])
        else:
            a=(low[axis]-origin[:,:,axis])/eye[axis]
            b=(high[axis]-origin[:,:,axis])/eye[axis]
            near=np.minimum(near,np.maximum(a,b));far=np.maximum(far,np.minimum(a,b))
    visible=valid&(far<=near)&(near>=depth-1e-7)
    hit=origin+near[:,:,None]*eye
    front=visible&np.isclose(hit[:,:,2],high[2],atol=1e-7)
    light=-.36*T[:,0]+.48*T[:,1]+.80*eye; light/=np.linalg.norm(light)
    paper=np.array([.99,.985,.97])
    for axis in range(3):
        for bound,normal in [(low[axis],-1),(high[axis],1)]:
            mask=visible&np.isclose(hit[:,:,axis],bound,atol=1e-7)
            factor=.23+.77*max(0,normal*light[axis])
            rgb[mask]=np.clip(paper*factor+.035,0,1)
    image=front&(np.abs(hit[:,:,0]-image_center[0])<=23)&(np.abs(hit[:,:,1]-image_center[1])<=31)
    iy=np.clip(((image_center[1]+31-hit[:,:,1][image])/62*texture.shape[0]).astype(int),0,texture.shape[0]-1)
    ix=np.clip(((hit[:,:,0][image]-image_center[0]+23)/46*texture.shape[1]).astype(int),0,texture.shape[1]-1)
    factor=.23+.77*max(0,float(light[2]))
    rgb[image]=np.clip(texture[iy,ix]/255*factor+.035,0,1)
    return rgb


def binding(p):
    p=Path(p); return dict(path=str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p),sha256=sha(p))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',required=True)
    ap.add_argument('--probe',action='store_true')
    args=ap.parse_args()
    # The final small output reservation also covers source and records.
    print(json.dumps(check_budget(reserve_bytes=4_000_000)),flush=True)
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=True)
    handoff=json.loads(HANDOFF.read_text());cfg=json.loads(COLORS.read_text());reg=json.loads(REGISTRATION.read_text())
    assembly=Path(handoff['artifacts']['front_mesh']['path'])
    assert sha(assembly)==handoff['artifacts']['front_mesh']['sha256']
    parts=json.loads(assembly.read_text())['parts']
    assert len(parts)==3
    for p,row in zip(parts,cfg['meshes'][:3]):
        assert p['source']['path']==row['path'] and p['source']['sha256']==row['sha256']
        assert np.array_equal(p['source_to_installed_4x4'],np.eye(4))
    assert cfg['meshes'][3]['sha256']==handoff['artifacts']['back_mesh']['sha256']
    sc=np.asarray(reg['sheet_center_xy']);ic=np.asarray(reg['image_center_xy'])
    env,helpers=renderer();env['BG']=BG
    front=[];back=None;sources=[]
    for row in cfg['meshes']:
        assert sha(row['path'])==row['sha256']
        m=Mesh(row['path'])
        sources.append(dict(id=row['id'],**binding(row['path']),faces=len(m.faces),vertices=len(m.vertices),source_to_installed_4x4=np.eye(4).tolist(),bounds_mm=[m.vertices.min(0).tolist(),m.vertices.max(0).tolist()]))
        if 'height_color'in row:
            c=row['height_color'];chunks,details=partition(m.triangles,c['plane_mm'])
            front += [(Facets(chunks[0]),np.array(c['lower_color'])),(Facets(chunks[1]),np.array(c['upper_color']))]
        else:back=(m,np.array(row['color']))
    ff=os.environ.get('FFMPEG') or shutil.which('ffmpeg') or '/opt/homebrew/bin/ffmpeg'
    texture_path=ROOT/'assets/brand/simulated-coastal-photo.png'
    tx=subprocess.check_output([ff,'-v','error','-i',str(texture_path),'-vf','scale=230:310','-f','rawvideo','-pix_fmt','rgb24','-'])
    texture=np.frombuffer(tx,np.uint8).reshape(310,230,3)
    old={p.name:sha(p) for p in (ROOT/'assets/demo').glob('*') if p.is_file()}
    common=[ff,'-y','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{SIZE}x{SIZE}','-r',str(FPS),'-i','-','-an']
    enc=subprocess.Popen(common+['-c:v','libx264','-preset','medium','-crf','23','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'photo-insertion.mp4')],stdin=subprocess.PIPE)
    cache={};shots=[];rows=[];first=None;last=None;t0=time.monotonic()
    for i in range(FPS*SECONDS):
        t=i/FPS;angle,bz,fz=pose(t);key=(angle,bz)
        if key not in cache:
            sink=Sink();items=front+[(Moved(back[0],bz),back[1])]
            data=env['render'](sink,items,elev=90-angle,azim=0,camera_roll=90,limits=LIMITS,width=SIZE,return_buffers=True)
            # Keep only repeat holds; full animation frames are streamed, never cached on disk.
            if key in [(15.,0.),(130.,-55.),(130.,0.)]:cache[key]=data
        else:data=cache[key]
        rgb=film_box(data,fz,texture,sc,ic)
        encoded=np.rint(np.clip(rgb[::-1],0,1)*255).astype(np.uint8)
        enc.stdin.write(encoded.tobytes())
        if first is None:first=encoded.copy();png(out/'photo-insertion-poster.png',rgb)
        last=encoded
        if i in (0,25,38,47,63,78,95):shots.append(rgb.copy())
        rows.append(dict(frame=i,time_seconds=t,yaw_degrees=angle,back_translation_mm=[0,0,bz],film_translation_mm=[0,0,fz]))
        if i%12==0:print(f'Actual triangle frame {i}/{FPS*SECONDS}, elapsed {time.monotonic()-t0:.1f}s',flush=True)
        if args.probe:break
    enc.stdin.close();assert enc.wait()==0
    if args.probe:return
    assert np.array_equal(first,last)
    subprocess.run([ff,'-y','-v','error','-i',str(out/'photo-insertion.mp4'),'-an','-c:v','libvpx-vp9','-crf','32','-b:v','0',str(out/'photo-insertion.webm')],check=True)
    png(out/'contact-sheet.png',np.concatenate(shots,axis=1))
    outputs={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in out.glob('*') if p.suffix in ('.png','.mp4','.webm')}
    assert sum(v['bytes'] for v in outputs.values())<4_000_000
    for row in sources:assert sha(ROOT/row['path'])==row['sha256']
    record=dict(schema='actual-renewed-pair-animation/v1',design='Segmental Arch',revision=handoff['revision'],scope='ILLUSTRATIVE_DIGITALLY_REVIEWED_GEOMETRY_NOT_PHYSICAL_PROOF',handoff=binding(HANDOFF),front_assembly=binding(assembly),material_config=binding(COLORS),film_registration=binding(REGISTRATION),sources=sources,geometry_changes=False,no_simplification=True,front_positive_volumes=3,material=dict(front_gray_from_bed_through_Z_mm=.36,black_above_Z_mm=.36,back='Black',reflectance='Illustrative RGB; not calibrated physical PLA'),film=dict(sheet_mm=[54,86,1.2],working_room_mm=[54.3,86.3,1.2],sheet_center_xy_mm=sc.tolist(),image_mm=[46,62],image_center_xy_mm=ic.tolist(),installed_z_bounds_mm=[-1.2,0],thickness_scope='Full nominal room thickness shown; not measured film thickness'),motion='Camera orbit, rearward separation of actual matching back then film, return of film then back, front orbit. Rigid illustrative exploded assembly; no latch deformation, snap-force or collision-free insertion claim.',fps=FPS,duration_seconds=SECONDS,resolution=[SIZE,SIZE],camera=dict(projection='orthographic',upright_y=True,limits_mm=LIMITS,yaw_degrees=[15,130,15]),frames=rows,poster_matches_first_and_last_unencoded_frames=True,producer=dict(path='source/render_insertion_animation.py',sha256=sha(__file__)),helpers=helpers+[binding(ROOT/'source/frame_lightweight_mesh_preview.py'),binding(ROOT/'source/frame_height_material_preview_v2.py')],image_material=binding(texture_path),replaced_obsolete_v030_assets=old,outputs=outputs,limitations=['Illustrative part separation, not a physical insertion/locking test.','Numerical finite-resolution preview does not validate printability, opacity, fit, snap force or physical acceptance.','No print authorization asserted.'],print_authorized=False)
    (out/'render-record.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(outputs,indent=2),flush=True)

if __name__=='__main__':main()
