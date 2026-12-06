#!/usr/bin/env python3
"""Report-only: find broken external images in Hugo posts and propose featured_image replacements."""
from __future__ import annotations

import csv
import os
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests
from requests.exceptions import RequestException

ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = Path(os.environ.get("POSTS_DIR", ROOT / "content" / "posts"))
STATIC_DIR = Path(os.environ.get("STATIC_DIR", ROOT / "static"))
OUT_DIR = Path(os.environ.get("OUT_DIR", ROOT / "work"))
CSV_PATH = OUT_DIR / "imagenes-externas-rotas.csv"
MD_PATH = OUT_DIR / "imagenes-externas-rotas.md"

TIMEOUT = 8
CONCURRENCY = 20
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
SITE = "https://www.estrafalarius.com"

MD_IMG = re.compile(
    r"!\[[^\]]*\]\(\s*<?([^>\s)]+)[^)]*\)",
    re.MULTILINE,
)
HTML_IMG = re.compile(
    r"<img\b[^>]*?\bsrc\s*=\s*(?:\"([^\"]+)\"|'([^']+)'|([^\s>]+))",
    re.IGNORECASE | re.DOTALL,
)
FRONT_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n?", re.DOTALL)
FEATURED_RE = re.compile(r"^featured_image:\s*(?:[\"'](.+?)[\"']|(\S+))\s*$", re.M)
SLUG_RE = re.compile(r"^slug:\s*(?:[\"'](.+?)[\"']|(\S+))\s*$", re.M)
DATE_RE = re.compile(r"^date:\s*[\"']?(\d{4})", re.M)

IMAGE_CT_PREFIXES = ("image/",)
IMAGE_MAGIC = (
    b"\xff\xd8\xff",  # jpeg
    b"\x89PNG",
    b"GIF87a",
    b"GIF89a",
    b"RIFF",  # webp/avi — checked further
    b"BM",
    b"\x00\x00\x01\x00",  # ico
    b"\x00\x00\x02\x00",  # cur
    b"II*\x00",  # tiff le
    b"MM\x00*",  # tiff be
)


def front_and_body(text: str) -> tuple[str, str]:
    m = FRONT_RE.match(text)
    if not m:
        return "", text
    return m.group(1), text[m.end() :]


def fm_val(regex: re.Pattern, front: str) -> str:
    m = regex.search(front)
    if not m:
        return ""
    return (m.group(1) or m.group(2) or "").strip()


def extract_img_urls(body: str) -> list[str]:
    urls: list[str] = []
    for m in MD_IMG.finditer(body):
        urls.append(m.group(1).strip())
    for m in HTML_IMG.finditer(body):
        u = next((g for g in m.groups() if g), "")
        if u:
            urls.append(u.strip())
    cleaned = []
    for u in urls:
        u = u.replace("&amp;", "&").strip().rstrip(".,);")
        if u:
            cleaned.append(u)
    return cleaned


def normalize_href(url: str) -> str:
    u = url.strip()
    if u.startswith("//"):
        u = "https:" + u
    return u


def parse_host_path(url: str) -> tuple[str, str]:
    u = normalize_href(url)
    p = urlparse(u)
    host = (p.hostname or "").lower()
    path = unquote(p.path or "")
    return host, path


def is_self_hosted(url: str) -> bool:
    host, path = parse_host_path(url)
    if host and host.endswith("estrafalarius.com"):
        return True
    if path.startswith("/wp-content/") or path.startswith("/fonts/"):
        return True
    if not host:
        # relative/local path
        return True
    return False


def is_external_image_url(url: str) -> bool:
    return not is_self_hosted(url)


def path_from_featured(featured: str) -> str:
    if not featured:
        return ""
    u = featured.strip()
    if u.startswith("//"):
        u = "https:" + u
    p = urlparse(u)
    if p.scheme in ("http", "https") and p.path:
        return unquote(p.path)
    if u.startswith("/"):
        return u
    return u


def featured_on_disk(featured: str) -> bool:
    if not featured:
        return False
    path = path_from_featured(featured)
    if not path:
        return False
    rel = path.lstrip("/")
    return (STATIC_DIR / rel).is_file()


