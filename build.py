#!/usr/bin/env python3
"""Crypto Friends static site builder.

Reads content/ (news, articles) and config/ (site, categories, ads),
writes a fully static site into docs/ (GitHub Pages: main /docs,
Cloudflare Pages: build command `python3 build.py`, output `docs`).

No dependencies beyond the Python 3 standard library.
Future CMS / AI agents only need to drop JSON files into content/.
"""
import html, json, os, re, shutil
from urllib.parse import quote
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "docs"
SITE = json.loads((ROOT / "config/site.json").read_text(encoding="utf-8"))
CATS = json.loads((ROOT / "config/categories.json").read_text(encoding="utf-8"))
ADS = json.loads((ROOT / "config/ads.json").read_text(encoding="utf-8"))
BASE = SITE["base_url"].rstrip("/")
e = html.escape

# ---------- helpers ----------
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
FA_MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
             "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]

def to_jalali(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400 + gd + g_d_m[gm - 1]
    jy = -1595 + 33 * (days // 12053); days %= 12053
    jy += 4 * (days // 1461); days %= 1461
    if days > 365:
        jy += (days - 1) // 365; days = (days - 1) % 365
    jm = 1 + days // 31 if days < 186 else 7 + (days - 186) // 30
    jd = 1 + (days % 31 if days < 186 else (days - 186) % 30)
    return jy, jm, jd

def fa_date(iso):
    y, m, d = map(int, iso.split("-"))
    jy, jm, jd = to_jalali(y, m, d)
    return f"{jd} {FA_MONTHS[jm-1]} {jy}".translate(FA_DIGITS)

def summary_of(item, n=160):
    text = " ".join(item["body"])
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "…"

def load(kind):
    items = []
    for f in sorted((ROOT / "content" / kind).glob("*.json")):
        it = json.loads(f.read_text(encoding="utf-8"))
        it["type"] = kind
        it.setdefault("summary", summary_of(it))
        it.setdefault("tags", [])
        it["url"] = f"{kind}/{it['slug']}/"
        it["image"] = it.get("image") or f"static/covers/{it['slug']}.svg"
        items.append(it)
    items.sort(key=lambda x: (x["date"], x.get("time", "")), reverse=True)
    return items

# ---------- generated cover art (until real photos are supplied) ----------
def cover_svg(item):
    c = CATS[item["category"]]["color"]
    seed = sum(map(ord, item["slug"]))
    pts = [((seed * (i + 3) * 37) % 1200, (seed * (i + 7) * 53) % 675) for i in range(16)]
    lines = "".join(f'<line x1="{pts[i][0]}" y1="{pts[i][1]}" x2="{pts[(i*5+3)%16][0]}" y2="{pts[(i*5+3)%16][1]}"/>' for i in range(16))
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="{4 + (x % 5)}"/>' for x, y in pts)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 675" preserveAspectRatio="xMidYMid slice">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#060b1c"/><stop offset="1" stop-color="#0b2a5c"/></linearGradient>
<radialGradient id="r" cx=".75" cy=".3" r=".7"><stop offset="0" stop-color="{c}" stop-opacity=".55"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient></defs>
<rect width="1200" height="675" fill="url(#g)"/><rect width="1200" height="675" fill="url(#r)"/>
<g stroke="#5fb6ff" stroke-opacity=".28" stroke-width="1.5">{lines}</g>
<g fill="#9fd4ff" fill-opacity=".8">{dots}</g>
<circle cx="900" cy="230" r="150" fill="none" stroke="{c}" stroke-opacity=".6" stroke-width="3"/>
<text x="900" y="275" text-anchor="middle" font-size="130">{item.get("emoji","📰")}</text>
</svg>'''

# ---------- partials ----------
ICON_SUN = '<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
ICON_MOON = '<svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>'
ICON_TG = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M21.9 4.3 18.6 19.8c-.2 1.1-.9 1.4-1.8.9l-5-3.7-2.4 2.3c-.3.3-.5.5-1 .5l.4-5.1 9.3-8.4c.4-.4-.1-.6-.6-.2L6 13.3 1.1 11.8c-1.1-.3-1.1-1.1.2-1.6L20.5 2.8c.9-.3 1.7.2 1.4 1.5z"/></svg>'
ICON_MENU = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 6h18M3 12h18M3 18h18"/></svg>'

def ad_slot(pos, r):
    a = ADS.get(pos, {})
    if not a.get("enabled"):
        return ""
    w, h = a["width"], a["height"]
    style = f'style="--w:{w}px;--ar:{w}/{h}"'
    if a.get("image"):
        mob = f'<source media="(max-width:720px)" srcset="{r}{e(a["mobile_image"])}">' if a.get("mobile_image") else ""
        img = f'<picture>{mob}<img src="{r}{e(a["image"])}" alt="{e(a.get("alt",""))}" width="{w}" height="{h}" loading="lazy"></picture>'
        inner = f'<a href="{e(a["link"])}" target="_blank" rel="sponsored noopener">{img}</a>' if a.get("link") else img
    else:
        inner = f'<div class="ad-ph">جایگاه تبلیغ · {w}×{h}'.translate(FA_DIGITS) + '</div>'
    return f'<aside class="ad-slot ad-{pos}" aria-label="تبلیغات" data-slot="{pos}"><div class="ad-wrap" {style}>{inner}<div class="ad-label">تبلیغات</div></div></aside>'

def header(r, active, breaking):
    nav = [("", "اخبار", "news"), ("archive/", "آرشیو", "archive"), ("articles/", "مقالات", "articles")]
    links = "".join(f'<a href="{r}{u}"{" aria-current=\"page\"" if k == active else ""}>{t}</a>' for u, t, k in nav)
    cats = "".join(f'<li><a href="{r}category/{k}/"><span class="dot" style="--c:{v["color"]}"></span>{e(v["name"])}</a></li>' for k, v in CATS.items())
    tg_btn = (f'<a class="icon-btn" href="{e(SITE["telegram_url"])}" target="_blank" rel="noopener" aria-label="کانال تلگرام">{ICON_TG}</a>' if SITE.get("telegram_url") else "")
    tick = ""
    if breaking:
        items = "".join(f'<a href="{r}{n["url"]}">{e(n["title"])}</a>' for n in breaking)
        tick = f'<div class="ticker"><div class="container"><span class="label">فوری</span><div class="items">{items}</div></div></div>'
    return f'''<a class="skip" href="#main">رفتن به محتوا</a>
<header class="site-header"><div class="container header-inner">
<a class="brand" href="{r}" aria-label="{e(SITE["name"])} — صفحهٔ اصلی"><img src="{r}static/img/logo-96.webp" width="48" height="48" alt="لوگوی {e(SITE["name"])}"><span class="brand-text"><b>{e(SITE["name"])}</b><small>{e(SITE["tagline"])}</small></span></a>
<nav class="nav" aria-label="منوی اصلی">{links}</nav>
<div class="header-actions">{tg_btn}<button class="icon-btn theme-toggle" type="button" aria-label="تغییر حالت شب و روز">{ICON_MOON}{ICON_SUN}</button>
<button class="icon-btn menu-btn" type="button" aria-label="منو" aria-expanded="false">{ICON_MENU}</button></div>
</div><div class="catbar"><div class="container"><ul>{cats}</ul></div></div></header>{tick}'''

def footer(r):
    cats = "".join(f'<li><a href="{r}category/{k}/">{e(v["name"])}</a></li>' for k, v in CATS.items())
    tg = f'<li><a href="{e(SITE["telegram_url"])}" rel="noopener">کانال تلگرام</a></li>' if SITE.get("telegram_url") else ""
    return f'''<footer class="site-footer"><div class="container"><div class="footer-grid">
<div><h4>{e(SITE["name"])}</h4><p>{e(SITE["description"])}</p></div>
<div><h4>دسته‌بندی‌ها</h4><ul>{cats}</ul></div>
<div><h4>بخش‌ها</h4><ul><li><a href="{r}">اخبار</a></li><li><a href="{r}archive/">آرشیو</a></li><li><a href="{r}articles/">مقالات</a></li><li><a href="{r}feed.xml">خوراک RSS</a></li>{tg}</ul></div>
</div><div class="copy">© {date.today().year} {e(SITE["name"])}</div></div></footer>'''.replace(str(date.today().year), str(date.today().year).translate(FA_DIGITS), 1)

def page(path, title, desc, body, active="news", og_type="website", image=None, schema=None, breaking=None, noindex=False):
    depth = path.count("/") if path else 0
    r = "../" * depth
    canon = f"{BASE}/{path}"
    full_title = title if title == SITE["name"] else f"{title} | {SITE['name']}"
    img = f"{BASE}/{image or 'static/img/og-default.jpg'}"
    ld = "".join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in (schema or []))
    robots = '<meta name="robots" content="noindex">' if noindex else '<meta name="robots" content="index,follow,max-image-preview:large">'
    doc = f'''<!doctype html>
<html lang="fa" dir="rtl" data-theme="light">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<script>(function(){{try{{var t=localStorage.getItem('cf-theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');document.documentElement.setAttribute('data-theme',t)}}catch(e){{}}}})()</script>
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc)}">{robots}
<link rel="canonical" href="{canon}">
<meta property="og:site_name" content="{e(SITE["name"])}"><meta property="og:locale" content="fa_IR">
<meta property="og:type" content="{og_type}"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{canon}">
<meta property="og:image" content="{img}"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#070b16">
<link rel="icon" href="{r}static/img/favicon-32.png" sizes="32x32"><link rel="apple-touch-icon" href="{r}static/img/apple-touch-icon.png">
<link rel="manifest" href="{r}site.webmanifest"><link rel="alternate" type="application/rss+xml" title="{e(SITE["name"])}" href="{r}feed.xml">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css">
<link rel="stylesheet" href="{r}static/css/style.css">{ld}
</head>
<body>
{header(r, active, breaking)}
{ad_slot("top", r)}
<main id="main" class="container">
{body.replace("{{R}}", r)}
</main>
{ad_slot("bottom", r)}
{footer(r)}
<script src="{r}static/js/main.js" defer></script>
</body></html>'''
    out = OUT / path / "index.html" if not path.endswith(".html") else OUT / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")

def card(n, hot=False, lazy=True):
    c = CATS[n["category"]]
    badge = '<span class="badge-hot">مهم</span>' if hot else ""
    load = ' loading="lazy"' if lazy else ' fetchpriority="high"'
    return f'''<article class="card">{badge}<a class="card-media" href="{{{{R}}}}{n["url"]}" tabindex="-1" aria-hidden="true"><img src="{{{{R}}}}{n["image"]}" alt="" width="1200" height="675"{load}></a>
<div class="card-body"><div class="meta"><a class="cat" style="--c:{c["color"]}" href="{{{{R}}}}category/{n["category"]}/"><span class="dot"></span>{e(c["name"])}</a></div>
<h3><a href="{{{{R}}}}{n["url"]}">{e(n["title"])}</a></h3><p>{e(n["summary"])}</p>
<div class="meta"><time datetime="{n["date"]}">{fa_date(n["date"])}</time></div></div></article>'''

def org():
    return {"@type": "NewsMediaOrganization", "name": SITE["name"], "url": BASE + "/",
            "logo": {"@type": "ImageObject", "url": BASE + "/static/img/icon-512.png", "width": 512, "height": 512},
            **({"sameAs": [SITE["telegram_url"]]} if SITE.get("telegram_url") else {})}

def crumbs(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + "/" + u} for i, (n, u) in enumerate(items)]}

# ---------- pages ----------
def build_detail(it, all_items):
    c = CATS[it["category"]]
    kind_fa = "اخبار" if it["type"] == "news" else "مقالات"
    kind_url = "" if it["type"] == "news" else "articles/"
    paras = "".join(f"<p>{e(p)}</p>" if not p.startswith("## ") else f"<h2>{e(p[3:])}</h2>" for p in it["body"])
    tags = "".join(f'<a href="{{{{R}}}}archive/?q={e(t)}">#{e(t.replace("_"," "))}</a>' for t in it["tags"])
    rel = [x for x in all_items if x["slug"] != it["slug"]]
    rel = sorted(rel, key=lambda x: x["category"] != it["category"])[:3]
    rel_html = f'<section class="related"><div class="section-head"><h2>مطالب مرتبط</h2></div><div class="grid">{"".join(card(x) for x in rel)}</div></section>' if rel else ""
    u, t = quote(f"{BASE}/{it['url']}", safe=""), quote(it["title"], safe="")
    tg = (f'<a class="btn" href="https://t.me/share/url?url={u}&amp;text={t}" target="_blank" rel="noopener">تلگرام</a>'
          f'<a class="btn" href="https://x.com/intent/post?url={u}&amp;text={t}" target="_blank" rel="noopener">ایکس (X)</a>')
    if SITE.get("telegram_url"):
        tg_cta = f'<a class="btn btn-primary" href="{e(SITE["telegram_url"])}" target="_blank" rel="noopener">عضویت در کانال تلگرام</a>'
    else:
        tg_cta = ""

    body = f'''<article class="article">
<nav class="breadcrumb" aria-label="مسیر"><a href="{{{{R}}}}">خانه</a> › <a href="{{{{R}}}}{kind_url}">{kind_fa}</a> › <a href="{{{{R}}}}category/{it["category"]}/">{e(c["name"])}</a></nav>
<div class="meta"><a class="cat" style="--c:{c["color"]}" href="{{{{R}}}}category/{it["category"]}/"><span class="dot"></span>{e(c["name"])}</a><time datetime="{it["date"]}">{fa_date(it["date"])}</time></div>
<h1>{e(it["title"])}</h1>
<figure class="cover"><img src="{{{{R}}}}{it["image"]}" alt="" width="1200" height="675" fetchpriority="high"></figure>
<div class="prose">{paras}</div>
<div class="tags">{tags}</div>
<div class="share"><span>اشتراک‌گذاری</span>{tg}<button class="btn" type="button" data-copy-link>کپی لینک</button></div>
<div class="tg-cta">{tg_cta}</div>
</article>{rel_html}'''
    stype = "NewsArticle" if it["type"] == "news" else "Article"
    schema = [{"@context": "https://schema.org", "@type": stype, "headline": it["title"][:110],
               "description": it["summary"], "inLanguage": "fa", "datePublished": it["date"] + "T" + it.get("time", "11:00") + ":00+03:30",
               "dateModified": it.get("updated", it["date"]) + "T" + it.get("time", "11:00") + ":00+03:30",
               "mainEntityOfPage": f"{BASE}/{it['url']}", "image": [f"{BASE}/static/img/og-default.jpg"],
               "articleSection": c["name"], "keywords": [t.replace("_", " ") for t in it["tags"]],
               "author": {"@type": "Organization", "name": SITE["name"], "url": BASE + "/"}, "publisher": org()},
              crumbs([("خانه", ""), (kind_fa, kind_url), (c["name"], f"category/{it['category']}/"), (it["title"], it["url"])])]
    page(it["url"], it["title"], it["summary"], body, active=it["type"], og_type="article", schema=schema)

def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "static", OUT / "static")
    news, arts = load("news"), load("articles")
    (OUT / "static/covers").mkdir(exist_ok=True)
    for it in news + arts:
        if it["image"].startswith("static/covers/"):
            (OUT / it["image"]).write_text(cover_svg(it), encoding="utf-8")

    featured = [n for n in news if n.get("featured")] or news[:1]
    breaking = featured[:3]

    # Home / news
    hero_main = featured[0] if featured else None
    side = [n for n in news if n is not hero_main][:2]
    rest = [n for n in news if n is not hero_main and n not in side]
    hero = ""
    if hero_main:
        hero = f'<section class="hero" aria-label="اخبار مهم"><div class="hero-main">{card(hero_main, hot=True, lazy=False)}</div><div class="hero-side">{"".join(card(n, hot=n.get("featured", False)) for n in side)}</div></section>'
    latest = f'<section class="section"><div class="section-head"><h2>آخرین اخبار</h2><a href="{{{{R}}}}archive/">آرشیو کامل ←</a></div><div class="grid">{"".join(card(n) for n in (rest or news))}</div></section>'
    bycat = ""
    for k, v in CATS.items():
        items = [n for n in news if n["category"] == k][:3]
        if items:
            bycat += f'<section class="section"><div class="section-head"><h2>{e(v["name"])}</h2><a href="{{{{R}}}}category/{k}/">همه ←</a></div><div class="grid">{"".join(card(n) for n in items)}</div></section>'
    arts_html = f'<section class="section"><div class="section-head"><h2>مقالات و تحلیل‌ها</h2><a href="{{{{R}}}}articles/">همه ←</a></div>' + (
        f'<div class="grid">{"".join(card(a) for a in arts[:3])}</div>' if arts else '<div class="empty">نخستین مقالات تحلیلی و آموزشی به‌زودی منتشر می‌شوند.</div>') + '</section>'
    home_schema = [{"@context": "https://schema.org", "@type": "WebSite", "name": SITE["name"], "url": BASE + "/", "inLanguage": "fa",
                    "potentialAction": {"@type": "SearchAction", "target": BASE + "/archive/?q={search_term_string}", "query-input": "required name=search_term_string"}},
                   {"@context": "https://schema.org", **org()}]
    page("", SITE["name"], SITE["description"], hero + latest + bycat + arts_html, schema=home_schema, breaking=breaking)

    # Category pages
    for k, v in CATS.items():
        items = [n for n in news + arts if n["category"] == k]
        grid = f'<div class="grid">{"".join(card(n) for n in items)}</div>' if items else '<div class="empty">هنوز مطلبی در این دسته منتشر نشده است.</div>'
        page(f"category/{k}/", v["name"], f"آخرین اخبار و مطالب {v['name']} در {SITE['name']}",
             f'<h1 class="page-title">{e(v["name"])}</h1><p class="page-sub">آخرین اخبار و مطالب این دسته</p>{grid}',
             schema=[crumbs([("خانه", ""), (v["name"], f"category/{k}/")])])

    # Articles index
    agrid = f'<div class="grid">{"".join(card(a) for a in arts)}</div>' if arts else '<div class="empty">نخستین مقالات تحلیلی، آموزشی و تخصصی به‌زودی در این بخش منتشر می‌شوند.</div>'
    page("articles/", "مقالات", "مقالات تحلیلی، آموزشی و تخصصی کریپتو، بلاکچین و هوش مصنوعی",
         f'<h1 class="page-title">مقالات</h1><p class="page-sub">تحلیل‌ها و آموزش‌های عمیق، برای مطالعهٔ با حوصله</p>{agrid}', active="articles")

    # Archive
    opts = "".join(f'<option value="{k}">{e(v["name"])}</option>' for k, v in CATS.items())
    arch = f'''<h1 class="page-title">آرشیو</h1><p class="page-sub">جست‌وجو در همهٔ اخبار و مقالات منتشرشده</p>
<form class="filters" role="search" onsubmit="return false">
<label>جست‌وجو<input id="f-q" type="search" placeholder="عنوان، متن یا برچسب…" autocomplete="off"></label>
<label>دسته‌بندی<select id="f-cat"><option value="">همه</option>{opts}</select></label>
<label>از تاریخ<input id="f-from" type="date"></label><label>تا تاریخ<input id="f-to" type="date"></label></form>
<div class="result-count" id="archive-count" aria-live="polite"></div>
<div class="list" id="archive-results" data-base="{{{{R}}}}"><noscript>{"".join(f'<p><a href="{{{{R}}}}{n["url"]}">{e(n["title"])}</a></p>' for n in news + arts)}</noscript></div>
<script src="{{{{R}}}}static/js/archive.js" defer></script>'''
    page("archive/", "آرشیو اخبار", "آرشیو کامل اخبار کریپتو، بلاکچین و هوش مصنوعی با جست‌وجو و فیلتر", arch, active="archive")

    for it in news + arts:
        build_detail(it, news if it["type"] == "news" else arts)

    # 404
    page("404.html", "صفحه پیدا نشد", "صفحهٔ موردنظر پیدا نشد.",
         '<div class="empty" style="margin:60px 0"><h1>۴۰۴</h1><p>صفحهٔ موردنظر پیدا نشد.</p><a class="btn btn-primary" href="{{R}}">بازگشت به صفحهٔ اصلی</a></div>', noindex=True)
    # 404 at root must use absolute paths for deep URLs on GitHub Pages; rewrite relative prefix
    p404 = (OUT / "404.html").read_text(encoding="utf-8")
    (OUT / "404.html").write_text(p404.replace('href="static/', f'href="{BASE}/static/').replace('src="static/', f'src="{BASE}/static/')
                                  .replace('href="site.webmanifest"', f'href="{BASE}/site.webmanifest"'), encoding="utf-8")

    # Search index
    idx = [{"title": it["title"], "summary": it["summary"], "url": it["url"], "image": it["image"], "date": it["date"],
            "date_fa": fa_date(it["date"]), "category": it["category"], "category_name": CATS[it["category"]]["name"],
            "color": CATS[it["category"]]["color"], "tags": it["tags"], "type": it["type"],
            "type_name": "خبر" if it["type"] == "news" else "مقاله"} for it in sorted(news + arts, key=lambda x: x["date"], reverse=True)]
    (OUT / "search-index.json").write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")

    # Sitemap, RSS, robots, manifest
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    urls = [("", now), ("archive/", now), ("articles/", now)] + [(f"category/{k}/", now) for k in CATS] + [(i["url"], i["date"]) for i in news + arts]
    sm = "".join(f"<url><loc>{BASE}/{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>', encoding="utf-8")
    items = "".join(f'<item><title>{e(i["title"])}</title><link>{BASE}/{i["url"]}</link><guid>{BASE}/{i["url"]}</guid><pubDate>{datetime.fromisoformat(i["date"]).strftime("%a, %d %b %Y")} 07:30:00 GMT</pubDate><category>{e(CATS[i["category"]]["name"])}</category><description>{e(i["summary"])}</description></item>' for i in news[:30])
    (OUT / "feed.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{e(SITE["name"])}</title><link>{BASE}/</link><description>{e(SITE["description"])}</description><language>fa</language>{items}</channel></rss>', encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    (OUT / "site.webmanifest").write_text(json.dumps({"name": SITE["name"], "short_name": "CryptoFriends", "lang": "fa", "dir": "rtl",
        "start_url": "./", "display": "standalone", "background_color": "#070b16", "theme_color": "#070b16",
        "icons": [{"src": "static/img/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "static/img/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, ensure_ascii=False), encoding="utf-8")
    (OUT / ".nojekyll").write_text("")
    (OUT / "_headers").write_text("/static/*\n  Cache-Control: public, max-age=604800\n", encoding="utf-8")  # Cloudflare Pages
    print(f"Built {len(news)} news, {len(arts)} articles -> {OUT}")

if __name__ == "__main__":
    build()
