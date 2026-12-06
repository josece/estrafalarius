#!/usr/bin/env python3
"""Convert estrafalarius WordPress DB dump to Hugo content (Markdown + front matter)."""
import sys, os, re, json, html, shutil, urllib.parse, datetime
from collections import defaultdict, Counter
from pathlib import Path
TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from load import rows, meta_map
from mojibake import fix_mojibake
from bs4 import BeautifulSoup, NavigableString, Comment
from markdownify import MarkdownConverter

# One-time migration script. Defaults assume this repo is the Hugo site.
# Set ESTRAFALARIUS_MIGRA_ROOT / HUGO_DIR / WP_SITE_FILES if you re-run it
# against a local WordPress dump (not included here).
BASE = os.environ.get('ESTRAFALARIUS_MIGRA_ROOT', str(REPO))
HUGO = os.environ.get('HUGO_DIR', str(REPO))
SITE_FILES = os.environ.get('WP_SITE_FILES', os.path.join(BASE, 'backup', 'site'))
TZ = datetime.timezone(datetime.timedelta(hours=-5))  # WP gmt_offset = -5
stats = Counter()
notes = defaultdict(list)

def fx(s):
    return fix_mojibake(s or '')[0]

def rfc(dt_local):
    if not dt_local or dt_local.startswith('0000'):
        return None
    d = datetime.datetime.strptime(dt_local, '%Y-%m-%d %H:%M:%S').replace(tzinfo=TZ)
    return d.isoformat()

def url_path_for_slug(slug):
    # WP stores slugs percent-encoded (lowercase hex); decode to unicode for the filesystem
    return '/' + urllib.parse.unquote(slug) + '/'

# ---------------- data ----------------
P = rows('vkqkd_posts')
byid = {p['ID']: p for p in P}
meta = meta_map()
terms = {t['term_id']: t for t in rows('vkqkd_terms')}
TT = rows('vkqkd_term_taxonomy')
tt_by_id = {t['term_taxonomy_id']: t for t in TT}
users = {u['ID']: u for u in rows('vkqkd_users')}
rel = defaultdict(list)
for r in rows('vkqkd_term_relationships'):
    t = tt_by_id.get(r['term_taxonomy_id'])
    if t: rel[r['object_id']].append(t)
options = {o['option_name']: o['option_value'] for o in rows('vkqkd_options')}

def term_name(t): return fx(terms[t['term_id']]['name'])
def term_slug(t): return urllib.parse.unquote(terms[t['term_id']]['slug'])

def category_path(t):
    parts = [terms[t['term_id']]['slug']]
    parent = t['parent']
    guard = 0
    while parent and parent != '0' and guard < 10:
        pt = next((x for x in TT if x['taxonomy'] == 'category' and x['term_id'] == parent), None)
        if not pt: break
        parts.insert(0, terms[pt['term_id']]['slug']); parent = pt['parent']; guard += 1
    return '/category/' + '/'.join(urllib.parse.unquote(p) for p in parts) + '/'

def attached_path(att_id):
    f = meta.get(att_id, {}).get('_wp_attached_file')
    if not f: 
        g = byid.get(att_id, {}).get('guid', '')
        m = re.search(r'/wp-content/uploads/.*', g)
        f = m.group(0)[len('/wp-content/uploads/'):] if m else None
    if not f: return None
    i = f.rfind('wp-content/uploads/')
    if i >= 0: f = f[i + len('wp-content/uploads/'):]
    f = f.lstrip('/')
    return '/wp-content/uploads/' + f

def norm_media_path(u):
    """Normalize legacy absolute-server paths inside upload URLs."""
    i = u.rfind('/wp-content/uploads/')
    if i > 0: u = u[i:]
    return u

SITE_RE = re.compile(r'^(?:https?:)?//(?:www\.)?estrafalarius\.com(?=[/?#]|$)', re.I)

def internalize(u):
    if not u: return u
    m = SITE_RE.match(u)
    if m:
        rest = u[m.end():]
        if not rest.startswith('/'): rest = '/' + rest
        u = rest
    if u.startswith('/wp-content/uploads/'):
        u = norm_media_path(u)
    return u