def featured_url_candidates(featured: str) -> list[str]:
    """Forms in which featured_image may appear in the post body."""
    if not featured:
        return []
    out = {featured.strip()}
    path = path_from_featured(featured)
    if path:
        out.add(path)
        out.add("https://www.estrafalarius.com" + path)
        out.add("http://www.estrafalarius.com" + path)
        out.add("https://estrafalarius.com" + path)
        out.add("http://estrafalarius.com" + path)
    return list(out)


def featured_already_in_body(featured: str, all_body_img_urls: list[str]) -> bool:
    if not featured:
        return False
    cands = set()
    for c in featured_url_candidates(featured):
        cands.add(c)
        cands.add(normalize_href(c))
        _, path = parse_host_path(c) if "://" in c or c.startswith("//") or c.startswith("/") else ("", c)
        if path:
            cands.add(path)
    body_norm = set()
    for u in all_body_img_urls:
        body_norm.add(u)
        body_norm.add(normalize_href(u))
        host, path = parse_host_path(u)
        if path:
            body_norm.add(path)
    return bool(cands & body_norm)


def looks_like_html(data: bytes, content_type: str) -> bool:
    ct = (content_type or "").lower()
    if "text/html" in ct or "application/xhtml" in ct:
        return True
    head = data.lstrip().lower()[:200]
    return head.startswith(b"<!doctype html") or head.startswith(b"<html") or head.startswith(b"<head")


def looks_like_image(data: bytes, content_type: str) -> bool:
    ct = (content_type or "").lower().split(";")[0].strip()
    if ct.startswith("image/"):
        return True
    if not data:
        return False
    if data.startswith(b"RIFF") and b"WEBP" in data[:16]:
        return True
    if data.lstrip().lower().startswith(b"<svg") or (
        data.lstrip().startswith(b"<?xml") and b"<svg" in data[:400].lower()
    ):
        return True
    return any(data.startswith(m) for m in IMAGE_MAGIC if m != b"RIFF")


def classify_response(resp: requests.Response, data: bytes) -> str | None:
    """Return 'ok', 'broken', or None if inconclusive."""
    code = resp.status_code
    if 400 <= code <= 599:
        return "broken"
    ct = resp.headers.get("Content-Type", "")
    if looks_like_html(data, ct):
        return "broken"
    if looks_like_image(data, ct):
        return "ok"
    if 200 <= code < 300 and data and looks_like_image(data, ct):
        return "ok"
    if 200 <= code < 300 and ct.lower().startswith("image/"):
        return "ok"
    if 200 <= code < 300 and data and looks_like_html(data, ct):
        return "broken"
    if 200 <= code < 300 and data and not looks_like_image(data, ct) and not ct:
        # no type and not image magic — if it looks like text, broken
        if data.lstrip()[:1] in (b"<", b"{") or b"<html" in data[:512].lower():
            return "broken"
        return "broken"
    if 200 <= code < 300 and not data and ct.lower().startswith("image/"):
        # HEAD with image content-type and no body: treat as ok
        return "ok"
    if 200 <= code < 300 and not data:
        return None
    return None



def is_pingora_block(resp: requests.Response) -> bool:
    """Box egress proxy answers HTTP with an instant empty 500 (Server: Pingora)."""
    if resp.status_code != 500:
        return False
    server = (resp.headers.get("Server") or "").lower()
    return server == "pingora" or server.startswith("pingora")


def is_1x1_placeholder(data: bytes) -> bool:
    if data.startswith((b"GIF87a", b"GIF89a")) and len(data) >= 10:
        w = int.from_bytes(data[6:8], "little")
        h = int.from_bytes(data[8:10], "little")
        return w <= 1 and h <= 1
    # 1x1 png is 67-80 bytes typically
    if data.startswith(b"\x89PNG") and len(data) <= 200:
        return True
    return False


