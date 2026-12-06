#!/usr/bin/env python3
"""Sanitize exported WP comments and nest them by parent id."""
import os, json, re, html, glob
from pathlib import Path
from collections import defaultdict
from bs4 import BeautifulSoup, Comment, NavigableString
from datetime import datetime

SRC = os.environ.get('COMMENTS_DIR', str(Path(__file__).resolve().parent.parent / 'data' / 'comments'))
MESES = ['', 'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
         'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
ALLOWED = {'a', 'strong', 'b', 'em', 'i', 'br', 'p', 'ul', 'ol', 'li',
           'blockquote', 'code', 'pre'}
SAFE_HREF = re.compile(r'^(https?:|mailto:|/|#)', re.I)

def safe_url(u):
    if not u: return ''
    u = html.unescape(u).strip()
    if not SAFE_HREF.match(u): return ''
    if re.match(r'(javascript|data|vbscript):', u, re.I): return ''
    return u

def sanitize_html(raw):
    if not raw: return ''
    # comments are often plain text with newlines
    text = raw.replace('\r\n', '\n').replace('\r', '\n')
    soup = BeautifulSoup(text, 'html.parser')
    for c in soup.find_all(string=lambda t: isinstance(t, Comment)):
        c.extract()
    for tag in list(soup.find_all(True)):
        name = tag.name.lower()
        if name not in ALLOWED:
            tag.unwrap() if tag.contents else tag.decompose()
            continue
        attrs = dict(tag.attrs)
        tag.attrs = {}
        if name == 'a':
            href = safe_url(attrs.get('href', ''))
            if href:
                tag['href'] = href
                tag['rel'] = 'nofollow noopener'
                if href.startswith(('http://', 'https://')):
                    tag['target'] = '_blank'
            else:
                tag.unwrap()
                continue
            if attrs.get('title'):
                tag['title'] = str(attrs['title'])[:200]
    out = str(soup)
    out = re.sub(r'\n{3,}', '\n\n', out).strip()
    if out and '<' not in out:
        out = '<br>'.join(html.escape(line) for line in out.split('\n'))
    return out

def date_display(s):
    try:
        d = datetime.strptime(s[:19], '%Y-%m-%d %H:%M:%S')
        return f'{d.day} {MESES[d.month]} {d.year}', d.isoformat()
    except Exception:
        return s or '', s or ''

def nest(rows):
    by_id = {}
    for r in rows:
        item = {
            'id': int(r.get('id') or 0),
            'parent': int(r.get('parent') or 0),
            'author': (r.get('author') or 'Anónimo').strip() or 'Anónimo',
            'author_url': safe_url(r.get('author_url') or ''),
            'date': r.get('date') or '',
            'type': r.get('type') or 'comment',
            'content': sanitize_html(r.get('content') or ''),
            'children': [],
        }
        disp, iso = date_display(item['date'])
        item['date_display'] = disp
        item['date_iso'] = iso
        by_id[item['id']] = item
    roots = []
    for item in sorted(by_id.values(), key=lambda x: (x['date'], x['id'])):
        p = item['parent']
        if p and p in by_id:
            by_id[p]['children'].append(item)
        else:
            roots.append(item)
    # children already appended in date order if we iterate sorted... not quite,
    # because parent may be appended later. Sort children recursively.
    def sort_tree(nodes):
        nodes.sort(key=lambda x: (x['date'], x['id']))
        for n in nodes:
            sort_tree(n['children'])
        return nodes
    return sort_tree(roots)

def count_nodes(nodes):
    return sum(1 + count_nodes(n['children']) for n in nodes)

def main():
    files = glob.glob(SRC + '/*.json')
    total = 0
    posts = 0
    for path in files:
        rows = json.load(open(path, encoding='utf-8'))
        if not isinstance(rows, list):
            continue
        tree = nest(rows)
        n = count_nodes(tree)
        total += n
        posts += 1
        json.dump(tree, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'sanitized {total} comments in {posts} files')

if __name__ == '__main__':
    main()
