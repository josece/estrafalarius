"""Load tables from a WordPress mysqldump (not included in this repo).

The original dump contained comment emails and IP addresses, so it stays
out of the public repository. Point WP_DUMP at a local .sql or .sql.gz
if you need to re-run the one-time conversion scripts.
"""
import os, sys
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sqldump import load_tables, dicts

_T = None

def dump_path():
    p = os.environ.get('WP_DUMP')
    if not p:
        raise SystemExit(
            'Set WP_DUMP to a mysqldump .sql or .sql.gz path. '
            'The original WordPress dump is not in this repository.'
        )
    return p

def T():
    global _T
    if _T is None:
        _T = load_tables(dump_path())
    return _T

def rows(name):
    return dicts(T()[name])

def meta_map():
    m = defaultdict(dict)
    for r in rows('vkqkd_postmeta'):
        m[r['post_id']][r['meta_key']] = r['meta_value']
    return m