# ---------------- content cleaning ----------------
YT_ID = r'([A-Za-z0-9_-]{11})'
def yt_iframe(vid):
    stats['youtube_embeds_converted'] += 1
    return (f'<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{vid}" title="Video de YouTube" '
            f'loading="lazy" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe></div>')

def dm_iframe(vid):
    stats['dailymotion_embeds_converted'] += 1
    return (f'<div class="video"><iframe src="https://www.dailymotion.com/embed/video/{vid}" title="Video de Dailymotion" '
            f'loading="lazy" allowfullscreen></iframe></div>')

def vimeo_iframe(vid):
    stats['vimeo_embeds_converted'] += 1
    return (f'<div class="video"><iframe src="https://player.vimeo.com/video/{vid}" title="Video de Vimeo" '
            f'loading="lazy" allowfullscreen></iframe></div>')

def video_from_src(src):
    if not src: return None
    src = html.unescape(src)
    m = re.search(r'youtube(?:\.com|\-nocookie\.com)(?:\.nyud\.net(?::\d+)?)?/(?:v/|embed/|watch\?(?:.*&)?v=)?' + YT_ID, src)
    if 'youtube' in src and m: return yt_iframe(m.group(1))
    m = re.search(r'youtu\.be/' + YT_ID, src)
    if m: return yt_iframe(m.group(1))
    m = re.search(r'dailymotion\.com/(?:swf/|embed/video/|video/)([a-zA-Z0-9]+)', src)
    if m: return dm_iframe(m.group(1))
    m = re.search(r'vimeo\.com/(?:moogaloop\.swf\?clip_id=)?(\d+)', src)
    if m: return vimeo_iframe(m.group(1))
    return None

def dead_embed_note(src):
    stats['dead_flash_embeds_replaced'] += 1
    host = ''
    m = re.match(r'(?:https?:)?//([^/]+)', src or '')
    if m: host = m.group(1)
    label = f' (servicio: {html.escape(host)})' if host else ''
    return f'<p class="embed-missing"><em>[Video incrustado ya no disponible{label}]</em></p>'

ATTACH_CHILDREN = None
def gallery_images(post_id):
    global ATTACH_CHILDREN
    if ATTACH_CHILDREN is None:
        ATTACH_CHILDREN = defaultdict(list)
        for a in P:
            if a['post_type'] == 'attachment' and (a['post_mime_type'] or '').startswith('image/'):
                ATTACH_CHILDREN[a['post_parent']].append(a)
        for k in ATTACH_CHILDREN:
            ATTACH_CHILDREN[k].sort(key=lambda a: (int(a['menu_order'] or 0), int(a['ID'])))
    out = []
    for a in ATTACH_CHILDREN.get(post_id, []):
        ap = attached_path(a['ID'])
        if ap and os.path.isfile(SITE_FILES + urllib.parse.unquote(ap)):
            out.append(f'<a href="{ap}"><img src="{ap}" alt="{html.escape(fx(a["post_title"]))}" loading="lazy" /></a>')
    return out

CUR_POST_ID = None

