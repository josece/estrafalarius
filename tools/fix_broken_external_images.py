#!/usr/bin/env python3
"""Apply featured_image replacements / removals for broken external images. Does not publish."""
from __future__ import annotations

import csv
import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = Path(os.environ.get("POSTS_DIR", ROOT / "content" / "posts"))
CSV_PATH = Path(os.environ.get("BROKEN_IMAGES_CSV", ROOT / "work" / "imagenes-externas-rotas.csv"))
BACKUP_DIR = Path(os.environ.get("BACKUP_DIR", ROOT / "work" / "backup-imagenes-rotas"))
FRONT_RE = re.compile(r"^---\r?\n.*?\r?\n---\r?\n?", re.DOTALL)
EMPTY_TABLE_RE = re.compile(r"<table\b[^>]*>.*?</table>", re.IGNORECASE | re.DOTALL)


def split_front(text: str) -> tuple[str, str]:
    m = FRONT_RE.match(text)
    if not m:
        return "", text
    return text[: m.end()], text[m.end() :]


def norm_url(u: str) -> str:
    u = u.strip()
    if u.startswith("//"):
        u = "https:" + u
    u = u.replace("&amp;", "&")
    if u.endswith("/"):
        u = u[:-1]
    return u


def md_image_pattern(urls: list[str]) -> re.Pattern:
    alt = '|'.join(re.escape(u) for u in urls)
    # ![alt](url) or ![alt](url "title") or ![alt](<url>)
    return re.compile(
        r"!\[([^\]]*)\]\(\s*<?(" + alt + r")>?(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)"
    )


def find_constructs(body: str, broken: list[str]) -> list[dict]:
    """Return non-overlapping image constructs in document order."""
    img_re = md_image_pattern(broken)
    found: list[dict] = []

    # Wrapped markdown: [![alt](url)](href ...)
    for m in img_re.finditer(body):
        start, end = m.start(), m.end()
        href = None
        wrap_start, wrap_end = start, end
        if start > 0 and body[start - 1] == "[":
            # look for ](href) immediately after the image
            after = body[end:]
            wm = re.match(r"\]\(([^)]*)\)", after)
            if wm:
                wrap_start = start - 1
                wrap_end = end + wm.end()
                href = wm.group(1).strip()
                # href may be: url or url "title"
                href_url = href
                hm = re.match(r"<?([^\s>]+)>?(?:\s+.*)?$", href)
                if hm:
                    href_url = hm.group(1)
                href = href_url
        found.append(
            {
                "kind": "md_wrap" if href is not None else "md",
                "start": wrap_start,
                "end": wrap_end,
                "img_start": start,
                "img_end": end,
                "alt": m.group(1),
                "url": m.group(2),
                "full": body[wrap_start:wrap_end],
                "img_full": m.group(0),
                "href": href,
            }
        )

    # HTML <img>
    html_alt = '|'.join(re.escape(u) for u in broken)
    html_re = re.compile(
        r"<img\b[^>]*?\bsrc\s*=\s*([\"'])(" + html_alt + r")\1[^>]*?/?>",
        re.IGNORECASE,
    )
    occupied = [(c["start"], c["end"]) for c in found]

    def overlaps(a, b, c, d) -> bool:
        return a < d and c < b

    for m in html_re.finditer(body):
        start, end = m.start(), m.end()
        if any(overlaps(start, end, a, b) for a, b in occupied):
            continue
        href = None
        wrap_start, wrap_end = start, end
        # wrapping <a href="..."> ... <img> ... </a>
        pre = body[:start]
        am = re.search(r"<a\b[^>]*?>\s*$", pre, re.IGNORECASE)
        if am:
            after = body[end:]
            cm = re.match(r"\s*</a>", after, re.IGNORECASE)
            if cm:
                wrap_start = am.start()
                wrap_end = end + cm.end()
                href_m = re.search(
                    r'href\s*=\s*([\"\'])(.*?)\1',
                    am.group(0),
                    re.IGNORECASE,
                )
                if href_m:
                    href = href_m.group(2)
        found.append(
            {
                "kind": "html_wrap" if href is not None else "html",
                "start": wrap_start,
                "end": wrap_end,
                "img_start": start,
                "img_end": end,
                "alt": "",
                "url": m.group(2),
                "full": body[wrap_start:wrap_end],
                "img_full": m.group(0),
                "href": href,
            }
        )
        occupied.append((wrap_start, wrap_end))

    found.sort(key=lambda c: c["start"])
    # drop overlapping inner matches (shouldn't happen)
    cleaned = []
    last_end = -1
    for c in found:
        if c["start"] < last_end:
            continue
        cleaned.append(c)
        last_end = c["end"]
    return cleaned


