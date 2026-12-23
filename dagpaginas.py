#!/usr/bin/env python3
"""Make the static Daily 9 AM day pages, item pages and vandaag.js.

Usage: python dagpaginas.py [site.json] [--uit DIR]
Default input: the newest ..\\nieuws\\dag\\<date>\\site.json next to this folder's parent.
Default output: the folder of this script.
"""
import argparse
import datetime
import html
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NIEUWS_DAG = HERE.parent / "nieuws" / "dag"

DAG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
YT_RE = re.compile(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/)|youtu\.be/)([A-Za-z0-9_-]{6,20})")
RANK = {"breaking": 0, "hoofd": 1, "kop": 2}
LABEL = {"breaking": "Breaking", "hoofd": "Top story", "kop": "Headline"}
CSS_MARK = "/* day pages */"
DAY_CSS = """/* day pages */
.ticker { background: var(--ink); color: var(--cream); overflow: hidden; border-bottom: 3px solid var(--yellow); }
.ticker-track { display: inline-block; white-space: nowrap; padding: 11px 0; animation: ticker 70s linear infinite; }
.ticker:hover .ticker-track { animation-play-state: paused; }
.tick-copy { display: inline-block; padding-right: 48px; font-size: 15px; font-weight: 600; }
.tick-copy a { color: var(--yellow); text-decoration: none; font-weight: 800; }
.tick-copy a:hover { text-decoration: underline; }
@keyframes ticker { from { transform: translateX(0); } to { transform: translateX(-50%); } }
@media (prefers-reduced-motion: reduce) { .ticker-track { animation: none; } }
.day-page { padding: 40px 0 64px; }
.day-page h1 { font-size: clamp(34px, 6vw, 64px); text-transform: uppercase; }
.day-page h2 { margin-top: 48px; }
.crumbs, .back, .sponsored { color: #5c6b63; font-size: 15px; font-weight: 600; }
.crumbs a, .back a, .sponsored a { color: var(--green); }
.tag { display: inline-block; font-size: 13px; font-weight: 800; text-transform: uppercase; letter-spacing: .06em; padding: 4px 10px; border-radius: 6px; background: var(--green); color: var(--cream); margin: 0 0 12px; }
.tag.breaking { background: #c8102e; color: #fff; }
.tag.hoofd { background: var(--orange); color: #000; }
.day-items { list-style: none; padding: 0; margin: 0; display: grid; gap: 14px; }
.day-items a { display: block; text-decoration: none; background: #fff; border-radius: 12px; padding: 18px 20px; box-shadow: 0 4px 14px rgba(12,39,30,.06); }
.day-items a:hover h3 { text-decoration: underline; text-decoration-color: var(--orange); }
.day-items h3 { font-family: var(--heavy); font-size: 22px; line-height: 1.2; margin: 0 0 6px; }
.day-items p { margin: 0; color: #2a3a32; }
.day-items img { display: block; width: 100%; max-width: 320px; aspect-ratio: 16 / 9; object-fit: cover; border-radius: 10px; margin: 0 0 12px; }
.item-img { display: block; width: 100%; max-width: 720px; aspect-ratio: 16 / 9; object-fit: cover; border-radius: 14px; margin: 0 0 24px; }
.item-text { max-width: 720px; }
.item-text p { font-size: 19px; }
.read-btn { display: inline-block; margin: 8px 0 28px; }
.day-page .player { max-width: 720px; }
"""


def esc(s):
    return html.escape(s or "", quote=True)


def fail(msg):
    print("FOUT: " + msg, file=sys.stderr)
    sys.exit(1)


def newest_input():
    # The film pipeline writes <day>/publiceer/site.json; <day>/site.json also counts.
    cands = [p for pat in ("*/publiceer/site.json", "*/site.json")
             for p in NIEUWS_DAG.glob(pat)]
    cands = [p for p in cands if DAG_RE.match(p.relative_to(NIEUWS_DAG).parts[0])]
    cands.sort(key=lambda p: (p.relative_to(NIEUWS_DAG).parts[0], len(p.parts)))
    if not cands:
        fail("geen site.json gevonden onder " + str(NIEUWS_DAG))
    return cands[-1]


def yt_id(url):
    m = YT_RE.search(url or "")
    return m.group(1) if m else ""


def datelabel(dag):
    d = datetime.date.fromisoformat(dag)
    return f"{d:%B} {d.day}, {d.year}"


