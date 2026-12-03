"""Correct display roles/projection/technical linework; never change model geometry.

Uses the frozen RC2 scene and the retained original 220 mm perspective camera.
The insertion animation and its producer remain unchanged.
"""
from pathlib import Path
import argparse, gc, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Polygon
from shapely.ops import unary_union
import frame_release_presentation as p

LIMITS = [[-80, -80], [80, 80]]

def reverse_finish(items):
    result=[]
    for mesh,color in items:
        reverse=mesh.face_normals[:,2] < -1e-6
        for keep,c in [(reverse,p.WHITE),(~reverse,color)]:
            if keep.any(): result.append((p.facets(mesh.triangles[keep]),c))
    return result

def render(items,elev,azim,*,roll=0,perspective=None,width=1000):
    # The original 220 mm pinhole exaggerates the near rail naturally. The
    # current, larger carving needs a wider common square than the front.
    limits=[[-95,-95],[95,95]] if perspective==220 else LIMITS
    data=p.E['render'](p.Sink(),items,elev,azim,limits=limits,width=width,
        camera_roll=roll,perspective_distance=perspective,
        relief_shadows=elev>0,return_buffers=True)
    # Inspect all submitted vertices, including backfaces, against the camera.
    q=np.concatenate([m.vertices@data['camera'] for m,c in items])
    if perspective is not None:
        assert np.all(perspective-q[:,2]>0)
        q[:,:2]*=(perspective/(perspective-q[:,2]))[:,None]
    lo=np.asarray(data['lo']);hi=np.asarray(data['hi'])
    assert np.all(q[:,:2]>lo+.5) and np.all(q[:,:2]<hi-.5), ('Whole-view crop',q[:,:2].min(0),q[:,:2].max(0))
    return data,{'camera_matrix':data['camera'].tolist(),'elev':elev,'azim':azim,
        'roll':roll,'perspective_distance_mm':perspective,'limits_mm':limits,
        'projected_all_vertex_bounds_mm':[q[:,:2].min(0).tolist(),q[:,:2].max(0).tolist()],
        'pixels_per_world_mm_equal':True,'whole_object_inside':True}

