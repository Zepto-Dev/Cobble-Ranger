"""Turns curseforge/description.md into curseforge/description.html (for CurseForge's WYSIWYG source view), centring
image-only paragraphs. With --preview OUT it also writes a local preview page that loads the images from disk.

Run from the repository root: python3 tools/curseforge_html.py [--preview /tmp/preview.html]
Needs the `markdown` package (pip install markdown).
"""
import argparse
import os
import re

import markdown

RAW = "https://raw.githubusercontent.com/Zepto-Dev/Cobblemon-Ranger/main/curseforge/"


def build():
    html = markdown.markdown(open("curseforge/description.md", encoding="utf-8").read(), extensions=["tables"])
    html = re.sub(r'<p>((?:\s*(?:<a [^>]*>)?<img [^>]*>(?:</a>)?\s*)+)</p>', r'<p style="text-align: center;">\1</p>', html)
    html = re.sub(r'<img alt="([^"]*)" src="(' + re.escape(RAW) + r'[^"]*)" />', r'<img alt="\1" src="\2" style="max-width: 100%;" />', html)
    return html


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    html = build()
    open("curseforge/description.html", "w", encoding="utf-8").write(html + "\n")
    if a.preview:
        local = html.replace(RAW, "file://" + os.path.abspath("curseforge") + "/")
        open(a.preview, "w", encoding="utf-8").write(
            '<!doctype html><meta charset=utf-8><style>body{background:#1b1b1f;color:#d6d6d9;font:15px/1.6 Arial,'
            'sans-serif;margin:0}.w{max-width:900px;margin:0 auto;padding:24px;background:#24242a}img{max-width:100%;'
            'image-rendering:pixelated}a{color:#f16436}table{border-collapse:collapse;margin:12px 0;width:100%}td,th{'
            'border:1px solid #3a3a42;padding:6px 10px;text-align:left}th{background:#2e2e36}code{background:#33333b;'
            'padding:1px 4px}</style><div class=w>' + local + '</div>')


if __name__ == "__main__":
    main()