def clean_html(content, slug):
    c = content.replace('\r\n', '\n').replace('\r', '\n')
    c = fx(c)
    # WP shortcodes -> embeds
    def yt_sc(m):
        inner = m.group(2)
        v = video_from_src(inner.strip())
        if not v:
            mm = re.search(YT_ID, inner)
            v = yt_iframe(mm.group(1)) if mm else ''
        return '\n\n' + v + '\n\n'
    c = re.sub(r'\[(youtube)\](.*?)\[/\1\]', yt_sc, c, flags=re.S | re.I)
    c = re.sub(r'\[youtube\s+([^\]\s]+)[^\]]*\]', lambda m: '\n\n' + (video_from_src(m.group(1)) or '') + '\n\n', c, flags=re.I)
    c = re.sub(r'\[gv\s+data=["\']?' + YT_ID + r'["\']?[^\]]*\](?:\[/gv\])?', lambda m: '\n\n' + yt_iframe(m.group(1)) + '\n\n', c, flags=re.I)
    def audio_sc(m):
        stats['audio_shortcodes'] += 1
        return f'\n\n<audio controls preload="none" src="{html.escape(m.group(1))}"></audio>\n\n'
    c = re.sub(r'\[audio:([^\]]+)\]', audio_sc, c)
    c = re.sub(r'\[audio[^\]]*\](.*?)\[/audio\]', lambda m: audio_sc(type('x', (), {'group': lambda self, i: m.group(1)})()), c, flags=re.S)
    c = re.sub(r'<!--\s*more\s*-->', '', c)
    def gallery_sc(m):
        imgs = gallery_images(CUR_POST_ID)
        if not imgs: return ''
        stats['galleries_expanded'] += 1
        return '\n\n<div class="gallery">' + ''.join(imgs) + '</div>\n\n'
    c = re.sub(r'\[gallery[^\]]*\]', gallery_sc, c)
    c = re.sub(r'<!--\s*/?wp:[^>]*-->', '', c)
    # caption shortcode
    def caption_sc(m):
        stats['captions'] += 1
        inner = m.group(2).strip()
        mm = re.match(r'(.*?)(?:\s+(?:<p>)?([^<]*?)(?:</p>)?)?$', inner, re.S)
        body = inner
        capm = re.search(r'(<a[^>]*>\s*<img[^>]*>\s*</a>|<img[^>]*>)\s*(.*)$', inner, re.S)
        if capm:
            img, cap = capm.group(1), re.sub(r'</?p>', '', capm.group(2)).strip()
            return f'\n\n<figure>{img}' + (f'<figcaption>{cap}</figcaption>' if cap else '') + '</figure>\n\n'
        return inner
    c = re.sub(r'\[caption([^\]]*)\](.*?)\[/caption\]', caption_sc, c, flags=re.S | re.I)

    soup = BeautifulSoup(c, 'html.parser')
    # scripts / ads
    for s in soup.find_all(['script', 'noscript', 'style']):
        stats['scripts_removed'] += 1
        s.decompose()
    for cm in soup.find_all(string=lambda t: isinstance(t, Comment)):
        cm.extract()
    # object / embed flash
    for obj in soup.find_all('object'):
        srcs = []
        for prm in obj.find_all('param'):
            if (prm.get('name') or '').lower() in ('movie', 'src'): srcs.append(prm.get('value'))
        for em in obj.find_all('embed'):
            srcs.append(em.get('src'))
        if obj.get('data'): srcs.append(obj.get('data'))
        rep = None
        for s in srcs:
            rep = video_from_src(s)
            if rep: break
        new = BeautifulSoup(rep if rep else dead_embed_note(next((s for s in srcs if s), '')), 'html.parser')
        obj.replace_with(new)
    for em in soup.find_all('embed'):
        rep = video_from_src(em.get('src'))
        em.replace_with(BeautifulSoup(rep if rep else dead_embed_note(em.get('src')), 'html.parser'))
    # iframes
    for ifr in soup.find_all('iframe'):
        src = ifr.get('src') or ''
        rep = video_from_src(src)
        if rep:
            ifr.replace_with(BeautifulSoup(rep, 'html.parser'))
        elif re.search(r'googlesyndication|doubleclick|projectwonderful|adserver', src, re.I) or not src:
            stats['ad_iframes_removed'] += 1
            ifr.decompose()
        else:
            stats['other_iframes_kept'] += 1
            ifr['loading'] = 'lazy'
    # bare video URL on its own line/paragraph (WP autoembed)
    for p in soup.find_all(['p']):
        if p.find(['p', 'div', 'object', 'iframe', 'table', 'ul', 'ol']):
            continue
        txt = p.get_text(strip=True)
        if re.fullmatch(r'https?://(?:www\.)?(?:youtube\.com/watch\?[^\s]+|youtu\.be/[^\s]+|vimeo\.com/\d+|www\.dailymotion\.com/video/[^\s]+)', txt) and not p.find('img'):
            rep = video_from_src(txt)
            if rep:
                p.replace_with(BeautifulSoup(rep, 'html.parser'))
    # links & images
    for a in soup.find_all('a'):
        h = a.get('href')
        if h and re.search(r'<\s*(object|embed|param|iframe)', h, re.I):
            # corrupted href in WP source (pasted embed code): unwrap link, keep text
            stats['corrupt_links_unwrapped'] += 1
            a.unwrap(); continue
        if h:
            a['href'] = internalize(h.strip())
            if a['href'].startswith(('/wp-content/', '/')) and a.has_attr('target'): pass
    for img in soup.find_all('img'):
        src = img.get('src') or ''
        img['src'] = internalize(src.strip())
        if img.has_attr('srcset'):
            parts = []
            for part in img['srcset'].split(','):
                part = part.strip()
                if not part: continue
                bits = part.split()
                bits[0] = internalize(bits[0])
                parts.append(' '.join(bits))
            img['srcset'] = ', '.join(parts)
        if not img.get('loading'): img['loading'] = 'lazy'
        cls = ' '.join(img.get('class', []))
        m = re.search(r'wp-image-(\d+)', cls)
        if m and (not src or 'wp-content/uploads' not in img['src']):
            ap = attached_path(m.group(1))
            if ap and os.path.isfile(SITE_FILES + ap):
                img['src'] = ap
    # legacy upload paths like /wp-content/uploads//home/...
    for tag in soup.find_all(src=True):
        tag['src'] = norm_media_path(tag['src']) if '/wp-content/uploads/' in tag['src'] else tag['src']
    # drop empty attributes noise
    for tag in soup.find_all(True):
        for attr in ['border', 'vspace', 'hspace']:
            if tag.has_attr(attr) and tag.name == 'img' and attr == 'border': del tag[attr]
    for d in soup.select('div.video'):
        inner = [x for x in d.contents if not (isinstance(x, NavigableString) and not x.strip())]
        if len(inner) == 1 and getattr(inner[0], 'name', None) == 'div' and 'video' in (inner[0].get('class') or []):
            d.replace_with(inner[0])
    out = str(soup)
    # any leftover textual site URLs
    out = re.sub(r'(?:https?:)?//(?:www\.)?estrafalarius\.com(?=[/"\'\s<]|$)', '', out, flags=re.I)
    out = re.sub(r'/wp-content/uploads/+home/[^/"\s]+/public_html/(?:estrafalarius/)?wp-content/uploads/', '/wp-content/uploads/', out)
    return out