def technical_fit(image,data,rear,r,slug):
    draw=ImageDraw.Draw(image);W,H=image.size
    def pix(xy):
        v=np.array([*xy,0.])@data['camera']
        return ((v[0]+80)/160*W,(80-v[1])/160*H)
    # Literal underside boundary rings of the actual Boolean-resolved back.
    polygons=[]
    for m,c in rear:
        if np.allclose(c,p.METAL):continue
        bottom=m.bounds[0,2]
        triangles=m.triangles[(m.face_normals[:,2]<-.99)&(m.triangles[:,:,2].max(1)<bottom+.01)]
        polygons.extend(Polygon(t[:,:2]) for t in triangles)
    if polygons:
        shape=unary_union(polygons)
        for poly in (list(shape.geoms) if hasattr(shape,'geoms') else [shape]):
            if not isinstance(poly,Polygon):continue
            for ring in [poly.exterior,*poly.interiors]:
                draw.line([pix(v) for v in ring.coords],fill='#687c89',width=4,joint='curve')
    sc=np.asarray(r['sheet_center_xy_mm']);wh=np.asarray(r['sheet_mm'])[:2]
    corners=[pix(sc+wh*np.array(k)/2) for k in [(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]]
    for a,b in zip(corners,corners[1:]):
        a=np.array(a);b=np.array(b);length=np.linalg.norm(b-a)
        for s in np.arange(0,length,17):
            draw.line([tuple(a+(b-a)*s/length),tuple(a+(b-a)*min(s+10,length)/length)],fill='#ae4937',width=5)
    for x,y in r['magnet_centers_xy_mm']:
        cx,cy=pix([x,y]);rr=3/160*W
        draw.ellipse([cx-rr,cy-rr,cx+rr,cy+rr],outline='#355d76',width=4)
    side=p.hand_side(slug);axis=0 if side in ['left','right'] else 1
    sign={'left':-1,'right':1,'bottom':-1,'top':1}[side]
    tip=sc.copy();tip[axis]+=sign*(wh[axis]/2+2)
    tail=tip.copy();tail[axis]+=sign*18
    a=np.array(pix(tail));b=np.array(pix(tip));v=(a-b)/np.linalg.norm(a-b);n=np.array([-v[1],v[0]])
    draw.line([tuple(a),tuple(b)],fill='#ae4937',width=6)
    draw.polygon([tuple(b),tuple(b+v*20+n*9),tuple(b+v*20-n*9)],fill='#ae4937')
    return {'carrier_edges':'Literal coplanar underside boundary, resolved actual back',
        'film_outline':'54 x 86 mm registered whole film; dashed red overlay',
        'entry_side_front_view':side,'overlay_is_not_printed':True}

def gallery(slug,out,trial=False):
    front,rear,r,bindings=p.scene(slug)
    assembly=front+rear+p.film(r)
    pale=reverse_finish(front)+rear+p.film(r)
    out.mkdir(parents=True,exist_ok=True);rows=[]
    specs=[('front',assembly,90,-90,0,None),
        ('angle',assembly,30,0,90,220),
        ('back',rear,-90,90,0,None),
        ('fit',pale,-90,90,0,None),
        ('overview',assembly,65,0,90,400)]
    for name,items,e,a,roll,distance in specs:
        data,record=render(items,e,a,roll=roll,perspective=distance)
        target=out/(slug+'-'+name+'.png');p.save(target,data)
        if name=='fit':
            im=Image.open(target);record['technical_overlay']=technical_fit(im,data,rear,r,slug);im.save(target)
        record.update(view=name,path=str(target),sha256=p.sha(target),scene_role='back component with installed magnets only' if name=='back' else 'actual assembled pair and registered photo')
        rows.append(record);print(slug,name,flush=True)
    (out/(slug+'-bindings.json')).write_text(json.dumps({'design':slug,'bindings':bindings,
        'registration':r,'views':[v for v in rows if v['view']!='overview'],
        'auxiliary_views':[v for v in rows if v['view']=='overview'],
        'display_only':True,'geometry_changes':0,
        'animation_changed':False,'producer_sha256':p.sha(__file__),
        'original_scene_producer_sha256':p.sha(Path(p.__file__))},indent=2)+'\n')
    del front,rear,assembly,pale;gc.collect()

def contact(out,render_dir):
    catalog=json.loads((p.ROOT/'catalog/current.json').read_text())['frames']
    font='/System/Library/Fonts/Supplemental/Arial.ttf'
    for view,name in [('overview','Eight-frames-current.png'),('fit','Eight-frames-rear-film-fit.png')]:
        sheet=Image.new('RGB',(2400,1470),'#f6f4ee');d=ImageDraw.Draw(sheet)
        heading='EIGHT FLORAL INSTAX MINI FRAMES' if view=='overview' else 'HOW THE WHOLE PHOTO FITS · REAR VIEWS'
        d.text((1200,30),heading,anchor='mt',font=ImageFont.truetype(font,38),fill='#302c28')
        for i,f in enumerate(catalog):
            im=Image.open(render_dir/(f['slug']+'-'+view+'.png'));im.thumbnail((570,570),Image.Resampling.LANCZOS)
            x=i%4*600;y=90+i//4*640
            sheet.paste(im,(x+(600-im.width)//2,y))
            d.text((x+300,y+555),f['name'],anchor='mt',font=ImageFont.truetype(font,27),fill='#31302b')
        footer='Actual assembled meshes · shared camera and scale · example colors' if view=='overview' else 'Dashed red = whole uncut photo · Blue edges = rear carrier and magnets · Red arrows = insertion direction'
        d.text((1200,1400),footer,anchor='mt',font=ImageFont.truetype(font,25),fill='#4d4943')
        sheet.save(out/name)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);a.add_argument('--design');a.add_argument('--contact',action='store_true');args=a.parse_args()
    p.check_budget(reserve_bytes=32*1024**2)
    if args.contact:contact(args.output,args.output)
    else:
        for row in p.F['designs']:
            if not args.design or args.design==row['design_id']:gallery(row['design_id'],args.output)
    p.check_budget()