def check_url(url: str) -> dict:
    session_headers = {
        "User-Agent": UA,
        "Accept": "image/avif,image/webp,image/*,*/*;q=0.8",
        "Referer": "https://www.estrafalarius.com/",
    }
    result = {
        "url": url,
        "final_url": url,
        "status": None,
        "ok": False,
        "reason": "",
        "content_type": "",
    }

    def attempt(target: str, method: str) -> tuple[str | None, str]:
        try:
            kwargs = dict(
                headers=session_headers,
                timeout=TIMEOUT,
                allow_redirects=True,
                stream=True,
            )
            if method == "GET":
                resp = requests.get(target, **kwargs)
            else:
                resp = requests.head(target, **kwargs)
            data = b""
            try:
                if method == "GET":
                    for chunk in resp.iter_content(chunk_size=1024):
                        if chunk:
                            data += chunk
                        if len(data) >= 4096:
                            break
            finally:
                resp.close()
            ct = resp.headers.get("Content-Type", "")
            result["status"] = resp.status_code
            result["content_type"] = ct
            result["final_url"] = resp.url
            if is_pingora_block(resp):
                return "proxy", f"{method} proxy 500 (Pingora) on {target}"
            verdict = classify_response(resp, data)
            if verdict == "ok":
                if method == "GET" and is_1x1_placeholder(data):
                    return "broken", f"{method} {resp.status_code} 1x1 placeholder instead of the image"
                # HEAD cannot see body; if content-length is tiny, still GET later
                return "ok", f"{method} {resp.status_code} {ct or 'image'}"
            if verdict == "broken":
                if 400 <= resp.status_code <= 599:
                    extra = ""
                    if looks_like_html(data, ct) or "text/html" in (ct or "").lower():
                        extra = " HTML instead of image"
                    return "broken", f"{method} {resp.status_code}{extra}".strip()
                if looks_like_html(data, ct) or "text/html" in (ct or "").lower():
                    return "broken", f"{method} {resp.status_code} HTML instead of image"
                return "broken", f"{method} {resp.status_code} not an image ({ct or 'no content-type'})"
            return None, f"{method} {resp.status_code} inconclusive ({ct})"
        except requests.exceptions.Timeout:
            return "broken" if method == "GET" else None, f"{method} timeout"
        except requests.exceptions.SSLError as e:
            return "broken" if method == "GET" else None, f"{method} SSL error"
        except requests.exceptions.ConnectionError as e:
            msg = str(e)
            if "NameResolutionError" in msg or "Failed to resolve" in msg or "getaddrinfo" in msg.lower() or "Name or service not known" in msg:
                kind = "DNS error"
            else:
                kind = "connection error"
            if "DNS" in kind or method == "GET":
                return "broken", f"{method} {kind}"
            return None, f"{method} {kind}"
        except RequestException as e:
            if method == "GET":
                return "broken", f"{method} error: {type(e).__name__}"
            return None, f"{method} error: {type(e).__name__}"

    def check_target(target: str) -> tuple[str | None, str]:
        v, reason = attempt(target, "HEAD")
        if v == "ok":
            # Confirm with GET so a 1x1 placeholder or HTML body is not missed
            v2, reason2 = attempt(target, "GET")
            if v2 == "ok":
                return "ok", reason2
            if v2 == "broken":
                return "broken", reason2
            return "ok", reason
        if v == "broken" and any(x in reason for x in (" 404", " 410", " 401", " 451")):
            return "broken", reason
        if v == "proxy":
            return "proxy", reason
        v2, reason2 = attempt(target, "GET")
        if v2 == "ok":
            return "ok", reason2
        if v2 == "proxy":
            return "proxy", reason2
        if v2 == "broken":
            return "broken", reason2
        return None, reason2 or reason

    target = normalize_href(url)
    v, reason = check_target(target)
    # Plain HTTP is intercepted by the box egress proxy (Pingora 500).
    # Retry the same URL over HTTPS to get the real remote status.
    if v in ("proxy", None, "broken") and target.startswith("http://"):
        https_target = "https://" + target[len("http://"):]
        if v == "proxy" or (v == "broken" and "proxy" in reason) or v is None:
            v2, reason2 = check_target(https_target)
            if v2 in ("ok", "broken"):
                v, reason = v2, reason2 + " (HTTPS retry after HTTP proxy 500)"
            elif v == "proxy":
                v, reason = "broken", reason2 or reason
    if v == "proxy":
        v, reason = "broken", reason + " (HTTP only; HTTPS not applicable or also failed)"
    if v == "ok":
        result["ok"] = True
        result["reason"] = reason
        return result
    result["ok"] = False
    result["reason"] = reason or "unknown failure"
    return result


