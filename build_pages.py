#!/usr/bin/env python3
"""Make River's pages for search engines, from index.html.

Run from the river folder after any change to index.html (build_feed.py runs it for you):

    python3 build_pages.py

River is one page whose texts open at addresses like river.yoso.one/#t18.
Search engines ignore everything after '#', so on their own they see one page and
none of the texts. This script gives every text, in every language, a real address:

    /t/18/        English        /ja/t/18/   Japanese        /fr/t/18/   French
    /about/       About          /ja/        Japanese home   /fr/        French home

Each one is a copy of index.html that opens straight at that text, with the text
already written into the page, its own title, description, link previews
(Open Graph) and the links between the three languages (hreflang). For readers it
works exactly like the home page. It also:

  - writes the same kind of head and a plain list of the texts into index.html,
    between the <!-- seo --> and <!-- prerender --> marks (never edit inside them);
  - writes sitemap.xml, the list of every address for search engines;
  - writes 404.html, which sends readers of a missing address (a deleted text) to the home page.

The folders t/, ja/, fr/ and about/ are made by this script: never edit them by hand.
A text with no Japanese or French translation yet gets no page in that language.
No extra software is needed.
"""
import json
import re
import shutil
from html import escape
from pathlib import Path

SITE = "https://river.yoso.one"
HERE = Path(__file__).resolve().parent
LANGS = ("en", "ja", "fr")
PREFIX = {"en": "", "ja": "/ja", "fr": "/fr"}
LOCALE = {"en": "en_GB", "ja": "ja_JP", "fr": "fr_FR"}
MADE = ("t", "ja", "fr", "about")          # folders this script owns
IMAGE = SITE + "/about.jpg"                 # link-preview picture (640 x 800)
AUTHOR = {"@type": "Person", "name": "Yoso", "url": "https://hub.yoso.one",
          "sameAs": ["https://hub.yoso.one", "https://one.yoso.one"]}
SEO = re.compile(r"<!-- seo: made by build_pages\.py -->.*?<!-- /seo -->", re.S)
PRE = re.compile(r"<!-- prerender: made by build_pages\.py -->.*?<!-- /prerender -->", re.S)

STRING = r'"((?:[^"\\]|\\.)*)"'
KEYVAL = re.compile(r"\{|\}|(\w+)\s*:\s*(" + STRING + r"|-?\d+)")


def js_string(s):
    return json.loads('"' + s + '"')


def block(html, start, end):
    i = html.index(start)
    return html[i:html.index(end, i)]


def objects(src):
    """The {key:"value", …} objects in a piece of JavaScript, in order."""
    out, cur = [], None
    for m in KEYVAL.finditer(src):
        tok = m.group(0)
        if tok == "{":
            cur = {}
        elif tok == "}":
            if cur is not None:
                out.append(cur)
            cur = None
        elif cur is not None:
            v = m.group(2)
            cur[m.group(1)] = js_string(v[1:-1]) if v.startswith('"') else int(v)
    return out


def read_site(html):
    texts = objects(block(html, "const TEXTS = [", "\n];"))
    if not texts:
        raise SystemExit("No texts found in index.html")
    fr = json.loads(re.search(r"^const FR = (\{.*\});$", html, re.M).group(1))
    ui_src = block(html, "const UI = {", "\n};")
    ui = {}
    for lang in ("en", "ja"):
        part = ui_src[ui_src.index(f"  {lang}: {{"):]
        ui[lang] = objects(part)[0]
    ui["fr"] = json.loads(re.search(r"^UI\.fr = (\{.*\});$", html, re.M).group(1))
    return texts, fr, ui


def title_of(x, lang, fr):
    if lang == "ja":
        return x.get("tj")
    if lang == "fr":
        return fr[str(x["n"])][0] if str(x["n"]) in fr else None
    return x["t"]


def verse_of(x, lang, fr):
    if lang == "ja":
        return x.get("vj")
    if lang == "fr":
        return fr[str(x["n"])][1] if str(x["n"]) in fr else None
    return x["v"]


def size_class(v):
    w = max(sum(2 if re.match(r"[　-鿿＀-￯]", c) else 1 for c in l) for l in v.split("\n"))
    return " longer" if w > 80 else " long" if w > 55 else ""


def verse_html(v):
    return "".join('<span class="stanza" style="display:block">'
                   + "".join(f'<span class="line">{escape(l)}</span>' for l in st.split("\n"))
                   + "</span>" for st in re.split(r"\n\s*\n", v))


def describe(v, limit=155, sep=" "):
    d = sep.join(l.strip() for l in v.split("\n") if l.strip())
    return d if len(d) <= limit else d[: limit - 1].rstrip() + "…"


def url(lang, route):
    path = {"home": "/", "about": "/about/"}.get(route) or f"/t/{route[1:]}/"
    return SITE + PREFIX[lang] + path


