#!/usr/bin/env python3
"""Refresh approved-layout site illustrations using exact current mesh sprites."""
from pathlib import Path
import base64,gc,hashlib,io,json,shutil,types
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import frame_release_presentation as p
import make_assembly_instructions as g
ROOT=p.ROOT;RELEASE=ROOT/'publishing/v0.4.0-rc.2'
OUT=Path('/Volumes/FrameFactoryQualificationRAM/rc2-assembly-refresh')
OUT.mkdir(exist_ok=True)

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def contact():
    frames=json.loads((RELEASE/'site-source/catalog.json').read_text())['frames']
    fontpath=Path('/System/Library/Fonts/Supplemental/Arial.ttf')
    font=ImageFont.truetype(str(fontpath),22)
    for view,name in [('front','Eight-frames-current.png'),('fit','Eight-frames-rear-film-fit.png')]:
        sheet=Image.new('RGB',(2400,1320),'#f6f4ee');draw=ImageDraw.Draw(sheet)
        for i,f in enumerate(frames):
            q=Image.open(ROOT/f['views'][view]).convert('RGB');q.thumbnail((600,600),Image.Resampling.LANCZOS)
            x=i%4*600;y=i//4*660;sheet.paste(q,(x,y));draw.text((x+18,y+614),f['name'],font=font,fill='#31302b')
        sheet.save(ROOT/'renders'/name)


