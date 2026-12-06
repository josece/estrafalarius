#!/usr/bin/env python3
"""Generate Hugo content pages for WP-style archives: /category/, /tag/, /author/, /YYYY/, /YYYY/MM/."""
import sys, os, json, shutil, urllib.parse
from collections import defaultdict
from pathlib import Path
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from load import rows
from convert import fx, P, TT, terms, rel, users, category_path, term_name, term_slug

HUGO = os.environ.get('HUGO_DIR', str(TOOLS.parent))
C = f'{HUGO}/content'
for d in ['category', 'tag', 'author', 'archivo']:
    if os.path.isdir(f'{C}/{d}'): shutil.rmtree(f'{C}/{d}')
    os.makedirs(f'{C}/{d}')

def w(path, fm):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('---\n' + '\n'.join(fm) + '\n---\n')

q = lambda s: json.dumps(s, ensure_ascii=False)
pub = [p for p in P if p['post_type'] == 'post' and p['post_status'] == 'publish']
stats = defaultdict(int)

# categories (incl. empty ones that exist in WP? WP sitemap lists 52 of 53; include all with published posts)
cat_terms = [t for t in TT if t['taxonomy'] == 'category']
for t in cat_terms:
    slug = term_slug(t)
    if slug == 'blogroll' and t['count'] == '0': continue
    path = category_path(t)
    relurl = path
    fsdir = f'{C}' + path.rstrip('/')
    fm = [f'title: {q(term_name(t))}', f'url: {q(relurl)}', 'layout: "archivo"', 'archive_type: "category"', f'term_name: {q(term_name(t))}']
    desc = fx(t.get('description') or '').strip()
    if desc: fm.append(f'description: {q(desc)}')
    w(f'{fsdir}/_index.md', fm); stats['categories'] += 1

tag_terms = [t for t in TT if t['taxonomy'] == 'post_tag']
for t in tag_terms:
    slug = term_slug(t)
    fm = [f'title: {q(term_name(t))}', f'url: {q("/tag/" + slug + "/")}', 'layout: "archivo"', 'archive_type: "tag"', f'term_name: {q(slug)}']
    w(f'{C}/tag/{slug}/_index.md', fm); stats['tags'] += 1

# authors with published posts
auth_ids = sorted({p['post_author'] for p in pub}, key=int)
for aid in auth_ids:
    u = users.get(aid)
    if not u: continue
    slug = u['user_nicename']
    name = fx(u['display_name'])
    fm = [f'title: {q(name)}', f'url: {q("/author/" + slug + "/")}', 'layout: "archivo"', 'archive_type: "author"', f'term_name: {q(slug)}']
    w(f'{C}/author/{slug}/_index.md', fm); stats['authors'] += 1

# date archives
years = defaultdict(set)
for p in pub:
    y, m = p['post_date'][:4], p['post_date'][5:7]
    years[y].add(m)
MESES = ['', 'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
for y, ms in years.items():
    w(f'{C}/archivo/{y}/_index.md', [f'title: {q(y)}', f'url: {q("/" + y + "/")}', 'layout: "archivo"', 'archive_type: "year"', f'term_name: {q(y)}'])
    stats['years'] += 1
    for m in ms:
        w(f'{C}/archivo/{y}/{m}/_index.md', [f'title: {q(MESES[int(m)] + " " + y)}', f'url: {q("/" + y + "/" + m + "/")}', 'layout: "archivo"', 'archive_type: "month"', f'term_name: {q(y + "/" + m)}'])
        stats['months'] += 1
print(dict(stats))