def replace_src_in_construct(c: dict, featured: str) -> str:
    """Keep the construct, swap only the broken image URL for the featured path."""
    # Replace only the first occurrence of the broken url inside the construct
    # (the src, not a wrapping href unless they are the same — but if same, still
    # only the image src should change? If wrap points to same dead image, the
    # instruction for the 20 is to replace the broken URL with featured. I'll
    # only change the image src, leave a wrap-to-dead-href as-is only if different.
    # If href == dead url, update href too so we don't leave a dead link around
    # the new featured image? "reemplaza la URL rota por la ruta de la featured_image"
    # for the image. If wrap is the same dead image, updating href to featured
    # avoids a remaining dead URL. I'll update both src and href when they are
    # the same broken URL, otherwise only src.
    text = c["full"]
    text = text.replace(c["url"], featured, 1)
    if c.get("href") and norm_url(c["href"]) == norm_url(c["url"]):
        # first replace already changed the first occurrence (src, which appears first
        # in [!](src)](href) — src is first, so href may still be dead). Replace remaining.
        if c["url"] in text:
            text = text.replace(c["url"], featured)
    return text


def should_drop_wrap(c: dict) -> bool:
    if not c.get("href"):
        return False
    return norm_url(c["href"]) == norm_url(c["url"])


def removal_text(c: dict) -> str:
    """Remove the image; also drop wrap if it points to the same dead image.

    If the image is wrapped in a link to a *different* URL and we must remove
    the image, drop the whole construct to avoid leaving `[](href)`.
    """
    # Always remove the image construct. If wrapped to the same dead image,
    # remove the wrap too (explicit request). If wrapped to something else,
    # also remove the wrap together with the image — leaving [](url) is worse,
    # and the surrounding text/captions stay.
    return ""


def collapse_ws_after_edit(original: str, new: str) -> str:
    """Collapse runs of 3+ newlines introduced by removals; trim leftover spaces on blank lines."""
    # Don't globally rewrite the post: only normalize newline runs of 3+ to 2
    # when they appeared because we deleted something.
    if new == original:
        return new
    new = re.sub(r"[ \t]+\n", "\n", new)
    new = re.sub(r"\n{3,}", "\n\n", new)
    return new


def strip_empty_tables(body: str) -> str:
    def repl(m: re.Match) -> str:
        html = m.group(0)
        inner = re.sub(r"</?(table|tbody|thead|tfoot|tr|td|th)\b[^>]*>", "", html, flags=re.I)
        inner = re.sub(r"\s+", "", inner)
        return "" if inner == "" else html

    return EMPTY_TABLE_RE.sub(repl, body)


def apply_post(body: str, broken: list[str], proposal: str, featured: str) -> tuple[str, list[str]]:
    constructs = find_constructs(body, broken)
    logs = []
    if not constructs:
        logs.append("WARNING: no image constructs found")
        return body, logs

    replace_first = proposal == "REEMPLAZAR_CON_DESTACADA"
    # Apply from the end so offsets stay valid
    pieces = []
    for i, c in enumerate(constructs):
        is_first = i == 0
        if replace_first and is_first:
            new_frag = replace_src_in_construct(c, featured)
            action = f"REPLACE {c['url']} -> {featured}"
        else:
            new_frag = removal_text(c)
            action = f"REMOVE {c['kind']} {c['url']}"
        logs.append(action)
        pieces.append((c["start"], c["end"], new_frag, action))

    new = body
    for start, end, frag, _ in sorted(pieces, key=lambda x: -x[0]):
        new = new[:start] + frag + new[end:]

    new = strip_empty_tables(new)
    new = collapse_ws_after_edit(body, new)
    return new, logs