class MD(MarkdownConverter):
    def convert_div(self, el, text, parent_tags):
        if 'video' in (el.get('class') or []):
            return '\n\n' + str(el) + '\n\n'
        return '\n\n' + text.strip() + '\n\n'
    def convert_iframe(self, el, text, parent_tags):
        return str(el)
    def convert_figure(self, el, text, parent_tags):
        return '\n\n' + str(el) + '\n\n'
    def convert_figcaption(self, el, text, parent_tags):
        return str(el)
    def convert_audio(self, el, text, parent_tags):
        return '\n\n' + str(el) + '\n\n'
    def convert_video(self, el, text, parent_tags):
        return '\n\n' + str(el) + '\n\n'
    def convert_table(self, el, text, parent_tags):
        return '\n\n' + str(el) + '\n\n'
    def convert_span(self, el, text, parent_tags):
        return text

mdconv = MD(heading_style='ATX', bullets='-', escape_asterisks=False, escape_underscores=False, escape_misc=False)

def to_markdown(h):
    md = mdconv.convert(h)
    md = re.sub(r'\n{3,}', '\n\n', md).strip() + '\n'
    return md

# ---------------- front matter ----------------
def yq(s):
    return json.dumps(s if s is not None else '', ensure_ascii=False)

def excerpt_from(content_html, n=160):
    soup = BeautifulSoup(content_html, 'html.parser')
    for bad in soup.select('div.video, script, style, figure figcaption'):
        bad.decompose()
    t = soup.get_text(' ')
    t = html.unescape(t)
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\[/?[a-z]+[^\]]*\]', '', t)
    if len(t) <= n: return t
    cut = t[:n].rsplit(' ', 1)[0]
    return cut.rstrip(' ,.;:') + '…'

def first_image(content_html):
    soup = BeautifulSoup(content_html, 'html.parser')
    for img in soup.find_all('img'):
        s = img.get('src') or ''
        if s.startswith('/wp-content/uploads/') and os.path.isfile(SITE_FILES + urllib.parse.unquote(s)):
            return s
    return None

