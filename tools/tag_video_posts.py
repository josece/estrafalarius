#!/usr/bin/env python3
"""Add video: {provider, id} front matter for list click-to-play.

A post is a video post if the first content block is a YouTube, Vimeo or
Dailymotion embed, or it is in the Videos category and has one of those
embeds. (WordPress has no post_format=video in this corpus.) The first
matching embed in the body is the one used for the facade.
"""
import os, re
from pathlib import Path

POSTS = os.environ.get('POSTS_DIR', str(Path(__file__).resolve().parent.parent / 'content' / 'posts'))
FIRST = re.compile(
    r'^\s*(?:<div class="video">\s*)?<iframe[^>]*\bsrc="([^"]+)"',
    re.I,
)
ANY = re.compile(
    r'(?:<div class="video">\s*)?<iframe[^>]*\bsrc="([^"]+)"',
    re.I,
)
YOUTUBE = re.compile(r'youtube(?:-nocookie)?\.com/embed/([A-Za-z0-9_-]{11})', re.I)
VIMEO = re.compile(r'player\.vimeo\.com/video/(\d+)', re.I)
DAILY = re.compile(r'dailymotion\.com/embed/video/([a-zA-Z0-9]+)', re.I)

def provider(src):
    m = YOUTUBE.search(src)
    if m: return 'youtube', m.group(1)
    m = VIMEO.search(src)
    if m: return 'vimeo', m.group(1)
    m = DAILY.search(src)
    if m: return 'dailymotion', m.group(1)
    return None, None

def main():
    added = updated = removed = 0
    by_rule = {'first': 0, 'videos_cat': 0}
    for fn in os.listdir(POSTS):
        if not fn.endswith('.md') or fn == '_index.md':
            continue
        path = os.path.join(POSTS, fn)
        t = open(path, encoding='utf-8').read()
        if not t.startswith('---'):
            continue
        parts = t.split('---', 2)
        fm, body = parts[1], parts[2] if len(parts) > 2 else ''
        in_videos = '/category/videos/' in fm
        m = FIRST.search(body)
        reason = None
        if m:
            reason = 'first'
        elif in_videos:
            m = ANY.search(body)
            if m:
                reason = 'videos_cat'
        prov = vid = None
        if m:
            prov, vid = provider(m.group(1))
        has_fm = bool(re.search(r'\nvideo:\n', fm))
        if prov:
            by_rule[reason] += 1
            block = f'\nvideo:\n  provider: "{prov}"\n  id: "{vid}"\n'
            if has_fm:
                fm = re.sub(r'\nvideo:\n(?:  .*\n)+', block, fm, count=1)
                updated += 1
            else:
                fm = fm.rstrip() + block
                added += 1
            open(path, 'w', encoding='utf-8').write('---' + fm + '---' + body)
        elif has_fm:
            fm = re.sub(r'\nvideo:\n(?:  .*\n)+', '\n', fm, count=1)
            open(path, 'w', encoding='utf-8').write('---' + fm + '---' + body)
            removed += 1
    print(f'video front matter: added {added}, updated {updated}, removed {removed}')
    print(f'rule counts: {by_rule} total {sum(by_rule.values())}')

if __name__ == '__main__':
    main()
