# Migration tools

One-time scripts used in December 2026 to convert the WordPress site to Hugo
and to tidy the redesign. They are kept here so the process is reproducible.
They are not needed to build or serve the site.

The original WordPress mysqldump is **not** in this repository. It contained
comment emails and IP addresses. Imported comments in `data/comments/` keep
only public fields: name, website, date, and text.

To re-run the conversion against a local dump:

```bash
export WP_DUMP=/path/to/wordpress.sql.gz
export WP_SITE_FILES=/path/to/wp-content   # optional, for image existence checks
export HUGO_DIR=/path/to/this/repo
python3 tools/convert.py
python3 tools/gen_archives.py
python3 tools/sanitize_comments.py
python3 tools/gen_redirects.py   # after a Hugo build, writes static/_redirects
```

`tag_video_posts.py` runs from `./build.sh` and adds video front matter for
click-to-play facades. `clean_format.py` was used to normalize paragraph
markup after the conversion. The two `*broken*images*.py` scripts audit and
fix featured images that pointed at dead external hosts.
