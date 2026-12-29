#!/usr/bin/env python3
"""Build Cloudflare Pages _redirects for URLs that can't be served directly by the static build."""
import sys, os, re, json, urllib.parse, html
from collections import Counter, defaultdict
from pathlib import Path
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from load import rows, meta_map

HUGO = os.environ.get('HUGO_DIR', str(TOOLS.parent))
PUB = f'{HUGO}/public'
P = rows('vkqkd_posts')
meta = meta_map()
pub = [p for p in P if p['post_type'] == 'post' and p['post_status'] == 'publish']
slug_of = {p['ID']: urllib.parse.unquote(p['post_name']) for p in pub}
slugs = set(slug_of.values())
byid = {p['ID']: p for p in P}

def built(path):
    fp = PUB + urllib.parse.unquote(path)
    return os.path.isfile(fp) or os.path.isfile(fp.rstrip('/') + '/index.html')

rules = []  # (from, to, code, reason)
seen = set()
def add(src, dst, code, reason):
    key = src
    if key in seen or src == dst: return
    seen.add(key)
    rules.append((src, dst, code, reason))

stats = Counter()
# 1. WP old slugs
for pid, m in meta.items():
    if '_wp_old_slug' in m and pid in slug_of:
        old = urllib.parse.unquote(m['_wp_old_slug'])
        add('/' + old + '/', '/' + urllib.parse.quote(slug_of[pid], safe='') + '/', 301, 'old slug')
        stats['old_slugs'] += 1

# 2. old date-based permalinks /YYYY/MM/DD/slug/ found in post content
date_links = set()
for p in pub:
    for mm in re.finditer(r'(?:https?://(?:www\.)?estrafalarius\.com)?(/\d{4}/\d{2}/\d{2}/[^"\'\s<>/?#]+)/?', p['post_content'] or ''):
        date_links.add(urllib.parse.unquote(html.unescape(mm.group(1))))
for dl in sorted(date_links):
    last = dl.rstrip('/').split('/')[-1]
    if last in slugs:
        add(urllib.parse.quote(dl, safe='/') + '/', '/' + urllib.parse.quote(last, safe='') + '/', 301, 'old date permalink')
        stats['date_permalink_mapped'] += 1
    else:
        stats['date_permalink_unmapped'] += 1

# 3. attachment pages -> file (OPTIONAL: live WP currently returns 404 for attachment pages, so disabled by default)
att = [p for p in P if p['post_type'] == 'attachment']
import os as _os
for a in (att if _os.environ.get('INCLUDE_ATTACHMENTS') else []):
    s = urllib.parse.unquote(a['post_name'] or '')
    if not s or s in slugs: continue
    f = meta.get(a['ID'], {}).get('_wp_attached_file')
    if not f:
        mm = re.search(r'/wp-content/uploads/.*', a['guid'] or '')
        f = mm.group(0)[len('/wp-content/uploads/'):] if mm else None
    if not f: continue
    i = f.rfind('wp-content/uploads/')
    if i >= 0: f = f[i + len('wp-content/uploads/'):]
    target = '/wp-content/uploads/' + f
    if built(target) and not built('/' + s + '/'):
        add('/' + urllib.parse.quote(s, safe='') + '/', urllib.parse.quote(target, safe='/'), 301, 'attachment page')
        stats['attachment_pages'] += 1

# 4. system redirects
add('/wp-sitemap.xml', 'https://www.estrafalarius.com/sitemap.xml', 301, 'Legacy WordPress sitemap index')
add('/feed.xml', '/feed/', 301, 'hugo default feed name')
# CF Pages only auto-serves index.html, not index.xml
add('/feed', '/feed/index.xml', 200, 'pages rewrite so /feed is RSS')
add('/feed/', '/feed/index.xml', 200, 'pages rewrite so /feed/ is RSS')
add('/index.php', '/', 301, 'legacy')

def enc(u):
    import re as _re
    for _ in range(3):
        d = urllib.parse.unquote(u)
        if d == u: break
        u = d
    return _re.sub(r'%[0-9A-F]{2}', lambda m: m.group(0).lower(), urllib.parse.quote(u, safe="/-._~!$&'()*+,;=:@"))
rules = [(enc(a), enc(b), c, r) for a, b, c, r in rules]
lines = [f'{src}  {dst}  {code}' for src, dst, code, reason in rules]
open(f'{HUGO}/static/_redirects', 'w', encoding='utf-8').write(
    '# Cloudflare Pages redirects - estrafalarius (generated)\n' + '\n'.join(lines) + '\n')
json.dump([{'from': a, 'to': b, 'code': c, 'reason': r} for a, b, c, r in rules],
          open(os.path.join(os.environ.get('WORK_DIR', str(TOOLS.parent / 'work')), 'redirects.json'), 'w'), ensure_ascii=False, indent=0)
print(dict(stats), 'rules', len(rules), Counter(r[3] for r in rules))