def assembly():
    import frame_release_back_views as back_display
    import re
    # Keep approved accessibility copy as well as the visible original layout.
    saved_descriptions={f.name:re.search(r'<desc>.*?</desc>',f.read_text(),re.S).group(0)
        for f in (ROOT/'docs/assembly').glob('0*.svg')}
    sprites={};bindings=[];bounds={}
    for slug in ['floral-corners','segmental-arch']:
        front,rear,r,refs=p.scene(slug);bindings+=refs
        bounds[slug]=np.array([m.bounds for m,c in front])
        choices=[('empty',front),('photo',front+p.film(r))]
        if slug=='floral-corners':
            plastic=[(m,c)for m,c in rear if not np.allclose(c,p.METAL)]
            choices += [('back-top',plastic),('back-rear',rear)]
        for name,items in choices:
            e=-90 if name=='back-rear' else 90;a=90 if e<0 else -90
            if name.startswith('back-'):
                im=back_display.technical_sprite(items,e,width=640)
            else:
                data=p.render(items,e,a,[[-80,-80],[80,80]],width=640,shadows=e>0)
                rgb=np.rint(np.clip(data['rgb'][::-1],0,1)*255).astype('uint8')
                alpha=np.isfinite(data['depth'][::-1]).astype('uint8')*255
                im=Image.fromarray(np.dstack([rgb,alpha]),'RGBA')
            b=io.BytesIO();im.save(b,'PNG');sprites[(slug,name)]=base64.b64encode(b.getvalue()).decode()
        del front,rear,items,data;gc.collect()
    def picture(slug,name,cx,cy,scale):
        if scale==2.24:scale=1.8  # keep the larger current front within the original plate panel
        size=160*scale
        return f'<image x="{cx-size/2}" y="{cy-size/2}" width="{size}" height="{size}" href="data:image/png;base64,{sprites[(slug,name)]}"/>'
    def front(cx,cy,scale,portrait=False,image=True):
        return picture('segmental-arch' if portrait else 'floral-corners','photo' if image else 'empty',cx,cy,scale)
    def back(cx,cy,scale,rear=False,pegs=False):
        return picture('floral-corners','back-rear' if rear else 'back-top',cx,cy,scale)
    g.front=front;g.back=back
    old_film=g.film
    def film(x,y,scale,portrait=False):
        if not portrait:return old_film(x,y,scale,portrait=False)
        # The retained Segmental seat has its wide caption border above the image.
        return (g.rect(x,y,54*scale,86*scale,'#fff','#70797e',1,2)
                +g.rect(x+2*scale,y+2*scale,50*scale,18*scale,'#fbebce')
                +g.scene_photo(x+4*scale,y+20*scale,46*scale,62*scale))
    g.film=film
    from shapely.geometry import box
    bb=bounds['floral-corners'];lo=bb[:,0].min(0);hi=bb[:,1].max(0)
    g.FRONT=box(*lo[:2],*hi[:2]);g.REPORT={'mat_height_mm':.36}
    original_text=g.text
    words={
      'Snap the empty frame together':'Seat and glue the empty frame',
      'Join the front and back before loading the photo.':'Let the glue cure before loading the photo.',
      'Align all 4 forks; press near each joint.':'3 forks; Acanthus has 2. Press near each joint.',
      'Glue joints if needed; let cure before loading.':'Glue mating faces; keep the photo channel clear.',
      '4 ×':'3 ×',
      'LANDSCAPE · from the left':'LANDSCAPE · from the left',
      'Wide border trails at the left':'Canted loads from right; check its fit view.',
      'Wide border trails below':'Wide border leads above the image',
      'Narrow border first, gently to the firm stop.':'Gently slide to the firm stop.'}
    def text(x,y,label,*args,**kwargs):return original_text(x,y,words.get(label,label),*args,**kwargs)
    g.text=text
    original_panel=g.panel
    g.panel=lambda n,title,subtitle,body,*args,**kw:original_panel(n,words.get(title,title),words.get(subtitle,subtitle),body,*args,**kw)
    old_canvas=g.canvas
    def canvas(name,title,left,right,height=760,description=''):
        description=description.replace('each of the four joints','the positioning joints')
        description=description.replace('Glue the joints if needed and let cure.','Glue the mating faces and let cure.')
        description=description.replace('The wide caption border trails behind.','Segmental keeps its wide border above the image.')
        return old_canvas(name,title,left,right,height,description)
    g.canvas=canvas
    # Reuse the original drawing body verbatim, replacing only current geometry
    # adapters and factual labels. Its original initialization assumes old IDs.
    s=(ROOT/'source/assembly_steps.py').read_text();s=s[s.index('    # 1: two plates'):s.index('    record=dict(')]
    scope={};exec('def draw(g,out):\n    g.OUT=out\n'+s,scope)
    scope['draw'](g,OUT)
    names={'01-print':'01-print-and-magnets-v3.png','02-assemble':'02-snap-and-load-v3.png','03-load-and-display':'03-magnetic-display-v3.png'}
    old=[];new=[]
    for base,alias in names.items():
        for name in [base+'.svg',alias]:
            target=ROOT/'docs/assembly'/name
            old.append({'path':str(target.relative_to(ROOT)),'sha256':sha(target) if target.exists() else None})
            source=OUT/(base+'.svg' if name.endswith('.svg') else base+'.png')
            if name.endswith('.svg') and name in saved_descriptions:
                source.write_text(re.sub(r'<desc>.*?</desc>',lambda m:saved_descriptions[name],source.read_text(),count=1,flags=re.S))
            shutil.copy2(source,target);new.append({'path':str(target.relative_to(ROOT)),'sha256':sha(target),'bytes':target.stat().st_size})
    (RELEASE/'ASSEMBLY-MEDIA-REFRESH.json').write_text(json.dumps({'scope':'Current actual-mesh sprites within approved original three-sheet SVG layout. Geometry unchanged; exploded detail remains schematic.', 'original_layout_source':{'path':'source/assembly_steps.py','sha256':sha(ROOT/'source/assembly_steps.py')},'helper_sha256':sha(Path(__file__)),'back_sprite_display':{'producer':'source/frame_release_back_views.py','sha256':sha(Path(back_display.__file__)),'finish':'Literal visible silhouette, sharp feature edges and installed magnets; technical diagram palette'},'bindings':bindings,'replaced':old,'outputs':new,'label_changes':words,'physical_validation':False},indent=2)+'\n')


def animation():
    out=ROOT/'assets/demo';src=RELEASE/'animation-preview';records=[]
    for name in ['photo-insertion.mp4','photo-insertion.webm','photo-insertion-poster.png']:
        old=out/name;new=src/name;assert new.exists()
        records.append({'path':str(old.relative_to(ROOT)),'previous_sha256':sha(old) if old.exists() else None,'new_sha256':sha(new),'new_bytes':new.stat().st_size})
        shutil.copy2(new,old)
    shutil.copy2(src/'render-record.json',out/'current-render-record.json')
    (RELEASE/'ANIMATION-MEDIA-REPLACEMENT.json').write_text(json.dumps({'scope':'Replace media only; approved pose/easing/crop/FPS/duration preserved. No CAD changes.', 'files':records,'render_record_sha256':sha(out/'current-render-record.json')},indent=2)+'\n')