def head(page):
    """The <!-- seo --> block for one page."""
    lang, route = page["lang"], page["route"]
    tags = [f'<link rel="canonical" href="{page["url"]}">']
    for alt in page["alts"]:
        tags.append(f'<link rel="alternate" hreflang="{alt}" href="{url(alt, route)}">')
    tags.append(f'<link rel="alternate" hreflang="x-default" href="{url("en", route)}">')
    tags += [
        '<meta name="author" content="Yoso">',
        '<meta property="og:site_name" content="River 川">',
        f'<meta property="og:type" content="{"article" if route.startswith("t") else "website"}">',
        f'<meta property="og:title" content="{escape(page["title"])}">',
        f'<meta property="og:description" content="{escape(page["desc"])}">',
        f'<meta property="og:url" content="{page["url"]}">',
        f'<meta property="og:locale" content="{LOCALE[lang]}">',
        *[f'<meta property="og:locale:alternate" content="{LOCALE[a]}">' for a in page["alts"] if a != lang],
        f'<meta property="og:image" content="{IMAGE}">',
        '<meta property="og:image:width" content="640">',
        '<meta property="og:image:height" content="800">',
        f'<meta property="og:image:alt" content="{escape(page["image_alt"])}">',
        '<meta name="twitter:card" content="summary">',
        '<script type="application/ld+json">' + json.dumps(page["ld"], ensure_ascii=False).replace("</", "<\\/") + "</script>",
        # Readers with JavaScript get the page drawn by the script; the written-in copy is for search engines and readers without it.
        '<script>document.documentElement.classList.add("js")</script>',
        "<style>.js .pre{display:none}</style>",
    ]
    return "<!-- seo: made by build_pages.py -->\n" + "\n".join(tags) + "\n<!-- /seo -->"


def site_ld(lang, ui):
    return {"@type": "WebSite", "@id": SITE + "/#site", "name": "River 川", "url": SITE + "/",
            "description": ui["en"]["intro"], "inLanguage": list(LANGS), "author": AUTHOR}