# ---------------- main ----------------
def main():
    posts = [p for p in P if p['post_type'] == 'post' and p['post_status'] == 'publish']
    pages = [p for p in P if p['post_type'] == 'page' and p['post_status'] == 'publish']
    outdir = f'{HUGO}/content/posts'
    if os.path.isdir(outdir): shutil.rmtree(outdir)
    os.makedirs(outdir)
    os.makedirs(f'{HUGO}/content/pages', exist_ok=True)
    manifest = []
    failures = []
    for p in posts:
        try:
            slug_enc = p['post_name']
            url = url_path_for_slug(slug_enc)
            title = re.sub(r'\s+', ' ', fx(p['post_title'])).strip()
            global CUR_POST_ID
            CUR_POST_ID = p['ID']
            cleaned = clean_html(p['post_content'] or '', slug_enc)
            md = to_markdown(cleaned)
            m = meta.get(p['ID'], {})
            thumb = None
            if m.get('_thumbnail_id') and m['_thumbnail_id'] in byid:
                thumb = attached_path(m['_thumbnail_id'])
                if thumb and not os.path.isfile(SITE_FILES + urllib.parse.unquote(thumb)):
                    notes['featured_missing_file'].append((slug_enc, thumb)); thumb = None
            if not thumb:
                thumb = first_image(cleaned)
                if thumb: stats['featured_from_first_image'] += 1
            if thumb: stats['with_featured_image'] += 1
            cats = [t for t in rel[p['ID']] if t['taxonomy'] == 'category']
            tags = [t for t in rel[p['ID']] if t['taxonomy'] == 'post_tag']
            au = users.get(p['post_author'], {})
            author_name = fx(au.get('display_name', '')) or au.get('user_nicename', '')
            author_slug = au.get('user_nicename', '')
            desc = fx(p['post_excerpt']).strip() or excerpt_from(cleaned)
            date = rfc(p['post_date'])
            lastmod = rfc(p['post_modified'])
            fm = ['---']
            fm.append(f'title: {yq(title)}')
            fm.append(f'date: {date}')
            if lastmod and lastmod != date: fm.append(f'lastmod: {lastmod}')
            fm.append(f'slug: {yq(urllib.parse.unquote(slug_enc))}')
            fm.append(f'url: {yq(url)}')
            if cats:
                fm.append('categories:'); [fm.append(f'  - {yq(term_name(t))}') for t in cats]
                fm.append('category_paths:'); [fm.append(f'  - {yq(category_path(t))}') for t in cats]
            if tags:
                fm.append('tags:'); [fm.append(f'  - {yq(term_name(t))}') for t in tags]
                fm.append('tag_slugs:'); [fm.append(f'  - {yq(term_slug(t))}') for t in tags]
            fm.append(f'description: {yq(desc)}')
            if thumb: fm.append(f'featured_image: {yq(thumb)}')
            fm.append(f'author: {yq(author_name)}')
            fm.append(f'authors:'); fm.append(f'  - {yq(author_slug)}')
            fm.append(f'wp_id: {p["ID"]}')
            fm.append('---')
            fname = urllib.parse.unquote(slug_enc)
            fname = re.sub(r'[/\\]', '-', fname)
            with open(os.path.join(outdir, fname + '.md'), 'w', encoding='utf-8') as f:
                f.write('\n'.join(fm) + '\n' + md)
            manifest.append({'wp_id': p['ID'], 'slug': slug_enc, 'url': url, 'file': fname + '.md'})
            stats['posts_converted'] += 1
        except Exception as e:
            failures.append((p['ID'], p['post_name'], repr(e)))
    stats['pages_published'] = len(pages)
    json.dump(manifest, open(f'{BASE}/work/manifest.json', 'w'), ensure_ascii=False, indent=0)
    json.dump({'stats': stats, 'failures': failures, 'notes': notes}, open(f'{BASE}/work/convert-report.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({'stats': stats, 'failures': failures[:10], 'notes': {k: len(v) for k, v in notes.items()}}, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
