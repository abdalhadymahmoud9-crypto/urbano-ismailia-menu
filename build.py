#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
منيو بولوفريتا — قالب المنيو التحريري (v2)
Editorial menu template, Arabic RTL, phone-first.

Usage:  python3 build.py [workdir]
Reads:  config.json, menu.csv, photos/ , style.css, app.js
Writes: index.html, assets/ (optimized webp photos)

Everything business-specific lives in config.json + menu.csv + photos/.
No data is invented: item names, prices and descriptions come from menu.csv only.
"""
import csv, json, os, re, sys, html, urllib.parse
from collections import OrderedDict

try:
    from PIL import Image
except ImportError:
    Image = None

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else HERE

VARIANT_LABELS = {
    'Single(S)': 'سنجل', 'Double(D)': 'دبل',
    'Single+Cheese': 'سنجل + جبنة', 'Double+Cheese': 'دبل + جبنة',
}


def load_config():
    with open(os.path.join(W, 'config.json'), encoding='utf-8') as f:
        return json.load(f)


def norm(s):
    return re.sub(r'\s+', ' ', (s or '').strip())


def clean_desc(s):
    s = norm(s)
    if not s:
        return ''
    s = re.sub(r'\s*-\s*', ' · ', s)
    s = re.sub(r'^·\s*|·\s*$', '', s)
    return s


def load_menu(path):
    rows = list(csv.reader(open(path, encoding='utf-8')))
    header = rows[0]
    sections = OrderedDict()
    for r in rows[1:]:
        if not any(x.strip() for x in r):
            continue
        cat, name = norm(r[0]), norm(r[1])
        desc = clean_desc(r[2] if len(r) > 2 else '')
        prices = [(header[k], (r[k] or '').strip()) for k in range(3, min(len(r), len(header))) if (r[k] or '').strip()]
        sections.setdefault(cat, []).append({'name': name, 'desc': desc, 'prices': prices})
    return sections


def photo_index(cfg):
    """Map item name -> source file path, from photos/ (any extension, name = item name)."""
    pdir = os.path.join(W, cfg.get('photos_dir', 'photos'))
    idx = {}
    if not os.path.isdir(pdir):
        return idx
    for fn in os.listdir(pdir):
        stem, ext = os.path.splitext(fn)
        if ext.lower() not in ('.jpg', '.jpeg', '.png', '.webp'):
            continue
        idx[urllib.parse.unquote(stem).strip()] = os.path.join(pdir, fn)
    return idx


def optimize(src, out, box=900, quality=74):
    if Image is None:
        raise SystemExit('Pillow is required: pip install pillow')
    im = Image.open(src).convert('RGB')
    im.thumbnail((box, box), Image.LANCZOS)
    im.save(out, 'WEBP', quality=quality, method=6)


def make_hero(cfg, photos, assets):
    hero = cfg.get('hero') or {}
    name = hero.get('photo')
    src = photos.get(name) if name else None
    if not src:
        return None
    im = Image.open(src).convert('RGB')
    w, h = im.size
    crop_y = float(hero.get('crop_y', 0.42))
    target_h = int(w * 0.78)
    top = int((h - target_h) * crop_y) if h > target_h else 0
    box = (0, max(0, top), w, min(h, top + target_h))
    im = im.crop(box)
    im.thumbnail((960, 960), Image.LANCZOS)
    path = os.path.join(assets, 'hero.webp')
    im.save(path, 'WEBP', quality=82, method=6)
    return 'assets/hero.webp'


def make_logo(cfg, assets):
    p = cfg.get('logo') or cfg.get('brand', {}).get('logo')
    if not p:
        return None
    src = os.path.join(W, p)
    if not os.path.exists(src):
        return None
    im = Image.open(src).convert('RGB').resize((120, 120), Image.LANCZOS)
    im.save(os.path.join(assets, 'logo.webp'), 'WEBP', quality=88)
    return 'assets/logo.webp'


def price_block(item):
    ps = item['prices']
    if not ps:
        return '', ''
    if len(ps) == 1 and ps[0][1].strip().upper() in ('ASK', 'سعر على واتساب'):
        return '<span class="price from">السعر على واتساب</span>', ''
    if item.get('dup') and len({p[0] for p in ps}) == 1:
        return f'<span class="price">{" / ".join(p[1] for p in ps)}<i>ج.م</i></span>', ''
    if len(ps) == 1:
        return f'<span class="price">{ps[0][1]}<i>ج.م</i></span>', ''
    vals = [int(p[1]) for p in ps if p[1].isdigit()]
    low = min(vals) if vals else ps[0][1]
    single = f'<span class="price from">من {low}<i>ج.م</i></span>'
    pills = ''.join(
        f'<span><b>{html.escape(VARIANT_LABELS.get(lbl, lbl))}</b><em>{val}</em></span>' for lbl, val in ps)
    return single, f'<div class="vars">{pills}</div>'


def item_html(item, photos, assets, cfg, compact=False):
    name = html.escape(item['name'])
    desc = html.escape(item['desc'])
    single, variants = price_block(item)
    slug = item.get('slug')
    hidden = item['name'] in cfg.get('hide_photos', [])
    if slug and not hidden:
        thumb = (f'<div class="thumb"><img src="assets/{slug}.webp" alt="{name}" '
                 f'width="160" height="160" loading="lazy" decoding="async"></div>')
    else:
        thumb = f'<div class="thumb empty" aria-hidden="true"><span>{html.escape(item["name"][:1])}</span></div>'
    return (f'<li class="item{" compact" if compact else ""}" data-k="{name} {desc}">{thumb}'
            f'<div class="ibody"><div class="irow"><h3>{name}</h3><span class="lead"></span>{single}</div>'
            f'{"<p class=idesc>" + desc + "</p>" if desc else ""}{variants}</div></li>')


def band_html(photos, assets, cfg, photo_name):
    slug = cfg['_slugmap'].get(photo_name)
    if not slug:
        return ''
    cap = html.escape(photo_name)
    return (f'<figure class="band"><img src="assets/{slug}.webp" alt="{cap}" loading="lazy" decoding="async">'
            f'<figcaption>{cap}</figcaption></figure>')


def build():
    cfg = load_config()
    sections = load_menu(os.path.join(W, cfg.get('menu_csv', 'menu.csv')))
    assets = os.path.join(W, 'assets')
    os.makedirs(assets, exist_ok=True)

    photos = photo_index(cfg)
    # assign one asset per distinct photo file, and build name -> slug map
    slugmap, used = {}, {}
    for i, (name, items) in enumerate(sections.items()):
        for it in items:
            src = photos.get(it['name'])
            if not src:
                continue
            if src not in used:
                slug = f'd{len(used):02d}'
                try:
                    optimize(src, os.path.join(assets, slug + '.webp'))
                except Exception:
                    used[src] = None
                else:
                    used[src] = slug
            if not used[src]:
                continue
            it['slug'] = used[src]
            slugmap[it['name']] = used[src]
    cfg['_slugmap'] = slugmap

    hero = make_hero(cfg, photos, assets)
    logo = make_logo(cfg, assets)

    compact = set(cfg.get('compact_sections', []))
    bands = {}
    for b in cfg.get('bands', []):
        bands.setdefault(b['after'], []).append(b['photo'])

    chips, secs = [], []
    total_items = sum(len(v) for v in sections.values())
    for i, (name, items) in enumerate(sections.items(), 1):
        chips.append(f'<a class="chip" href="#s{i}">{html.escape(name)}</a>')
        merged = OrderedDict()
        for it in items:
            if it['name'] in merged:
                merged[it['name']]['prices'].extend(it['prices'])
                merged[it['name']]['dup'] = True
            else:
                merged[it['name']] = dict(it)
        rows = ''.join(item_html(it, photos, assets, cfg, name in compact) for it in merged.values())
        n = len(merged)
        label = f'{n} أصناف' if n > 2 else ('صنفان' if n == 2 else 'صنف واحد')
        secs.append(
            f'<section class="sec{" alt" if i % 2 == 0 else ""}" id="s{i}" data-sec="{html.escape(name)}">'
            f'<div class="sec-in"><div class="sec-head"><div><span class="num">{i:02d}</span>'
            f'<h2>{html.escape(name)}</h2></div><span class="cnt">{label}</span></div>'
            f'<ul class="items{" dense" if name in compact else ""}">{rows}</ul></div></section>')
        for ph in bands.get(name, []):
            secs.append(band_html(photos, assets, cfg, ph))

    brand = cfg['brand']
    order = cfg['order']
    def link(b):
        return 'tel:' + b['phone'] if b.get('tel') else 'https://wa.me/' + b['phone']

    def attrs(b):
        return '' if b.get('tel') else ' target="_blank" rel="noopener"'

    btns = ''.join(
        '<a class="btn %s" href="%s"%s>%s%s</a>' % (
            'primary' if k == 0 else 'ghost', link(b), attrs(b),
            'اتصل على ' if b.get('tel') else 'اطلب من ', html.escape(b['name']))
        for k, b in enumerate(order['branches']))
    branch_cards = ''.join(
        '<a class="branch" href="%s"%s>'
        '<span class="b-name">فرع %s</span>'
        '<span class="b-addr">%s</span>'
        '<span class="b-cta">%s <svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true">'
        '<path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18a8 8 0 0 1-4.1-1.1l-.3-.2-3 .8.8-2.9-.2-.3A8 8 0 1 1 12 20Z"/></svg></span></a>' % (
            link(b), attrs(b), html.escape(b['name']), html.escape(b['address']),
            'اتصل على الفرع' if b.get('tel') else 'اطلب على واتساب')
        for b in order['branches'])
    bar = ''.join(
        '<a href="%s"%s>%s</a>' % (link(b), attrs(b), html.escape(b['name']))
        for b in order['branches'])
    meta = ''.join(f'<span>{html.escape(m)}</span>' for m in brand.get('meta', []))
    css = open(os.path.join(W, 'style.css'), encoding='utf-8').read()
    col = (brand.get('color') or '').strip()
    colour_override = ''
    if col:
        hx = col.lstrip('#')
        r, g, b_ = (int(hx[i:i+2], 16) for i in (0, 2, 4))
        colour_override = ':root{--brand:%s;--brand-dk:#%02x%02x%02x}' % (col, int(r*0.7), int(g*0.7), int(b_*0.7))
    js = open(os.path.join(W, 'app.js'), encoding='utf-8').read()

    html_out = f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(brand["name"])} · {html.escape(brand.get("kicker", "المنيو"))}</title>
<meta name="description" content="{html.escape(brand.get("description", ""))}">
<meta name="theme-color" content="{brand.get("theme", "#0f0c0a")}">
<meta property="og:title" content="{html.escape(brand["name"])} · {html.escape(brand.get("kicker", "المنيو"))}">
<meta property="og:description" content="{html.escape(brand.get("tagline", ""))}">
<meta property="og:type" content="restaurant.menu">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap" rel="stylesheet">
{f'<link rel="icon" href="{logo}">' if logo else ''}
<style>
{css}{colour_override}</style>
</head>
<body>
<div class="topbar" id="topbar">
  <div class="tb-in">
    <a class="brand" href="#top">{f'<img src="{logo}" alt="{html.escape(brand["name"])}">' if logo else ''}<span>{html.escape(brand["name"])}</span></a>
    <button class="icon-btn" id="searchBtn" aria-label="ابحث في المنيو">
      <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
    </button>
  </div>
  <nav class="rail" id="rail" aria-label="أقسام المنيو">{''.join(chips)}</nav>
</div>

<div class="searchwrap" id="searchwrap">
  <input id="q" type="search" inputmode="search" placeholder="ابحث عن صنف…" aria-label="ابحث في المنيو">
  <button id="qclose">إلغاء</button>
</div>

<header class="hero{"" if hero else " no-hero"}" id="top">
  {f'<img class="hero-img" src="{hero}" alt="{html.escape(brand["name"])}" fetchpriority="high" decoding="async">' if hero else ''}
  <div class="hero-grad"></div>
  <div class="hero-in">
    <span class="kicker">{html.escape(brand.get("kicker", ""))}</span>
    <h1>{html.escape(brand["name"])}</h1>
    <p class="tag">{html.escape(brand.get("tagline", ""))}</p>
    <div class="hero-meta">{meta}</div>
    <div class="hero-cta">{btns}</div>
  </div>
</header>

<main id="menu">
{''.join(secs)}
<div class="empty" id="emptyState">مفيش صنف بالاسم ده. جرّب كلمة تانية.</div>
</main>

<footer class="foot" id="order">
  <div class="foot-in">
    <h2>{html.escape(order.get("title", "اطلب من فرعك"))}</h2>
    <p class="sub">{html.escape(order.get("sub", ""))}</p>
    <div class="branches">{branch_cards}</div>
    <p class="note">{html.escape(cfg.get("note", ""))}</p>
  </div>
</footer>

<div class="orderbar">
  <span class="lbl">{html.escape(order.get("label", "اطلب على واتساب"))}</span>
  {bar}
</div>

<script>
{js}</script>
</body>
</html>
'''
    out = os.path.join(W, 'index.html')
    open(out, 'w', encoding='utf-8').write(html_out)
    n_photos = len([v for v in used.values() if v])
    print(f'{len(sections)} sections, {total_items} items, {n_photos} photos -> {out}')


if __name__ == '__main__':
    build()