def build():
    html = (HERE / "index.html").read_text(encoding="utf-8")
    if not SEO.search(html) or not PRE.search(html):
        raise SystemExit("index.html has lost its <!-- seo --> or <!-- prerender --> marks")
    texts, fr, ui = read_site(html)
    has = {(x["n"], l) for x in texts for l in LANGS if title_of(x, l, fr) and verse_of(x, l, fr)}
    pages = []

    for lang in LANGS:
        u = ui[lang]
        shown = [x for x in texts if (x["n"], lang) in has]
        # Home
        items = "".join(f'<li><a href="{url(lang, "t" + str(x["n"]))}"><span class="t">{escape(title_of(x, lang, fr))}</span></a></li>'
                        for x in shown)
        pages.append(dict(lang=lang, route="home", alts=LANGS, title="River 川", desc=u["intro"],
                          image_alt=u["aboutAlt"],
                          body=f'<h1 class="vh">River 川</h1><p class="vh">{escape(u["intro"])}</p>'
                               f'<h2 class="read-h">{escape({"en": "Read now", "ja": "今すぐ読む", "fr": "Lire maintenant"}[lang])}</h2>'
                               f'<ol class="index">{items}</ol>'
                               f'<p><a href="{url(lang, "about")}">{escape(u["aboutTitle"])}</a></p>',
                          ld={"@context": "https://schema.org", "@graph": [site_ld(lang, ui), {
                              "@type": "CollectionPage", "url": url(lang, "home"), "name": "River 川",
                              "description": u["intro"], "inLanguage": lang, "isPartOf": {"@id": SITE + "/#site"},
                              "hasPart": [{"@type": "CreativeWork", "name": title_of(x, lang, fr),
                                           "url": url(lang, "t" + str(x["n"]))} for x in shown]}]}))
        # About
        paras = "".join(f"<p>{escape(t)}</p>" for t in re.split(r"\n\s*\n", u["aboutText"]))
        pages.append(dict(lang=lang, route="about", alts=LANGS, title=u["aboutTitle"] + " · River 川",
                          desc=describe(u["aboutText"]), image_alt=u["aboutAlt"],
                          body=f'<section class="about"><figure><img src="about.jpg" alt="{escape(u["aboutAlt"])}"'
                               f' width="640" height="800"><figcaption>{escape(u["place"])}<br>{escape(u["credit"])}</figcaption></figure>'
                               f'<div class="copy"><h1>{escape(u["aboutTitle"])}</h1>{paras}<p>Yoso</p>'
                               f'<p><a href="{url(lang, "home")}">{escape({"en": "Read the texts", "ja": "言葉を読む", "fr": "Lire les textes"}[lang])}</a></p></div></section>',
                          ld={"@context": "https://schema.org", "@graph": [site_ld(lang, ui), {
                              "@type": "AboutPage", "url": url(lang, "about"), "name": u["aboutTitle"],
                              "inLanguage": lang, "isPartOf": {"@id": SITE + "/#site"}, "about": AUTHOR}]}))
        # Texts
        for i, x in enumerate(shown):
            prev, nxt = shown[i - 1], shown[(i + 1) % len(shown)]
            t, v, route = title_of(x, lang, fr), verse_of(x, lang, fr), "t" + str(x["n"])
            work = {"@type": "CreativeWork", "name": t, "text": v, "url": url(lang, route), "inLanguage": lang,
                    "author": AUTHOR, "isPartOf": {"@id": SITE + "/#site"}}
            if lang != "en":
                work["translationOfWork"] = {"@type": "CreativeWork", "name": x["t"], "url": url("en", route), "inLanguage": "en"}
            pages.append(dict(lang=lang, route=route, alts=[l for l in LANGS if (x["n"], l) in has],
                              title=t + " · River 川", desc=describe(v, sep="") if lang == "ja" else describe(v + " — Yoso"),
                              image_alt=ui[lang]["aboutAlt"],
                              body=f'<article class="piece"><h1 class="vh">{escape(t)}</h1><div class="piece-inner">'
                                   f'<p class="verse{size_class(v)}">{verse_html(v)}</p><p class="piece-sign">Yoso</p></div></article>'
                                   f'<nav class="pager"><a class="prev" href="{url(lang, "t" + str(prev["n"]))}">← {escape(title_of(prev, lang, fr))}</a>'
                                   f'<a class="mid" href="{url(lang, "home")}">↑ {escape(u["all"])}</a>'
                                   f'<a class="next" href="{url(lang, "t" + str(nxt["n"]))}">{escape(title_of(nxt, lang, fr))} →</a></nav>',
                              ld={"@context": "https://schema.org", "@graph": [site_ld(lang, ui), work]}))

    for p in pages:
        p["url"] = url(p["lang"], p["route"])

    # Clear the folders this script owns, then write every page
    for d in MADE:
        if (HERE / d).exists():
            shutil.rmtree(HERE / d)
    for p in pages:
        out = HERE / p["url"][len(SITE) + 1:] / "index.html"
        page = SEO.sub(lambda m: head(p), html, count=1)
        page = PRE.sub(lambda m: f'<!-- prerender: made by build_pages.py --><div class="pre">{p["body"]}</div><!-- /prerender -->', page, count=1)
        if out == HERE / "index.html":
            (HERE / "index.html").write_text(page, encoding="utf-8")
            continue
        page = re.sub(r'<meta name="description" content="[^"]*">',
                      lambda m: f'<meta name="description" content="{escape(p["desc"])}">', page, count=1)
        page = re.sub(r"<title>[^<]*</title>", lambda m: f"<title>{escape(p['title'])}</title>", page, count=1)
        attrs = f' data-route="{p["route"]}"' if p["route"] != "home" else ""
        if p["lang"] != "en":
            attrs += f' data-page-lang="{p["lang"]}"'
        page = page.replace('<html lang="en">', f'<html lang="{p["lang"]}"{attrs}>', 1)
        # Files and images are found from the site's root, as on the home page
        page = page.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<base href="/">', 1)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, encoding="utf-8")

    # 404.html: GitHub Pages shows it for any address that does not exist (a deleted text,
    # a mistyped link). It sends the reader to the River home in the same language; without
    # JavaScript it simply shows the home page.
    home = (HERE / "index.html").read_text(encoding="utf-8")
    lost = SEO.sub(lambda m: "<!-- seo: made by build_pages.py -->\n"
                   '<meta name="robots" content="noindex">\n'
                   "<script>location.replace((/^\\/(ja|fr)(\\/|$)/.exec(location.pathname) || ['/'])[0].replace(/\\/?$/, '/'))</script>\n"
                   "<!-- /seo -->", home, count=1)
    lost = lost.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<base href="/">', 1)
    (HERE / "404.html").write_text(lost, encoding="utf-8")

    # sitemap.xml
    by_route = {}
    for p in pages:
        by_route.setdefault(p["route"], []).append(p)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for p in pages:
        lines.append(f"  <url>\n    <loc>{p['url']}</loc>")
        for q in by_route[p["route"]]:
            lines.append(f'    <xhtml:link rel="alternate" hreflang="{q["lang"]}" href="{q["url"]}"/>')
        lines.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{url("en", p["route"])}"/>\n  </url>')
    lines.append("</urlset>\n")
    (HERE / "sitemap.xml").write_text("\n".join(lines), encoding="utf-8")
    print(f"Made {len(pages)} pages and sitemap.xml.")


if __name__ == "__main__":
    build()