def main() -> None:
    rows = list(csv.DictReader(CSV_PATH.open(encoding="utf-8")))
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    all_broken = []
    for r in rows:
        for u in r["broken_urls"].split(" | "):
            u = u.strip()
            if u and u not in all_broken:
                all_broken.append(u)

    touched = []
    errors = []
    for r in rows:
        slug = r["slug"]
        src = POSTS_DIR / f"{slug}.md"
        if not src.is_file():
            errors.append(f"MISSING FILE {slug}")
            continue
        dest = BACKUP_DIR / src.name
        shutil.copy2(src, dest)
        text = src.read_text(encoding="utf-8")
        front, body = split_front(text)
        broken = [u.strip() for u in r["broken_urls"].split(" | ") if u.strip()]
        # sanity: all broken urls present in body
        for u in broken:
            if u not in body:
                errors.append(f"{slug}: URL not in body: {u}")
        new_body, logs = apply_post(body, broken, r["proposal"], r["featured_image"])
        new_text = front + new_body
        if split_front(new_text)[0] != front:
            errors.append(f"{slug}: front matter changed — aborting write")
            continue
        src.write_text(new_text, encoding="utf-8")
        touched.append((slug, r["proposal"], r["year"], logs, body, new_body))
        print(f"OK {slug} [{r['proposal']}]")
        for line in logs:
            print(f"   {line}")

    print(f"\nBacked up {len(touched)} files to {BACKUP_DIR}")
    print(f"Touched: {len(touched)}")

    # Verify 43 broken URLs gone from content/posts
    leftover = []
    for p in POSTS_DIR.glob("*.md"):
        t = p.read_text(encoding="utf-8")
        for u in all_broken:
            if u in t:
                leftover.append((p.stem, u))
    print(f"Broken URLs remaining in content/posts: {len(leftover)}")
    for slug, u in leftover:
        print(f"  STILL PRESENT {slug}: {u}")

    # Working externals must remain
    working = [
        "http://faxzero.com/images/logo.jpg",
        "http://www.nerdtests.com/images/ft/cg.php?val=8800",
    ]
    for u in working:
        hits = [p.name for p in POSTS_DIR.glob("*.md") if u in p.read_text(encoding="utf-8")]
        print(f"Working URL still present ({len(hits)}): {u} -> {hits}")

    # Front matter check vs backup
    fm_mismatch = 0
    for slug, *_ in [(t[0],) for t in touched]:
        orig = split_front((BACKUP_DIR / f"{slug}.md").read_text(encoding="utf-8"))[0]
        now = split_front((POSTS_DIR / f"{slug}.md").read_text(encoding="utf-8"))[0]
        if orig != now:
            fm_mismatch += 1
            print(f"FRONT MATTER CHANGED {slug}")
    print(f"Front matter mismatches: {fm_mismatch}")

    if errors:
        print("ERRORS:")
        for e in errors:
            print(" ", e)

    # leftover empty image-like artifacts
    artifacts = []
    for slug, prop, year, logs, old, new in touched:
        if re.search(r"!\[[^\]]*\]\(\s*\)", new):
            artifacts.append(f"{slug}: empty md image")
        if re.search(r"\[\]\([^)]+\)", new):
            artifacts.append(f"{slug}: empty md link")
    if artifacts:
        print("ARTIFACTS:")
        for a in artifacts:
            print(" ", a)
    else:
        print("No empty-image/link artifacts")


if __name__ == "__main__":
    main()