def brand():
    # Same title, palette, fonts and normalized layout as the original icon,
    # social and listing-cover generators; only their actual model view changes.
    fontroot=Path('/Volumes/FrameFactoryQualificationRAM/site-brand-fonts')
    expected_fonts={'DejaVuSans-Bold.ttf': 'b184b89e3c1075f22f6b71575b6fc20d4972b3cfd3b23322ca6fd596dcaef167', 'DejaVuSans.ttf': '3fdf69cabf06049ea70a00b5919340e2ce1e6d02b0cc3c4b44fb6801bd1e0d22', 'DejaVuSerif.ttf': '107244956e9962b9e96faccdc551825e0ae0898ae13737133e1b921a2fd35ffa'}
    fontroot.mkdir(exist_ok=True)
    for name,digest in expected_fonts.items():
        path=fontroot/name
        if not path.exists():
            from urllib.request import urlopen
            data=urlopen('https://raw.githubusercontent.com/matplotlib/matplotlib/v3.10.7/lib/matplotlib/mpl-data/fonts/ttf/'+name,timeout=20).read()
            assert hashlib.sha256(data).hexdigest()==digest
            path.write_bytes(data)
        assert sha(path)==digest
    def font(size,bold=False,serif=False):
        return ImageFont.truetype(str(fontroot/('DejaVuSerif.ttf' if serif else 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')),round(size))
    poster=Image.open(ROOT/'assets/demo/photo-insertion-poster.png').convert('RGB')
    prior_path=RELEASE/'BRAND-MEDIA-REFRESH.json'
    prior={r['path']:r for r in json.loads(prior_path.read_text())['outputs']} if prior_path.exists() else {}
    bg='#f6f4ee';ink='#292f2c';muted='#62675f';rows=[]
    def save(name,im):
        target=ROOT/name;rows.append({'path':name,'previous_sha256':prior.get(name,{}).get('previous_sha256',sha(target) if target.exists() else None)})
        im.save(target);rows[-1].update(sha256=sha(target),bytes=target.stat().st_size)
    save('assets/brand/project-icon.png',poster.resize((1260,1260),Image.Resampling.LANCZOS))
    social=Image.new('RGB',(1200,630),bg);d=ImageDraw.Draw(social)
    q=poster.copy();q.thumbnail((564,567),Image.Resampling.LANCZOS);social.paste(q,(612+(564-q.width)//2,35+(567-q.height)//2))
    d.text((66,120),'FLORAL INSTAX FRAMES',font=font(16.667),fill='#796039',anchor='ls')
    d.multiline_text((66,245.7),'Instax Mini\nmagnetic frames',font=font(48.611,serif=True),fill=ink,spacing=13)
    d.text((66,472.5),'8 free designs · 3MF',font=font(25),fill=ink,anchor='ls')
    d.text((66,522.9),'Whole film. Three hidden magnets.',font=font(19.444),fill=muted,anchor='ls')
    d.text((66,589),'Actual CAD render · simulated photo · example colors',font=font(13.889),fill=muted,anchor='ls')
    save('assets/brand/social-preview.png',social)
    for name,w,h in [('01-cover.png',1440,1440),('01-cover-landscape.png',1920,1440),('01-cover-portrait.png',1440,1920)]:
        im=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(im)
        size=min(round(w*.84),round(h*.79));q=poster.resize((size,size),Image.Resampling.LANCZOS)
        # Preserve the original figure's image axes and centered presentation.
        im.paste(q,(round(w*.5-q.width/2),round(h*.515-q.height/2)))
        d.text((w*.5,h*.045),'ROCOCO INSTAX MINI FRAMES',font=font(57.5,bold=True),fill=ink,anchor='ms')
        d.text((w*.5,h*.084),'8 designs  ·  Whole photos  ·  Three concealed magnets',font=font(30),fill=muted,anchor='ms')
        d.text((w*.5,h*.958),'CAD render · simulated photo · example colors',font=font(25),fill=muted,anchor='ms')
        save('publishing/media/'+name,im)
    (RELEASE/'BRAND-MEDIA-REFRESH.json').write_text(json.dumps({'scope':'Actual current Segmental poster in the original brand/cover composition. Gold/white presentation; no CAD or print-setting changes.',
       'poster_sha256':sha(ROOT/'assets/demo/photo-insertion-poster.png'),'font_source':'https://github.com/matplotlib/matplotlib/tree/v3.10.7/lib/matplotlib/mpl-data/fonts/ttf',
       'fonts':[{'name':f.name,'sha256':sha(f)}for f in fontroot.glob('*.ttf')],
       'typography':'Original DejaVu Sans / bold / Serif and original title wording; STL claim removed because this release contains editable3MF only.',
       'outputs':rows},indent=2)+'\n')

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['contact','assembly','animation','brand']);a=ap.parse_args()
    globals()[a.action]()