def head(title, desc):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc)}">
  <link rel="icon" href="/logo/icoon-groen.svg" type="image/svg+xml">
  <link rel="alternate icon" href="/icon.png">
  <link rel="stylesheet" href="/style.css">
</head>
<body>

<header class="top">
  <div class="wrap top-in">
    <a class="logo" href="/"><img src="/logo/daily9-licht.svg" alt="daily9.am"></a>
    <nav>
      <a href="/#latest">Latest</a>
      <a href="/#archive">Episodes</a>
      <a href="/#news">News</a>
      <a href="/#boards">Leaderboards</a>
      <a href="/#about">About</a>
    </nav>
  </div>
</header>

<main>
"""


FOOT = """</main>

<footer class="foot">
  <div class="wrap foot-in">
    <img class="logo-klein" src="/logo/daily9-licht.svg" alt="daily9.am">
    <span>daily9.am · Sponsored by <a href="https://tokensaver.ai" target="_blank" rel="noopener">tokensaver.ai</a></span>
  </div>
  <p class="wrap legal">daily9.am is a trade name of Nobel Tech B.V. i.o.</p>
</footer>
</body>
</html>
"""


def ticker_band(ticker, pairs):
    """pairs: list of (titel, href). Every title becomes a link, also if it is not in the ticker text."""
    text = (ticker or "").strip()
    for titel, _ in pairs:
        if titel not in text:
            text = (text + " • " + titel) if text else titel
    lookup = dict(pairs)
    out, pos = [], 0
    if pairs:
        pat = re.compile("|".join(re.escape(t) for t, _ in sorted(pairs, key=lambda p: -len(p[0]))))
        for m in pat.finditer(text):
            out.append(esc(text[pos:m.start()]))
            out.append(f'<a href="{esc(lookup[m.group(0)])}">{esc(m.group(0))}</a>')
            pos = m.end()
    out.append(esc(text[pos:]))
    one = "".join(out)
    return (f'<div class="ticker" aria-label="Ticker">'
            f'<div class="ticker-track"><span class="tick-copy">{one}</span>'
            f'<span class="tick-copy" aria-hidden="true">{one}</span></div></div>\n')


def embed(vid, title):
    return (f'<div class="player"><iframe src="https://www.youtube-nocookie.com/embed/{esc(vid)}" '
            f'title="{esc(title)}" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture" '
            f'allowfullscreen></iframe></div>\n')


def item_page(dag, it, pairs, ticker, vid, has_img):
    titel, desc = it["titel"], it["samenvatting"]
    bron, url = it.get("bron", ""), it.get("url", "")
    page = head(f"{titel} · Daily 9 AM", desc)
    page += '<section class="day-page"><div class="wrap">\n'
    page += (f'<p class="crumbs"><a href="/">Daily 9 AM</a> · <a href="/{esc(dag)}/">'
             f'{esc(datelabel(dag))}</a></p>\n')
    page += f'<span class="tag {esc(it["soort"])}">{LABEL[it["soort"]]}</span>\n'
    page += f'<h1>{esc(titel)}</h1>\n'
    if vid:
        page += embed(vid, titel)
    elif has_img:
        page += '<img class="item-img" src="beeld.jpg" alt="">\n'
    page += '<div class="item-text">\n'
    page += f'<p>{esc(desc)}</p>\n'
    if url:
        label = f"Read at {bron} →" if bron else "Read the source →"
        page += (f'<p><a class="btn read-btn" href="{esc(url)}" target="_blank" rel="noopener">'
                 f'{esc(label)}</a></p>\n')
    page += '</div>\n'
    page += ticker_band(ticker, pairs)
    page += '<p class="back"><a href="/' + esc(dag) + '/">← Today\'s news</a> · <a href="/">Home</a></p>\n'
    page += ('<p class="sponsored">Sponsored by <a href="https://tokensaver.ai" target="_blank" '
             'rel="noopener">tokensaver.ai</a></p>\n')
    page += '</div></section>\n'
    return page + FOOT


def day_page(dag, items, pairs, ticker, vid, has_img):
    label = datelabel(dag)
    desc = f"Daily 9 AM for {label}: {len(items)} AI stories with their sources, and the episode when it is out."
    page = head(f"Daily 9 AM · {label}", desc)
    page += ticker_band(ticker, pairs)
    page += '<section class="day-page"><div class="wrap">\n'
    page += '<p class="crumbs"><a href="/">Daily 9 AM</a></p>\n'
    page += f'<h1>AI news for {esc(label)}</h1>\n'
    page += '<ol class="day-items">\n'
    for it in items:
        slug = it["slug"]
        href = f"/{dag}/{slug}/"
        img = f'<img src="{esc(slug)}/beeld.jpg" alt="" loading="lazy">' if has_img.get(slug) else ""
        page += (f'<li><a href="{esc(href)}"><span class="tag {esc(it["soort"])}">{LABEL[it["soort"]]}</span>'
                 f'{img}<h3>{esc(it["titel"])}</h3><p>{esc(it["samenvatting"])}</p></a></li>\n')
    page += '</ol>\n'
    if vid:
        page += '<h2>Today\'s episode</h2>\n' + embed(vid, f"Daily 9 AM, {label}")
    page += '<p class="back"><a href="/">Home</a></p>\n'
    page += ('<p class="sponsored">Sponsored by <a href="https://tokensaver.ai" target="_blank" '
             'rel="noopener">tokensaver.ai</a></p>\n')
    page += '</div></section>\n'
    return page + FOOT


def ensure_css(uit):
    dst = uit / "style.css"
    if not dst.exists():
        shutil.copyfile(HERE / "style.css", dst)
    css = dst.read_text(encoding="utf-8")
    if CSS_MARK not in css:
        with dst.open("a", encoding="utf-8") as f:
            f.write("\n" + DAY_CSS)
        return "style.css: day pages block added"
    return "style.css: day pages block already present"


def main():
    ap = argparse.ArgumentParser(description="Make Daily 9 AM day and item pages.")
    ap.add_argument("site", nargs="?", help="site.json (default: newest in ..\\nieuws\\dag)")
    ap.add_argument("--uit", default=str(HERE), help="output folder (default: this script's folder)")
    a = ap.parse_args()

    src = (Path(a.site) if a.site else newest_input()).resolve()
    site = json.loads(src.read_text(encoding="utf-8"))

    dag = site.get("dag", "")
    if not DAG_RE.match(dag):
        fail(f"dag is not YYYY-MM-DD: {dag!r}")
    datetime.date.fromisoformat(dag)

    items = list(site.get("items", []))
    for it in items:
        if not SLUG_RE.match(it.get("slug", "")):
            fail(f"slug not usable in a path: {it.get('slug')!r}")
        if it.get("soort") not in RANK:
            fail(f"soort must be hoofd, breaking or kop: {it.get('soort')!r}")
    items.sort(key=lambda i: RANK[i["soort"]])

    vid = yt_id(site.get("video", ""))
    if site.get("video") and not vid:
        fail(f"no YouTube id in video: {site.get('video')!r}")
    ticker = site.get("ticker", "")

    uit = Path(a.uit).resolve()
    base = uit / dag
    pairs = [(it["titel"], f"/{dag}/{it['slug']}/") for it in items]

    has_img = {}
    for it in items:
        d = base / it["slug"]
        d.mkdir(parents=True, exist_ok=True)
        beeld = it.get("beeld", "")
        has_img[it["slug"]] = False
        if beeld:
            bp = Path(beeld)
            if not bp.is_absolute():
                bp = src.parent / bp
            if not bp.is_file():
                fail(f"beeld not found: {bp}")
            shutil.copyfile(bp, d / "beeld.jpg")
            has_img[it["slug"]] = True
        (d / "index.html").write_text(
            item_page(dag, it, pairs, ticker, vid, has_img[it["slug"]]), encoding="utf-8")

    base.mkdir(parents=True, exist_ok=True)
    (base / "index.html").write_text(day_page(dag, items, pairs, ticker, vid, has_img), encoding="utf-8")

    today = {
        "dag": dag,
        "ticker": ticker,
        "items": [{"slug": it["slug"], "titel": it["titel"], "soort": it["soort"],
                   "href": f"/{dag}/{it['slug']}/"} for it in items],
    }
    # The home page shows the newest day: building an older day again must not put it back on the front page.
    voor = uit / "vandaag.js"
    m = re.search(r'"dag":\s*"(\d{4}-\d\d-\d\d)"', voor.read_text(encoding="utf-8")) if voor.is_file() else None
    if m and m.group(1) > dag:
        print(f"vandaag.js keeps {m.group(1)} (newer than {dag})")
    else:
        voor.write_text(
            "window.TODAY = " + json.dumps(today, ensure_ascii=False, indent=2) + ";\n", encoding="utf-8")

    print(f"Klaar: {len(items)} itempagina's, dagpagina {base / 'index.html'}, vandaag.js")
    print(ensure_css(uit))


if __name__ == "__main__":
    main()