def check_www_exists(path: str) -> bool:
    if not path.startswith("/"):
        path = "/" + path
    url = SITE + path
    r = check_url(url)
    return r["ok"]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    posts = sorted(POSTS_DIR.glob("*.md"))
    print(f"Posts: {len(posts)}", flush=True)

    # post records
    records = []  # dicts
    external_occurrences: list[tuple[str, str]] = []  # (slug, url)
    all_body_by_slug: dict[str, list[str]] = {}

    for path in posts:
        text = path.read_text(encoding="utf-8", errors="replace")
        front, body = front_and_body(text)
        slug = fm_val(SLUG_RE, front) or path.stem
        year = fm_val(DATE_RE, front)
        featured = fm_val(FEATURED_RE, front)
        imgs = extract_img_urls(body)
        all_body_by_slug[slug] = imgs
        ext = []
        seen = set()
        for u in imgs:
            if is_external_image_url(u) and u not in seen:
                seen.add(u)
                ext.append(u)
                external_occurrences.append((slug, u))
        records.append(
            {
                "path": path,
                "slug": slug,
                "year": year,
                "featured_image": featured,
                "external_urls": ext,
                "all_imgs": imgs,
            }
        )

    unique_ext = sorted({u for _, u in external_occurrences})
    print(
        f"External image occurrences: {len(external_occurrences)}; unique URLs: {len(unique_ext)}",
        flush=True,
    )

    checks: dict[str, dict] = {}
    if unique_ext:
        with ThreadPoolExecutor(max_workers=CONCURRENCY) as ex:
            futs = {ex.submit(check_url, u): u for u in unique_ext}
            done = 0
            for fut in as_completed(futs):
                u = futs[fut]
                try:
                    checks[u] = fut.result()
                except Exception as e:
                    checks[u] = {
                        "url": u,
                        "final_url": u,
                        "status": None,
                        "ok": False,
                        "reason": f"error: {type(e).__name__}: {e}",
                        "content_type": "",
                    }
                done += 1
                if done % 10 == 0 or done == len(unique_ext):
                    print(f"  checked {done}/{len(unique_ext)}", flush=True)

    working_urls = sorted(u for u, c in checks.items() if c["ok"])
    broken_urls_set = {u for u, c in checks.items() if not c["ok"]}
    print(f"Working: {len(working_urls)}; broken: {len(broken_urls_set)}", flush=True)

    # featured existence for affected posts
    affected = []
    for rec in records:
        broken = [u for u in rec["external_urls"] if u in broken_urls_set]
        if not broken:
            continue
        rec = dict(rec)
        rec["broken_urls"] = broken
        affected.append(rec)

    featured_to_check_www: list[tuple[int, str]] = []
    for i, rec in enumerate(affected):
        feat = rec["featured_image"]
        rec["featured_in_static"] = featured_on_disk(feat) if feat else False
        rec["featured_in_www"] = False
        rec["featured_already_in_body"] = featured_already_in_body(feat, rec["all_imgs"])
        rec["featured_is_broken_url"] = False
        if feat:
            # featured itself listed as one of the broken body URLs (same string or same resource)
            feat_norms = set(featured_url_candidates(feat)) | {normalize_href(feat)}
            for b in rec["broken_urls"]:
                if b in feat_norms or normalize_href(b) in feat_norms or normalize_href(b) == normalize_href(feat):
                    rec["featured_is_broken_url"] = True
                    break
                # also if featured is a full external URL equal to a broken one
                if feat.strip() == b or normalize_href(feat) == normalize_href(b):
                    rec["featured_is_broken_url"] = True
                    break
        if feat and not rec["featured_in_static"] and not rec["featured_is_broken_url"]:
            path = path_from_featured(feat)
            # only probe www for site-local paths; if featured is itself external, we already checked unique externals
            host, _ = parse_host_path(feat) if ("://" in feat or feat.startswith("//")) else ("", "")
            if not host or host.endswith("estrafalarius.com"):
                if path:
                    featured_to_check_www.append((i, path))
            else:
                # external featured: usable only if that URL works
                n = normalize_href(feat)
                if n in checks:
                    rec["featured_in_www"] = checks[n]["ok"]
                elif feat in checks:
                    rec["featured_in_www"] = checks[feat]["ok"]

    if featured_to_check_www:
        print(f"Checking {len(featured_to_check_www)} featured images on www...", flush=True)
        with ThreadPoolExecutor(max_workers=CONCURRENCY) as ex:
            futs = {ex.submit(check_www_exists, path): i for i, path in featured_to_check_www}
            for fut in as_completed(futs):
                i = futs[fut]
                try:
                    affected[i]["featured_in_www"] = bool(fut.result())
                except Exception:
                    affected[i]["featured_in_www"] = False

    # proposals
    for rec in affected:
        usable = (
            rec["featured_image"]
            and not rec["featured_is_broken_url"]
            and (rec["featured_in_static"] or rec["featured_in_www"])
        )
        rec["featured_usable"] = bool(usable)
        if not usable:
            rec["proposal"] = "SIN DESTACADA"
        elif rec["featured_already_in_body"]:
            rec["proposal"] = "QUITAR_ROTA_DESTACADA_YA_EN_CUERPO"
        else:
            rec["proposal"] = "REEMPLAZAR_CON_DESTACADA"

    # CSV: one row per post
    fieldnames = [
        "slug",
        "year",
        "broken_urls",
        "n_broken",
        "featured_image",
        "featured_in_static",
        "featured_in_www",
        "featured_already_in_body",
        "featured_is_broken_url",
        "featured_usable",
        "proposal",
        "broken_reasons",
    ]
    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for rec in sorted(affected, key=lambda r: (r["year"] or "9999", r["slug"])):
            reasons = []
            for u in rec["broken_urls"]:
                reasons.append(f"{u} [{checks[u]['reason']}]")
            w.writerow(
                {
                    "slug": rec["slug"],
                    "year": rec["year"],
                    "broken_urls": " | ".join(rec["broken_urls"]),
                    "n_broken": len(rec["broken_urls"]),
                    "featured_image": rec["featured_image"],
                    "featured_in_static": rec["featured_in_static"],
                    "featured_in_www": rec["featured_in_www"],
                    "featured_already_in_body": rec["featured_already_in_body"],
                    "featured_is_broken_url": rec["featured_is_broken_url"],
                    "featured_usable": rec["featured_usable"],
                    "proposal": rec["proposal"],
                    "broken_reasons": " | ".join(reasons),
                }
            )

    # stats
    n_affected = len(affected)
    n_usable = sum(1 for r in affected if r["featured_usable"])
    n_sin = sum(1 for r in affected if r["proposal"] == "SIN DESTACADA")
    n_replace = sum(1 for r in affected if r["proposal"] == "REEMPLAZAR_CON_DESTACADA")
    n_quitar = sum(1 for r in affected if r["proposal"] == "QUITAR_ROTA_DESTACADA_YA_EN_CUERPO")

    host_unique = Counter()
    host_occ = Counter()
    host_posts = defaultdict(set)
    for rec in affected:
        hosts_here = set()
        for u in rec["broken_urls"]:
            host, _ = parse_host_path(u)
            host = host or "(sin host)"
            host_occ[host] += 1
            hosts_here.add(host)
            host_posts[host].add(rec["slug"])
        # unique broken urls per host
    for u in broken_urls_set:
        host, _ = parse_host_path(u)
        host_unique[host or "(sin host)"] += 1

    # working externals
    n_working = len(working_urls)
    n_working_occ = sum(1 for _, u in external_occurrences if u in checks and checks[u]["ok"])
    n_ext_unique = len(unique_ext)
    n_ext_occ = len(external_occurrences)
    n_posts_with_ext = len({s for s, _ in external_occurrences})

    # markdown report
    lines = []
    lines.append("# Imágenes externas rotas en posts de estrafalarius")
    lines.append("")
    lines.append("Solo reporte; no se modificó ningún archivo de contenido.")
    lines.append("")
    lines.append("## Resumen")
    lines.append("")
    lines.append(f"- Posts revisados: {len(posts)}")
    lines.append(f"- Posts con al menos una imagen externa (`![]()` o `<img src>` fuera de estrafalarius.com, `/wp-content/` y `/fonts/`): {n_posts_with_ext}")
    lines.append(f"- Imágenes externas únicas: {n_ext_unique} ({n_ext_occ} apariciones)")
    lines.append(f"- Imágenes externas que **siguen funcionando**: **{n_working}** únicas ({n_working_occ} apariciones)")
    lines.append(f"- Imágenes externas **rotas**: {len(broken_urls_set)} únicas")
    lines.append(f"- **Posts afectados** (con al menos una imagen rota): **{n_affected}**")
    lines.append(f"- Posts afectados con **destacada usable** (existe en `static/` o en www, y no es ella misma una URL rota): **{n_usable}**")
    lines.append(f"  - Propuesta REEMPLAZAR_CON_DESTACADA: {n_replace}")
    lines.append(f"  - Propuesta QUITAR_ROTA_DESTACADA_YA_EN_CUERPO (la destacada ya aparece en el cuerpo; basta quitar la rota, no duplicarla): {n_quitar}")
    lines.append(f"- Posts afectados **SIN DESTACADA** usable: **{n_sin}**")
    lines.append("")
    lines.append("## Top hosts muertos")
    lines.append("")
    lines.append("| Host | URLs únicas rotas | Apariciones | Posts |")
    lines.append("|---|---:|---:|---:|")
    for host, nuniq in host_unique.most_common():
        lines.append(
            f"| {host} | {nuniq} | {host_occ[host]} | {len(host_posts[host])} |"
        )
    lines.append("")
    lines.append("## Criterio")
    lines.append("")
    lines.append("Se consideró rota una URL si el HEAD o, si hacía falta, el GET (timeout 8s) devolvía 4xx/5xx, error de DNS o conexión, timeout, o HTML en lugar de una imagen.")
    lines.append("")
    lines.append("Una destacada se considera usable si el archivo existe en `hugo-redesign/static/` o responde como imagen en `https://www.estrafalarius.com`, y no coincide con una de las URLs rotas del cuerpo.")
    lines.append("")
    lines.append(f"CSV: `{CSV_PATH}`")
    lines.append("")

    # list posts SIN DESTACADA and usable, compact
    lines.append("## Posts SIN DESTACADA usable")
    lines.append("")
    sin = [r for r in affected if r["proposal"] == "SIN DESTACADA"]
    if not sin:
        lines.append("(ninguno)")
    else:
        lines.append("| slug | año | URLs rotas | featured_image |")
        lines.append("|---|---|---|---|")
        for r in sorted(sin, key=lambda x: (x["year"] or "9999", x["slug"])):
            urls = "<br>".join(r["broken_urls"])
            feat = r["featured_image"] or "—"
            reason = []
            if not r["featured_image"]:
                reason.append("sin campo")
            elif r["featured_is_broken_url"]:
                reason.append("destacada es la URL rota")
            elif not r["featured_in_static"] and not r["featured_in_www"]:
                reason.append("no está en static ni en www")
            feat_disp = feat if feat == "—" else f"`{feat}` ({', '.join(reason) or 'no usable'})"
            lines.append(f"| `{r['slug']}` | {r['year']} | {urls} | {feat_disp} |")
    lines.append("")
    lines.append("## Posts con destacada usable")
    lines.append("")
    yes = [r for r in affected if r["featured_usable"]]
    if not yes:
        lines.append("(ninguno)")
    else:
        lines.append("| slug | año | propuesta | URLs rotas | featured_image |")
        lines.append("|---|---|---|---|---|")
        for r in sorted(yes, key=lambda x: (x["year"] or "9999", x["slug"])):
            urls = "<br>".join(r["broken_urls"])
            lines.append(
                f"| `{r['slug']}` | {r['year']} | {r['proposal']} | {urls} | `{r['featured_image']}` |"
            )
    lines.append("")

    if working_urls:
        lines.append("## Imágenes externas que siguen funcionando")
        lines.append("")
        for u in working_urls:
            lines.append(f"- {u} — {checks[u]['reason']}")
        lines.append("")

    MD_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {CSV_PATH}", flush=True)
    print(f"Wrote {MD_PATH}", flush=True)
    print("---NUMBERS---", flush=True)
    print(f"posts_reviewed={len(posts)}", flush=True)
    print(f"posts_with_external={n_posts_with_ext}", flush=True)
    print(f"external_unique={n_ext_unique}", flush=True)
    print(f"external_occurrences={n_ext_occ}", flush=True)
    print(f"working_unique={n_working}", flush=True)
    print(f"working_occurrences={n_working_occ}", flush=True)
    print(f"broken_unique={len(broken_urls_set)}", flush=True)
    print(f"posts_affected={n_affected}", flush=True)
    print(f"with_usable_featured={n_usable}", flush=True)
    print(f"replace={n_replace}", flush=True)
    print(f"remove_only={n_quitar}", flush=True)
    print(f"sin_destacada={n_sin}", flush=True)
    print("hosts:", flush=True)
    for host, nuniq in host_unique.most_common():
        print(f"  {host}\tunique={nuniq}\tocc={host_occ[host]}\tposts={len(host_posts[host])}", flush=True)


if __name__ == "__main__":
    main()
