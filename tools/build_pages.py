#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build GitHub Pages directly from the README and current catalog.

No separately maintained copy of the catalog or guide. Only used images are
packaged; models/source/docs link to this repository. Original images are kept
unchanged; WebP derivatives preserve the canvas color in the site's surrounds.
"""
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit
from html import escape
from html.parser import HTMLParser
from xml.etree import ElementTree as ET
import argparse
import hashlib
import json
import re
import shutil
import markdown
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist'
REPO = 'https://github.com/obartra/baroque-instax-frames'
URL = 'https://obartra.github.io/baroque-instax-frames/'
SEO_TITLE = 'Instax Mini Magnetic Frames — Experimental Editable 3MF Collection'
DESCRIPTION = 'Eight renewed floral Instax Mini frame pairs in editable 3MF. Experimental digital review v0.4.0-rc.1; physical fit and print quality remain unvalidated.'


def json_script(value):
    return json.dumps(value, ensure_ascii=False).replace('<', '\\u003c')


def frame_url(frame):
    return URL + 'frames/' + frame['slug'] + '/'


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    images = {}
    frames = json.loads((ROOT / 'catalog/current.json').read_text())['frames']
    frame_images = {path for frame in frames for path in frame['views'].values()}
    notes = json.loads((ROOT / 'website/frame-notes.json').read_text())
    assert set(notes) == {f['slug'] for f in frames}, 'Missing design-page copy'
    for slug, note in notes.items():
        choices=note['related']
        slugs={choice['slug'] for choice in choices}
        assert len(choices)==len(slugs)==3 and slug not in slugs and slugs<=set(notes), 'Invalid related frame choices'
        assert all(choice['reason'].strip() for choice in choices), 'Missing comparison context'

    def asset(path):
        if path in images:
            return images[path]
        original = (ROOT / path).resolve()
        if not original.is_relative_to(ROOT) or not original.is_file():
            raise ValueError('Missing or unsafe image: ' + path)
        digest = hashlib.sha256(original.read_bytes()).hexdigest()[:12]
        target = Path('media') / Path(path).with_name(Path(path).stem + '-' + digest + '.webp')
        (OUT / target).parent.mkdir(parents=True, exist_ok=True)
        with Image.open(original) as im:
            im = im.convert('RGB')
            canvas = '#%02x%02x%02x' % im.getpixel((0, 0))
            im.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
            # Lossless export keeps the exact flat background color.
            im.save(OUT / target, 'WEBP', lossless=True, method=4)
            info = dict(url=target.as_posix(), width=im.width, height=im.height, canvas=canvas)
            variants = []
            for width in (320, 480, 640, 960):
                if width >= im.width:
                    continue
                small = im.resize((width, round(im.height * width / im.width)), Image.Resampling.LANCZOS)
                variant = target.with_stem(target.stem + f'-{width}w')
                small.save(OUT / variant, 'WEBP', lossless=True, method=4)
                variants.append((variant.as_posix(), width))
            variants.append((info['url'], info['width']))
            info['variants'] = variants
        images[path] = info
        return info

    def rewrite_link(match):
        tag, attrs = match.group(1), match.group(2).rstrip().removesuffix('/').rstrip()
        key = 'src' if tag == 'img' else 'href'
        found = re.search(rf'\b{key}="([^"]+)"', attrs)
        if not found:
            return match.group(0)
        path = found.group(1)
        if urlsplit(path).scheme or path.startswith('#'):
            return match.group(0)
        if path.lower().endswith(('.png', '.jpg', '.jpeg')):
            info = asset(path)
            target = info['url']
            attrs += f' data-canvas="{info["canvas"]}"'
            srcset = ', '.join(f'{url} {width}w' for url, width in info['variants'])
            if tag == 'a':
                attrs += f' data-srcset="{srcset}"'
            if tag == 'img':
                attrs = re.sub(r'\swidth="[^"]*"', '', attrs)
                attrs += f' width="{info["width"]}" height="{info["height"]}" loading="lazy" decoding="async" style="--canvas:{info["canvas"]}"'
                sizes = ('(max-width: 700px) calc(44vw - 9px), (max-width: 1000px) calc(30.667vw - 18.667px), (max-width: 1320px) calc(23vw - 21px), 283px'
                         if path in frame_images else '(max-width: 700px) 88vw, (max-width: 1320px) 92vw, 1215px')
                attrs += f' srcset="{srcset}" sizes="{sizes}"'
                if path.endswith('project-icon.png'):
                    attrs = attrs.replace('loading="lazy"', 'fetchpriority="high"')
        elif path.endswith(('.3mf', '-stl.zip')):
            target = REPO.replace('github.com', 'raw.githubusercontent.com') + '/main/' + quote(path)
            attrs += ' class="download-link"'
        else:
            kind = 'tree' if (ROOT / path.split('#', 1)[0]).is_dir() else 'blob'
            target = REPO + '/' + kind + '/main/' + quote(path, safe='/#')
        attrs = attrs[:found.start(1)] + escape(target, quote=True) + attrs[found.end(1):]
        return f'<{tag}{attrs}>'

    def render(text):
        text = text.replace('<details>', '<details markdown="1">')
        html = markdown.markdown(text, extensions=['extra'])
        return re.sub(r'<(a|img)(\s[^>]*?)>', rewrite_link, html)

    source = (ROOT / 'README.md').read_text()
    title = source.splitlines()[0].removeprefix('# ')
    intro = re.search(r'(Eight floral frames.*?)(?:\n\n)', source, re.S).group(1) + '\n\n**v0.4.0-rc.1 · EXPERIMENTAL DIGITAL REVIEW · zero physically validated pairs.**'
    hero = re.search(r'<p align="center">.*?</p>', source, re.S).group(0)
    hero = hero.replace('align="center"', 'class="hero-image"')
    hero = render(hero)
    poster = asset('assets/demo/photo-insertion-poster.png')
    videos = {}
    for name in ['photo-insertion.mp4', 'photo-insertion.webm']:
        original = ROOT / 'assets/demo' / name
        digest = hashlib.sha256(original.read_bytes()).hexdigest()[:12]
        filename = Path(name).stem + '-' + digest + Path(name).suffix
        target = OUT / 'media/assets/demo' / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original, target)
        videos[name] = target.relative_to(OUT).as_posix()
    video = f'''<span class="insertion-scene" role="img" aria-label="Renewed Segmental Arch actual front and matching back with the complete film; illustrative rear assembly, not validated snap or insertion motion."><video id="insertion-demo" class="insertion-video" width="{poster['width']}" height="{poster['height']}" muted playsinline preload="none" poster="{poster['url']}" aria-hidden="true">
      <source data-src="{videos['photo-insertion.webm']}" type="video/webm">
      <source data-src="{videos['photo-insertion.mp4']}" type="video/mp4">
    </video><img class="insertion-poster" src="{poster['url']}" srcset="{poster['url']} {poster['width']}w" sizes="(max-width: 700px) 88vw, 540px" width="{poster['width']}" height="{poster['height']}" alt="" aria-hidden="true" fetchpriority="high"></span>'''
    hero = re.sub(r'<img[^>]*>', lambda _: video, hero, count=1)
    hero = hero.replace('Current Segmental Arch · actual mesh · digital preview', 'Current exact digital pair · animation is not physical validation')
    intro_html = render(intro)
    # The README supplies section headings, text, tables, illustrations, licenses
    # and download/view links. Site-specific content is presentation/navigation.
    start = source.index('<a name="release-status"></a>')
    body = source[start:]
    sections = re.split(r'<a name="([^"]+)"></a>', body)
    content = '<section class="overview" aria-label="All eight frames">' + render(sections[0]) + '</section>'
    for anchor, text in zip(sections[1::2], sections[2::2]):
        html = render(text)
        if anchor == 'print-and-assemble':
            html = html.replace('<p><strong>Printed one?</strong>', '<p class="print-feedback"><strong>Printed one?</strong>')
        if anchor == 'choose-a-frame':
            html = html.replace('<table>', '<table class="frame-catalog">', 1)
            html = html.replace('Click a preview to enlarge; use the view links for other angles.',
                                'Choose a view to compare all eight frames from the same angle. Click any preview to enlarge.')
            for frame in frames:
                name = escape(frame['name'])
                html = html.replace(f'<strong>{name}</strong>',
                                    f'<a class="frame-title" href="frames/{frame["slug"]}/"><strong>{name}</strong></a>', 1)
        content += f'<section id="{escape(anchor)}" class="readme-section">{html}</section>'
    count = len(frames)
    resources = {}
    for name in ['style.css', 'catalog.js']:
        original = ROOT / 'website' / name
        digest = hashlib.sha256(original.read_bytes()).hexdigest()[:12]
        filename = Path(name).stem + '-' + digest + Path(name).suffix
        shutil.copy2(original, OUT / filename)
        resources[name] = filename
    template = (ROOT / 'website/index.template.html').read_text()
    structured = {'@context': 'https://schema.org', '@type': 'CollectionPage',
                  '@id': URL, 'url': URL, 'name': SEO_TITLE, 'description': DESCRIPTION,
                  'image': URL + 'social-preview.png',
                  'primaryImageOfPage': URL + 'social-preview.png',
                  'mainEntity': {'@type': 'ItemList', 'numberOfItems': count,
                                 'itemListElement': [{'@type': 'ListItem', 'position': i,
                                                      'name': frame['name'], 'url': frame_url(frame)}
                                                     for i, frame in enumerate(frames, 1)]}}
    for key, value in {'TITLE': escape(title), 'HEADING': escape(title).replace('Instax Frames', '<br><em>Instax Frames.</em>'), 'HERO': hero, 'INTRO': intro_html, 'CONTENT': content, 'HERO_POSTER': poster['url'],
                       'REPO': REPO, 'URL': URL, 'COUNT': str(count), 'STYLE': resources['style.css'], 'SCRIPT': resources['catalog.js'],
                       'SEO_TITLE': escape(SEO_TITLE), 'DESCRIPTION': escape(DESCRIPTION),
                       'STRUCTURED_DATA': json_script(structured)}.items():
        template = template.replace('{{' + key + '}}', value)
    (OUT / 'index.html').write_text(template)
    icon = asset(next(frame for frame in frames if frame['slug']=='segmental-arch')['views']['front'])
    with Image.open(OUT / icon['url']) as im:
        im.resize((96, 96), Image.Resampling.LANCZOS).save(OUT / 'favicon.png')
    shutil.copy2(OUT / icon['url'], OUT / 'social-preview.webp')
    with Image.open(OUT / icon['url']) as im:
        im.thumbnail((1100, 600), Image.Resampling.LANCZOS)
        canvas = Image.new('RGB', (1200, 630), '#f6f4ee')
        canvas.paste(im, ((1200-im.width)//2, (630-im.height)//2))
        canvas.save(OUT / 'social-preview.png')
    with Image.open(OUT / 'social-preview.png') as im:
        assert im.size == (1200, 630), 'Sharing preview dimensions'
    for frame in frames:
        write_frame_page(frame, notes[frame['slug']], asset, resources)
    (OUT / '.nojekyll').touch()
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {URL}sitemap.xml\n')
    urls = [URL] + [frame_url(frame) for frame in frames]
    page_images = {URL: [URL + asset(next(frame for frame in frames if frame['slug']=='segmental-arch')['views']['front'])['url'], URL + poster['url']]}
    page_images.update({frame_url(frame): [URL + asset(path)['url'] for path in frame['views'].values()] for frame in frames})
    (OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">'
                                   + ''.join(f'<url><loc>{escape(url)}</loc>' + ''.join(f'<image:image><image:loc>{escape(src)}</image:loc></image:image>' for src in page_images[url]) + '</url>' for url in urls) + '</urlset>\n')
    (OUT / 'build-info.json').write_text(json.dumps({'readme_sha256': hashlib.sha256(source.encode()).hexdigest(),
                                                   'catalog_sha256': hashlib.sha256((ROOT/'catalog/current.json').read_bytes()).hexdigest(),
                                                   'frames': count, 'image_count': len(images)}, indent=2) + '\n')
    verify()
    print(f'Built {count} frames from README; {len(images)} optimized images → {OUT}')


def write_frame_page(frame, notes, asset, resources):
    name = frame['name']
    url = frame_url(frame)
    page_title = f'{name} Instax Mini Frame — Experimental Editable 3MF'
    description = f"{name} editable front and matching back: experimental digital review, with physical fit and print quality unvalidated."
    views = {key: asset(path) for key, path in frame['views'].items()}
    image_url = URL + views['front']['url']
    download = frame['download_url']
    structured = {'@context': 'https://schema.org', '@type': 'CreativeWork', '@id': url,
                  'url': url, 'name': name + ' experimental Instax Mini frame',
                  'description': description, 'image': image_url,
                  'license': 'https://creativecommons.org/publicdomain/zero/1.0/',
                  'isPartOf': {'@id': URL}, 'version': 'v0.4.0-rc.1',
                  'encoding': [{'@type': 'MediaObject', 'encodingFormat': 'application/zip', 'contentUrl': download}]}
    def image(key, label):
        info = views[key]
        srcset = ', '.join(f'../../{path} {width}w' for path, width in info['variants'])
        return f'<figure><a href="../../{info["url"]}"><img src="../../{info["url"]}" srcset="{srcset}" sizes="(max-width: 700px) 88vw, 560px" width="{info["width"]}" height="{info["height"]}" alt="{escape(name + ": " + label)}" loading="lazy" decoding="async"></a><figcaption>{escape(label)} · current actual mesh</figcaption></figure>'
    w, h = frame['dimensions_mm'][:2]
    visible = frame['image_visible_percent']
    crop = (f'{visible:.1f}% saved projected image visibility.' if visible is not None else
            '85.8% nominal aperture/image overlap; actual visible image after upper ornament occlusion is unmeasured.')
    times = f"Front {frame['front_minutes']:.0f} min; back {frame['back_minutes']:.0f} min. Native estimates, not physical measurements."
    gallery = ''.join(image(key, label) for key, label in [('front','Front'),('angle','Left oblique'),('right','Right oblique'),('bottom','Bottom edges')])
    related = ''.join(f'<li><a href="../{choice["slug"]}/">{escape(choice["slug"].replace("-", " ").title())}</a> — {escape(choice["reason"])}</li>' for choice in notes['related'])
    handoff = REPO + '/blob/main/' + quote(frame['handoff']['path'])
    document = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(page_title)}</title><meta name="description" content="{escape(description)}"><link rel="canonical" href="{url}">
<link rel="icon" href="../../favicon.png"><link rel="stylesheet" href="../../{resources['style.css']}">
<meta property="og:type" content="website"><meta property="og:title" content="{escape(page_title)}"><meta property="og:description" content="{escape(description)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{image_url}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{escape(page_title)}"><meta name="twitter:description" content="{escape(description)}"><meta name="twitter:image" content="{image_url}">
<script type="application/ld+json">{json_script(structured)}</script></head><body>
<a class="skip-link" href="#main">Skip to content</a><header class="site-header"><a class="wordmark" href="../../">Floral Instax Frames</a><nav><a href="../../#choose-a-frame">Collection</a><a href="{REPO}">GitHub</a></nav></header>
<main id="main" class="frame-detail"><p class="eyebrow">v0.4.0-rc.1 · EXPERIMENTAL DIGITAL REVIEW</p>
<h1>{escape(name)}<br><em>Instax Mini frame</em></h1><p>{escape(notes['intro'])}</p>
<p><strong>Zero physically validated renewed pairs.</strong> Physical fit, snap force, insertion, bridge finish and surface quality remain unvalidated. Digital file and bounded review checks do not grant the formal prototype or physical-publication quality gate.</p>
<p><a class="button primary" href="{download}">Download editable pair ZIP</a></p><p>Two separate editable 3MF projects: front and matching back. Open each as a project, choose your printer and filament, and reslice. Embedded paths are machine-specific review material.</p>
<section class="detail-section"><h2>Size and photo fit</h2><p>{escape(notes['fit'])}</p><p>{w:.1f} × {h:.1f} mm front; {frame['depth_mm']:.1f} mm installed depth. {escape(crop)}</p><p>Whole 86 × 54 mm Instax Mini film; nominal room 86.3 × 54.3 × 1.2 mm. Three Ø6 × 3 mm magnets. {escape(times)}</p></section>
<section class="detail-section"><h2>Current digital views</h2><div class="detail-gallery">{gallery}</div></section>
<section class="detail-section"><h2>Experimental assembly and evidence</h2><p>Use this design's matching back. Inspect each current design’s open channel and registered film orientation; do not infer insertion direction from old diagrams. Review actual starts, bridges, blind socket roofs and split peg slots. Gray runs through the completed base at 0.36 mm, then black at the next layer top 0.44 mm; back black. Do not reuse the older 0.68 mm instructions.</p><p><a href="{REPO}/blob/main/docs/PRINTING.md">Printing and assembly notes</a> · <a href="{handoff}">Exact current handoff</a> · <a href="{REPO}/releases/tag/v0.4.0-rc.1">Experimental release</a></p><p>Revision: {escape(frame['revision'])}. Modern period-inspired design, not an authenticated reproduction. <a href="{REPO}/releases/tag/v0.3.0">v0.3.0 remains the prior stable release</a>; its files and backs are separate.</p></section>
<section class="detail-section"><h2>Compare shapes</h2><ul>{related}</ul><p>Models, renders and documentation: <a href="{REPO}/blob/main/LICENSING.md">CC0 within the documented license scope</a>.</p></section></main><footer><a href="../../">All eight frames</a><small>Instax is a FUJIFILM trademark; independent project.</small></footer></body></html>'''
    target = OUT / 'frames' / frame['slug']
    target.mkdir(parents=True)
    (target / 'index.html').write_text(document)


def verify():
    class Links(HTMLParser):
        def __init__(self):
            super().__init__(); self.targets=[]; self.ids=set(); self.downloads=[]; self.stls=[]; self.canonicals=[]; self.metas={}; self.title=''; self.schema=''; self.in_title=False; self.in_schema=False
        def handle_starttag(self, tag, pairs):
            attrs=dict(pairs)
            assert '/' not in attrs, 'Malformed self-closing image'
            if 'id' in attrs: self.ids.add(attrs['id'])
            for key in ('src', 'href', 'poster', 'data-src'):
                if key in attrs: self.targets.append(attrs[key])
            for key in ('srcset', 'data-srcset'):
                if key in attrs:
                    for candidate in attrs[key].split(','):
                        target, width = candidate.strip().rsplit(' ', 1)
                        assert re.fullmatch(r'[1-9][0-9]*w', width), 'Invalid responsive image width'
                        self.targets.append(target)
            if attrs.get('href','').endswith('.zip') and '/v0.4.0-rc.1/' in attrs['href'] and not attrs['href'].endswith('-Editable-3MF.zip'): self.downloads.append(attrs['href'])
            if attrs.get('href','').endswith('-stl.zip'): self.stls.append(attrs['href'])
            if tag=='link' and attrs.get('rel')=='canonical': self.canonicals.append(attrs['href'])
            if tag=='meta': self.metas[attrs.get('name',attrs.get('property',''))]=attrs.get('content','')
            if tag=='title': self.in_title=True
            if tag=='script' and attrs.get('type')=='application/ld+json': self.in_schema=True
            if tag=='img':
                assert attrs.get('alt') or (attrs.get('aria-hidden')=='true' and attrs.get('alt')==''), 'Image without alt text'
                assert attrs.get('width') and attrs.get('height'), 'Image without layout dimensions'
                assert attrs.get('srcset') and attrs.get('sizes'), 'Image without responsive sources'
        def handle_endtag(self,tag):
            if tag=='title': self.in_title=False
            if tag=='script': self.in_schema=False
        def handle_data(self,data):
            if self.in_title:self.title+=data
            if self.in_schema:self.schema+=data
    doc=Links(); doc.feed((OUT/'index.html').read_text())
    for target in doc.targets:
        if target.startswith('#'):
            assert target[1:] in doc.ids, 'Missing anchor: '+target
        elif not urlsplit(target).scheme:
            local=OUT/target
            if target.endswith('/'):local=local/'index.html'
            assert local.is_file(), 'Missing site asset: '+target
    assert len(doc.downloads)==8, 'Expected eight model downloads'
    assert all('/releases/download/v0.4.0-rc.1/' in p for p in doc.downloads), 'Stale editable pair download'
    assert not doc.stls, 'Legacy STL files presented as current'
    assert '{{' not in (OUT/'index.html').read_text(), 'Unresolved template'
    titles=set(); canonicals=set()
    pages=[OUT/'index.html']+sorted((OUT/'frames').glob('*/index.html'))
    assert len(pages)==9, 'Expected collection and eight design pages'
    for page in pages:
        parsed=Links(); parsed.feed(page.read_text())
        assert parsed.title and parsed.title not in titles, 'Missing/duplicate search title: '+str(page)
        titles.add(parsed.title)
        assert len(parsed.canonicals)==1, 'Canonical URL missing or duplicated'
        canonical=parsed.canonicals[0];canonicals.add(canonical)
        assert parsed.metas.get('description') and parsed.metas.get('og:image') and parsed.metas.get('twitter:card')=='summary_large_image', 'Search/share metadata missing'
        structured=json.loads(parsed.schema)
        assert structured['@id']==canonical, 'Structured data belongs to another page'
        assert 'Instax Mini' in parsed.title, 'Exact film format missing from title'
        if page!=OUT/'index.html':
            assert len(parsed.downloads)==1 and not parsed.stls, 'Editable project pair ZIP missing'
            assert structured['@type']=='CreativeWork' and len(structured['encoding'])==1, 'Design file metadata missing'
        for target in parsed.targets:
            if target.startswith('#'):
                assert target[1:] in parsed.ids, 'Missing design-page anchor: '+target
            elif target.startswith(URL):
                path=target[len(URL):].split('#',1)[0]
                local=OUT/path
                if not path or path.endswith('/'):local=local/'index.html'
                assert local.is_file(), 'Broken internal page/asset: '+target
            elif not urlsplit(target).scheme:
                path=target.split('#',1)[0]
                local=(page.parent/path).resolve()
                if not path or path.endswith('/'):local=local/'index.html'
                assert local.is_relative_to(OUT) and local.is_file(), 'Broken relative page/asset: '+target
    sitemap=ET.fromstring((OUT/'sitemap.xml').read_text())
    urls={node.text for node in sitemap.findall('{*}url/{*}loc')}
    assert urls==canonicals, 'Sitemap differs from canonical page URLs'
    for node in sitemap.findall('{*}url'):
        page_url=node.find('{*}loc').text
        images=node.findall('{http://www.google.com/schemas/sitemap-image/1.1}image/{http://www.google.com/schemas/sitemap-image/1.1}loc')
        assert len(images)==(2 if page_url==URL else 4), 'Missing sitemap views'
        for image in images:
            assert image.text.startswith(URL) and (OUT/image.text[len(URL):]).is_file(), 'Missing sitemap image'
    print('PASS nine unique searchable pages, structured data, sharing metadata, sitemap, internal assets and current downloads')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=OUT, help='Build destination; may point to a RAM scratch volume')
    args = parser.parse_args()
    OUT = args.output.resolve()
    if OUT == ROOT or ROOT.is_relative_to(OUT):
        parser.error('Output must not contain the repository')
    build()
