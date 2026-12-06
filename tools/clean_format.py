#!/usr/bin/env python3
"""Limpieza mecánica y determinista del formato (sobre todo párrafos)
en posts Hugo migrados de WordPress.

No cambia palabras, front matter, URLs, imágenes, embeds, shortcodes,
bloques de código ni tablas. Es idempotente.

Uso:
  clean_format.py --dry-run [--diff-dir DIR] [ARCHIVO ...]
  clean_format.py --apply ARCHIVO [ARCHIVO ...]
  clean_format.py --dry-run --all [--diff-dir DIR]
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POSTS_DIR = ROOT / "content" / "posts"
BACKUP_FORMATTED = ROOT / "work" / "backup-formato"
ALWAYS_EXCLUDE = {
    "el-arbol-de-las-lenguas-en-espanol.md",
    "_index.md",
}

# --- protección de regiones que no se tocan ---

_PROTECT = [
    re.compile(r"```.*?```", re.S),
    re.compile(r"<pre\b[^>]*>.*?</pre>", re.I | re.S),
    re.compile(r"<code\b[^>]*>.*?</code>", re.I | re.S),
    re.compile(r"<table\b[^>]*>.*?</table>", re.I | re.S),
    re.compile(r"<iframe\b[^>]*>.*?</iframe>", re.I | re.S),
    re.compile(r"<script\b[^>]*>.*?</script>", re.I | re.S),
    re.compile(r"<style\b[^>]*>.*?</style>", re.I | re.S),
    re.compile(r"<!--.*?-->", re.S),
    re.compile(r"{{[{%].*?[%}]}}", re.S),
    re.compile(
        r"<div\b[^>]*class=[\"'][^\"']*\bvideo\b[^\"']*[\"'][^>]*>.*?</div>",
        re.I | re.S,
    ),
    # shortcodes WP conocidos (no confundir con enlaces markdown [t](url))
    re.compile(
        r"\[(?:gallery|caption|embed|video|audio|playlist|youtube|vimeo|podcast|googlemaps|wp_\w+)(?:\s[^\]]*)?\]"
        r"(?:.*?\[/(?:gallery|caption|embed|video|audio|playlist|youtube|vimeo|podcast|googlemaps|wp_\w+)\])?",
        re.I | re.S,
    ),
]

_PLACE = "@@PROT{0}@@"
_PLACE_RE = re.compile(r"@@PROT(\d+)@@")

# --- listas / estructura markdown ---

_LIST_ITEM = re.compile(r"^\s{0,3}([-*+]|\d+[.)])\s+")
_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+")
_QUOTE = re.compile(r"^\s{0,3}>")
_TABLE_ROW = re.compile(r"^\s*\|")
_HR = re.compile(r"^\s{0,3}([-*_])(?:\s*\1){2,}\s*$")
_IMAGE = re.compile(r"^\s*!\[[^\]]*\]\(")
_HTML_LINE = re.compile(r"^\s*</?[a-zA-Z]")
# línea tipo **------** de actualizaciones
_BOLD_RULE = re.compile(r"^\s*\*{2}[*\-=—–\s]+\*{2}\s*$")

# abreviaciones (la palabra justo antes de un punto)
_ABBREV = {
    "sr", "sra", "srta", "dr", "dra", "prof", "lic", "ing", "arq", "mtro", "mtra",
    "etc", "vs", "cf", "ej", "ie", "eg", "am", "pm", "vol", "art", "cap", "pag",
    "pág", "pp", "inc", "ltd", "corp", "sa", "sl", "cv", "no", "nos", "av", "avd",
    "ud", "uds", "vd", "mr", "mrs", "ms", "st", "aprox", "ca", "tel", "apdo",
    "km", "kg", "cm", "mm", "núm", "num", "op", "ed", "pág", "col", "fig",
    "ee.uu", "e.u.a", "u.s.a", "u.s", "p.ej", "s.a", "s.l", "c.v", "d.c",
    "a.m", "p.m", "n.º", "n.o",
}

_SENT_END = re.compile(
    r"([.?!…]|\.{3}|…)"
    r"([\"»”'])?"
    r"(\s+)"
    r"(?=[¿¡A-ZÁÉÍÓÚÜÑ0-9])"
)

_NBSP = re.compile(r"&nbsp;|&#160;|&#xA0;|\xa0", re.I)
_BR = re.compile(r"(?:<br\s*/?>\s*)+", re.I)
_EMPTY_P = re.compile(r"<p\b[^>]*>\s*(?:&nbsp;|&#160;|\xa0|\s)*</p>", re.I)
_P_TAG_OPEN = re.compile(r"<p\b[^>]*>", re.I)
_P_TAG_CLOSE = re.compile(r"</p>", re.I)
_BARE_SPAN_OPEN = re.compile(r"<span>", re.I)
_BARE_SPAN_CLOSE = re.compile(r"</span>", re.I)
_WP_DIV_OPEN = re.compile(
    r"<div\b[^>]*class=[\"'][^\"']*\bwp-block-[\w-]+[^\"']*[\"'][^>]*>", re.I
)
_WP_DIV_CLOSE = re.compile(r"</div>", re.I)
_MULTI_SPACE = re.compile(r"(?<=\S)[^\S\n]{2,}")
_TRAIL_MD_BR = re.compile(r"[ \t]{2,}\n")


def default_excludes() -> set[str]:
    names = set(ALWAYS_EXCLUDE)
    if BACKUP_FORMATTED.is_dir():
        names.update(p.name for p in BACKUP_FORMATTED.glob("*.md"))
    return names


def split_front_matter(text: str) -> tuple[str, str]:
    if not text.startswith("---"):
        return "", text
    # cierre del front matter: \n--- al inicio de línea
    m = re.search(r"\n---[ \t]*\n", text[3:])
    if not m:
        # posible cierre al final sin newline extra
        m2 = re.search(r"\n---[ \t]*\s*$", text[3:])
        if not m2:
            return "", text
        end = 3 + m2.end()
        return text[:end], ""
    end = 3 + m.end()
    return text[:end], text[end:]


def _protect(text: str) -> tuple[str, list[str]]:
    chunks: list[str] = []

    def repl(m: re.Match) -> str:
        chunks.append(m.group(0))
        return _PLACE.format(len(chunks) - 1)

    for pat in _PROTECT:
        text = pat.sub(repl, text)
    return text, chunks


def _restore(text: str, chunks: list[str]) -> str:
    def repl(m: re.Match) -> str:
        i = int(m.group(1))
        return chunks[i] if 0 <= i < len(chunks) else m.group(0)

    # varias pasadas por si un placeholder quedó anidado (no debería)
    for _ in range(3):
        nxt = _PLACE_RE.sub(repl, text)
        if nxt == text:
            break
        text = nxt
    return text


def _is_list_item(line: str) -> bool:
    return bool(_LIST_ITEM.match(line))


def _is_structural(line: str) -> bool:
    s = line.strip()
    if not s:
        return True
    return bool(
        _LIST_ITEM.match(line)
        or _HEADING.match(line)
        or _QUOTE.match(line)
        or _TABLE_ROW.match(line)
        or _HR.match(s)
        or _BOLD_RULE.match(s)
        or _IMAGE.match(line)
        or _HTML_LINE.match(line)
        or s.startswith("@@PROT")
    )


def _unwrap_wp_divs(text: str) -> str:
    # Quita wrappers wp-block-* no anidados de forma iterativa
    prev = None
    while prev != text:
        prev = text
        text = re.sub(
            r"<div\b[^>]*class=[\"'][^\"']*\bwp-block-[\w-]+[^\"']*[\"'][^>]*>"
            r"(.*?)"
            r"</div>",
            r"\1",
            text,
            flags=re.I | re.S,
        )
    return text


def _word_before_period(text: str, period_idx: int) -> str:
    i = period_idx - 1
    while i >= 0 and text[i] in "\"»”')":
        i -= 1
    end = i + 1
    while i >= 0 and text[i] not in " \t\n":
        i -= 1
    return text[i + 1 : end].strip().lower().rstrip(".")


def _should_split_sentence(text: str, punct_start: int, punct: str) -> bool:
    if punct not in (".", "…") and punct != "...":
        return True  # ? ! siempre cortan
    word = _word_before_period(text, punct_start)
    if not word:
        return True
    if word in _ABBREV:
        return False
    # inicial tipo "J." o "A."
    if re.fullmatch(r"[a-záéíóúüñ]", word):
        return False
    # EE.UU / S.A / C.V ya cubiertos; también "EE.UU." como "ee.uu"
    if word.replace(".", "") in {a.replace(".", "") for a in _ABBREV}:
        return False
    return True


def _split_sentences(para: str) -> list[str]:
    """Parte un párrafo en oraciones, conservando el texto intacto."""
    parts: list[str] = []
    start = 0
    for m in _SENT_END.finditer(para):
        if not _should_split_sentence(para, m.start(1), m.group(1)):
            continue
        end = m.end(2) if m.group(2) else m.end(1)
        sent = para[start:end].strip()
        if sent:
            parts.append(sent)
        start = m.end()  # salta el whitespace del grupo 3
    rest = para[start:].strip()
    if rest:
        parts.append(rest)
    return parts or ([para.strip()] if para.strip() else [])


def _regroup_sentences(sentences: list[str], every: int = 4) -> list[str]:
    """Agrupa de a 3-4 oraciones. Si sobra 1, la última tanda absorbe 5 o usa 3+3."""
    n = len(sentences)
    if n <= 4:
        return [" ".join(sentences)]
    # Preferir grupos de 4; si el resto es 1, hacer el penúltimo de 3 y último de 4,
    # o si n==5: 3+2; n==6: 3+3; n==7: 4+3; n==9: 3+3+3
    groups: list[str] = []
    i = 0
    while i < n:
        left = n - i
        if left <= 4:
            take = left
        elif left == 5:
            take = 3  # 3+2
        elif left == 6:
            take = 3  # 3+3
        else:
            take = 4
        groups.append(" ".join(sentences[i : i + take]))
        i += take
    return groups


def _should_sentence_split(para: str) -> bool:
    s = para.strip()
    if not s:
        return False
    # no partir bloques estructurales
    first = s.split("\n", 1)[0]
    if _is_structural(first) or _is_list_item(first):
        return False
    if any(_is_list_item(ln) for ln in s.split("\n")):
        return False
    if s.startswith("@@PROT") or "<" in s[:80] and re.match(r"<[a-zA-Z]", s):
        return False
    # muy corto
    if len(s) < 400:
        return False
    return True


def _paragraphize_newlines(text: str) -> str:
    """Líneas de prosa separadas por un solo salto → párrafos (línea en blanco).

    Conserva listas, citas y demás estructura con saltos simples.
    """
    lines = text.split("\n")
    out: list[str] = []
    for i, line in enumerate(lines):
        if i == 0:
            out.append(line)
            continue
        prev = lines[i - 1]
        if prev.strip() == "" or line.strip() == "":
            out.append(line)
            continue
        # lista seguida de lista (o continuación indentada)
        if _is_list_item(prev) and (_is_list_item(line) or line.startswith("    ")):
            out.append(line)
            continue
        if _QUOTE.match(prev) and _QUOTE.match(line):
            out.append(line)
            continue
        if _TABLE_ROW.match(prev) and _TABLE_ROW.match(line):
            out.append(line)
            continue
        # prosa o cambio de bloque → párrafo
        if out and out[-1] != "":
            out.append("")
        out.append(line)
    return "\n".join(out)


def _split_long_paragraphs(text: str) -> str:
    blocks = re.split(r"\n{2,}", text)
    new_blocks: list[str] = []
    for block in blocks:
        raw = block.strip("\n")
        if not _should_sentence_split(raw):
            new_blocks.append(raw)
            continue
        sentences = _split_sentences(raw)
        if len(sentences) < 5 and len(raw) < 800:
            new_blocks.append(raw)
            continue
        if len(sentences) < 4:
            new_blocks.append(raw)
            continue
        new_blocks.extend(_regroup_sentences(sentences))
    return "\n\n".join(b for b in new_blocks if b is not None)


def clean_body(body: str) -> str:
    if not body:
        return body

    text, chunks = _protect(body)

    # entidades / espacios duros
    text = _NBSP.sub(" ", text)

    # wrappers inútiles
    text = _unwrap_wp_divs(text)
    text = _BARE_SPAN_OPEN.sub("", text)
    text = _BARE_SPAN_CLOSE.sub("", text)
    text = _EMPTY_P.sub("", text)
    # <p> con contenido → párrafo markdown
    text = _P_TAG_OPEN.sub("", text)
    text = _P_TAG_CLOSE.sub("\n\n", text)

    # <br> amontonados y cortes markdown de 2 espacios → salto
    text = _BR.sub("\n", text)
    text = _TRAIL_MD_BR.sub("\n", text)

    # espacios dobles (no toca la indentación al inicio de línea)
    text = _MULTI_SPACE.sub(" ", text)

    # recorta espacios al final de línea
    text = re.sub(r"[ \t]+\n", "\n", text)

    # colapsa 3+ saltos antes de paragraphize
    text = re.sub(r"\n{3,}", "\n\n", text)

    text = _paragraphize_newlines(text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = _split_long_paragraphs(text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    text = _restore(text, chunks)

    # Conserva el estilo original de salto al inicio/fin del cuerpo
    # (no tocar un post solo por añadir una línea en blanco tras el front matter).
    lead_nl = body.startswith("\n")
    trail_nl = body.endswith("\n")
    text = text.strip("\n")
    if not text:
        return "\n" if (lead_nl or trail_nl) else ""
    if lead_nl:
        text = "\n" + text
    if trail_nl:
        text = text + "\n"
    return text


def clean_post(text: str) -> str:
    # normaliza newlines de archivo
    if "\r\n" in text:
        text = text.replace("\r\n", "\n")
    elif "\r" in text:
        text = text.replace("\r", "\n")
    fm, body = split_front_matter(text)
    return fm + clean_body(body)


def iter_posts(paths: list[Path] | None, all_posts: bool) -> list[Path]:
    exclude = default_excludes()
    if paths:
        return [p.resolve() for p in paths]
    if all_posts:
        return sorted(
            p for p in POSTS_DIR.glob("*.md") if p.name not in exclude
        )
    return []


def unified_diff(path: Path, original: str, cleaned: str) -> str:
    a = original.splitlines(keepends=True)
    b = cleaned.splitlines(keepends=True)
    return "".join(
        difflib.unified_diff(a, b, fromfile=str(path), tofile=str(path) + " (limpio)")
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="*", type=Path, help="Posts .md a procesar")
    ap.add_argument("--apply", action="store_true", help="Escribe los cambios")
    ap.add_argument("--dry-run", action="store_true", help="No escribe; muestra/guarda diffs")
    ap.add_argument("--all", action="store_true", help="Todos los posts (excepto ya formateados)")
    ap.add_argument("--diff-dir", type=Path, help="Carpeta donde guardar diffs en dry-run")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    if not args.apply and not args.dry_run:
        args.dry_run = True

    files = iter_posts(args.files or None, args.all)
    if not files:
        print("Nada que procesar. Pasa archivos o --all.", file=sys.stderr)
        return 2

    if args.diff_dir:
        args.diff_dir.mkdir(parents=True, exist_ok=True)

    changed = 0
    unchanged = 0
    errors = 0
    for path in files:
        try:
            original = path.read_text(encoding="utf-8")
        except Exception as e:
            print(f"ERROR leyendo {path}: {e}", file=sys.stderr)
            errors += 1
            continue
        cleaned = clean_post(original)
        # idempotencia: una segunda pasada no debe cambiar
        second = clean_post(cleaned)
        if second != cleaned:
            print(f"AVISO: no idempotente: {path}", file=sys.stderr)
        if cleaned == original:
            unchanged += 1
            continue
        changed += 1
        diff = unified_diff(path, original, cleaned)
        if args.dry_run:
            if args.diff_dir:
                out = args.diff_dir / (path.stem + ".diff")
                out.write_text(diff, encoding="utf-8")
            elif not args.quiet:
                sys.stdout.write(diff)
                if not diff.endswith("\n"):
                    sys.stdout.write("\n")
        elif args.apply:
            path.write_text(cleaned, encoding="utf-8")
            if not args.quiet:
                print(f"escrito {path}")

    print(f"cambiados={changed} iguales={unchanged} errores={errors} total={len(files)}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
