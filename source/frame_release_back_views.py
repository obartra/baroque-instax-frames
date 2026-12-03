"""Display-only rear views and technical assembly sprites of exact RC2 backs.

The source mesh, pose and geometry are untouched. A separate soft-light runtime
keeps the animation and the original gallery renderer byte-for-byte unchanged.
"""
from pathlib import Path
import argparse, ast, gc, json, math, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import frame_release_presentation as p

def soft_runtime():
    source=p.ROOT/'source/render_floral_utils.py'
    tree=ast.parse(source.read_text())
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='render')
    class Lighting(ast.NodeTransformer):
        def visit_Assign(self,n):
            self.generic_visit(n)
            if len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
                key=n.targets[0].id
                if key=='light':n.value=ast.parse('-.25*u+.35*v+.90*eye',mode='eval').body
                elif key=='diffuse':n.value=ast.parse('.62+.35*np.maximum(0,n@light)',mode='eval').body
            return n
    node=Lighting().visit(node);module=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
    env=dict(p.E);exec(compile(module,'display-only-soft-back','exec'),env)
    return env['render']

SOFT=soft_runtime()

def rear_render(items,width=1000):
    # The 25-degree rear tilt exposes the genuine 2.3 mm sloping bearing edges.
    data=SOFT(p.Sink(),items,-65,90,limits=[[-80,-80],[80,80]],width=width*2,
        perspective_distance=350,relief_shadows=False,return_buffers=True)
    rgb=np.rint(np.clip(data['rgb'][::-1],0,1)*255).astype('uint8')
    mask=Image.fromarray((np.isfinite(data['depth'][::-1])*255).astype('uint8'))
    silhouette=np.asarray(mask)>np.asarray(mask.filter(ImageFilter.MinFilter(5)))
    rgb[silhouette]=[151,160,164]
    image=Image.fromarray(rgb)
    image=image.resize((width,width),Image.Resampling.LANCZOS)
    q=np.concatenate([m.vertices@data['camera'] for m,c in items]);q[:,:2]*=(350/(350-q[:,2]))[:,None]
    assert np.all(q[:,:2]>-79.5) and np.all(q[:,:2]<79.5)
    record=dict(camera_matrix=data['camera'].tolist(),elev=-65,azim=90,roll=0,
        perspective_distance_mm=350,limits_mm=[[-80,-80],[80,80]],
        projected_all_vertex_bounds_mm=[q[:,:2].min(0).tolist(),q[:,:2].max(0).tolist()],
        pixels_per_world_mm_equal=True,whole_object_inside=True,
        scene_role='back component with installed magnets only',
        lighting='Display-only soft key; ambient .62, diffuse .35; actual facet normals retained',
        supersampling=2,outline='Restrained actual visible depth-mask boundary only',
        producer_sha256=p.sha(__file__))
    return image,record

def technical_sprite(items,elev,width=640):
    """Literal visible surfaces and sharp edges, in the assembly diagram palette."""
    n=width*2;azim=90 if elev<0 else -90
    data=SOFT(p.Sink(),items,elev,azim,limits=[[-80,-80],[80,80]],width=n,
        relief_shadows=False,return_buffers=True)
    depth=data['depth'];mask=np.isfinite(depth)
    rgba=np.zeros((n,n,4),np.uint8);rgba[mask]=[250,249,245,255]
    # Metals are identified by their actual visible depth, not a drawn-in disc.
    for mesh,color in items:
        if not np.allclose(color,p.METAL):continue
        metal=SOFT(p.Sink(),[(mesh,color)],elev,azim,limits=[[-80,-80],[80,80]],width=n,
            relief_shadows=False,return_buffers=True)
        both=np.isfinite(metal['depth'])&np.isfinite(depth)
        delta=np.full(depth.shape,np.inf);np.subtract(metal['depth'],depth,out=delta,where=both)
        visible=both&(np.abs(delta)<1e-7)
        rgba[visible]=[153,171,181,255]
    image=Image.fromarray(rgba[::-1],'RGBA');draw=ImageDraw.Draw(image)
    # True sharp mesh edges; reject occluded pieces using the actual z-buffer.
    T=data['camera'];line=(95,115,128,255)
    for mesh,color in items:
        adj=mesh.face_adjacency
        sharp=np.einsum('ij,ij->i',mesh.face_normals[adj[:,0]],mesh.face_normals[adj[:,1]])<math.cos(math.radians(28))
        edges=mesh.face_adjacency_edges[sharp]
        for edge in edges:
            a,b=mesh.vertices[edge]@T
            span=max(2,int(np.linalg.norm(b[:2]-a[:2])/160*n))
            t=np.linspace(0,1,span+1);q=a[None,:]*(1-t[:,None])+b[None,:]*t[:,None]
            xy=(q[:,:2]+80)/160*n;ix=np.clip(xy[:,0].astype(int),0,n-1);iy=np.clip(xy[:,1].astype(int),0,n-1)
            visible=(q[:,2]>=depth[iy,ix]-.035)&np.isfinite(depth[iy,ix])
            for k in np.flatnonzero(visible[:-1]&visible[1:]):
                draw.line([(float(xy[k,0]),float(n-xy[k,1])),(float(xy[k+1,0]),float(n-xy[k+1,1]))],fill=line,width=2)
    # Anti-aliased true silhouette/void boundaries, never a replacement outline.
    silhouette=Image.fromarray((mask[::-1]*255).astype('uint8'))
    border=np.asarray(silhouette)>np.asarray(silhouette.filter(ImageFilter.MinFilter(3)))
    pixels=np.asarray(image).copy();pixels[border]=line
    return Image.fromarray(pixels,'RGBA').resize((width,width),Image.Resampling.LANCZOS)

def gallery(slug,out,promote=False):
    front,rear,r,refs=p.scene(slug);del front
    image,record=rear_render(rear);out.mkdir(parents=True,exist_ok=True)
    target=out/(slug+'-back.png');image.save(target)
    record.update(view='back',path=str(target),sha256=p.sha(target))
    (out/(slug+'-back-display.json')).write_text(json.dumps(dict(design=slug,
        geometry_changes=0,bindings=refs,view=record,
        source_renderer_sha256=p.sha(p.ROOT/'source/render_floral_utils.py')),indent=2)+'\n')
    if promote:
        dest=p.ROOT/'renders/presentation'/(slug+'-back.png');shutil.copy2(target,dest)
        binding=dest.with_name(slug+'-bindings.json');j=json.loads(binding.read_text())
        row=next(v for v in j['views'] if v['view']=='back');old=dict(row)
        record.update(path=str(dest.relative_to(p.ROOT)));row.clear();row.update(record)
        j['back_display_finish']=dict(producer='source/frame_release_back_views.py',
            sha256=p.sha(__file__),previous_back_sha256=old['sha256'],geometry_changes=0)
        binding.write_text(json.dumps(j,indent=2)+'\n')
    print(slug,'soft rear',flush=True);del rear,image;gc.collect()

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--design');ap.add_argument('--promote',action='store_true');args=ap.parse_args()
    p.check_budget(reserve_bytes=20*1024**2)
    for row in p.F['designs']:
        if not args.design or row['design_id']==args.design:gallery(row['design_id'],args.output,args.promote)
    p.check_budget()
