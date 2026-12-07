#!/usr/bin/env python3
"""Static site generator for the «Вік здоров'я» redesign.

  python3 build.py            -> writes ../site/

All facts come from data.json (extracted from the original vikzdorovia.com.ua).
"""
import json, os, re, shutil, math, datetime, html as htmlmod
from urllib.parse import urlparse, parse_qs, unquote
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup
from bs4 import BeautifulSoup

SRC = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('SITE_OUT') or os.path.join(os.path.dirname(SRC), 'site')
# URL path where the site is served; only the 404 page needs it (it is served at any depth).
# '/' for the real domain, e.g. '/vikzdorovia/' for a GitHub Pages project site.
BASE = os.environ.get('SITE_BASE', '/')
DOMAIN = 'https://vikzdorovia.com.ua'
TODAY = datetime.date(2026, 12, 7)
VERSION = '20261207'

D = json.load(open(os.path.join(SRC, 'data.json'), encoding='utf-8'))
MANIFEST = json.load(open(os.path.join(SRC, 'img-manifest.json'), encoding='utf-8'))

# ------------------------------------------------------------------ site constants (from original)
SITE = {
    'name': 'Вік здоров’я',
    'full': 'Медичний центр «Вік здоров’я»',
    'tagline': 'Довгого віку — міцного здоров’я!',
    'address': 'м. Львів, вул. Погулянка, 6',
    'address_note': 'кінцева трамваю №7 · зелений район, є зона для паркування',
    'phones': [('(095) 332-78-14', '+380953327814'), ('(032) 232-78-14', '+380322327814')],
    'email': 'reception@vikzdorovia.com.ua',
    'email2': 'vikzdorovia@gmail.com',
    'hours': [('Понеділок – П’ятниця', '9:00 – 19:00'), ('Субота', '9:00 – 16:00'), ('Неділя', 'вихідний')],
    'license': 'Ліцензія МОЗ №015589 від 14.07.2023 року',
    'license_img': 'https://vikzdorovia.com.ua/wp-content/uploads/2023/11/sert.jpg',
    'facebook': 'https://www.facebook.com/vikzdorovia/',
    'instagram': 'https://www.instagram.com/vik.zdorovia_medical_center/',
    'youtube': 'https://www.youtube.com/channel/UCFD-lvVwzXQmz4H-42HYBuQ',
    'route': 'https://www.google.com/maps/dir//%D0%B2%D1%83%D0%BB%D0%B8%D1%86%D1%8F+%D0%9F%D0%BE%D0%B3%D1%83%D0%BB%D1%8F%D0%BD%D0%BA%D0%B0,+6+%D0%9B%D1%8C%D0%B2%D1%96%D0%B2+%D0%9B%D1%8C%D0%B2%D1%96%D0%B2%D1%81%D1%8C%D0%BA%D0%B0+%D0%BE%D0%B1%D0%BB%D0%B0%D1%81%D1%82%D1%8C+79000/@49.8289447,24.0527507,16z',
    'map_embed': 'https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d5147.43817961945!2d24.048373332960395!3d49.828944679394475!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x473add5019b66b3d%3A0xcd925ea4e5536758!2z0LLRg9C70LjRhtGPINCf0L7Qs9GD0LvRj9C90LrQsCwgNiwg0JvRjNCy0ZbQsiwg0JvRjNCy0ZbQstGB0YzQutCwINC-0LHQu9Cw0YHRgtGMLCA3OTAwMA!5e0!3m2!1suk!2sua!4v1521920083218',
    'tour3d': 'https://vikzdorovia.com.ua/wp-content/themes/vikzdorovia_theme/3d-tour/',
    'about_video': 'Bs6ywSoK-9o',
    'geo': (49.8289447, 24.0527507),
}

# ------------------------------------------------------------------ services model
S = D['services']
ALIAS = {'/services/ginekologiya/': '/services/ginekolog-lviv/', '/services/dermatologia/tryhologiyu/': '/services/dermatologia/alopetsiya-likuvannya/', '/services/hirurgiya/hirurgiya-lor/': '/services/hirurgiya-lor/', '/services/kosmetologia/': '/nashe-obladnannya-dlya-kosmetologiyi/'}
for p, sv in S.items():
    if sv['parent'] in ALIAS:
        sv['parent'] = ALIAS[sv['parent']]
    sv['name'] = re.sub(r'\s+', ' ', sv['name']).strip(' ;,.')

DISPLAY = {
    'zagalna-hirurgiya': 'Загальна хірургія', 'hirurgiya-lor': 'ЛОР-хірургія', 'shhelepno-lytseva-hirurgiya': 'Щелепно-лицева хірургія',
    'hirurgiya-ginekologiya': 'Гінекологічна хірургія', 'plastychna-hirurgiya': 'Пластична хірургія', 'anesteziologiya': 'Анестезіологія',
    'endoskopiya': 'Ендоскопія', 'terapiya': 'Терапія', 'otolaryngoliya': 'Отоларингологія (ЛОР)', 'dytyacha-stomatologiya': 'Дитяча стоматологія',
    'ginekolog-lviv': 'Гінекологія', 'urologiya': 'Урологія', 'uzd-diagnostyka': 'УЗД-діагностика', 'endokrynologiya': 'Ендокринологія',
    'gastroenterologiya': 'Гастроентерологія', 'kardiologiya': 'Кардіологія', 'nevrologiya': 'Неврологія', 'dermatologia': 'Дерматологія',
    'laboratorna-diagnostyka': 'Лабораторна діагностика',
}
CATS = [
    ('surgery', 'Хірургія', 'Хірургія та анестезіологія', 'Власна операційна, малотравматичні та лапароскопічні втручання, усі види анестезії та стаціонар для відновлення.',
     ['zagalna-hirurgiya', 'hirurgiya-lor', 'shhelepno-lytseva-hirurgiya', 'hirurgiya-ginekologiya', 'plastychna-hirurgiya', 'anesteziologiya']),
    ('consult', 'Консультації', 'Консультації спеціалістів', 'Прийом лікарів вищої категорії, кандидатів та докторів медичних наук — для дорослих і дітей.',
     ['terapiya', 'ginekolog-lviv', 'urologiya', 'otolaryngoliya', 'endokrynologiya', 'gastroenterologiya', 'kardiologiya', 'nevrologiya', 'dermatologia', 'dytyacha-stomatologiya']),
    ('diag', 'Діагностика', 'Діагностика', 'Ультразвукові та ендоскопічні дослідження, лабораторна діагностика на базі одного медичного центру.',
     ['uzd-diagnostyka', 'endoskopiya', 'laboratorna-diagnostyka']),
]
PARENTS = [f'/services/{s}/' for c in CATS for s in c[4]]
for p in PARENTS:
    S[p]['name'] = DISPLAY[S[p]['slug']]
    S[p]['cat'] = next(c[0] for c in CATS if S[p]['slug'] in c[4])
if not S['/services/ginekolog-lviv/']['thumb']:
    S['/services/ginekolog-lviv/']['thumb'] = 'https://vikzdorovia.com.ua/wp-content/uploads/2018/04/ginek.png'
for p, sv in S.items():
    sv['children'] = sorted([c for c in S if S[c]['parent'] == p], key=lambda c: S[c]['name'])
    sv['display'] = sv['name']

def consult_price(rows):
    vals = []
    for r in rows:
        n = r['name'].lower()
        if n.startswith('консультац') and 'повтор' not in n and 'щодо' not in n:
            try: vals.append(float(r['price'].replace(' ', '')))
            except ValueError: pass
    return int(min(vals)) if vals else None

for p in PARENTS:
    S[p]['consult'] = consult_price(S[p]['prices'])

# price groups map to parent paths
PRICE_MAP = {'Загальна хірургія': 'zagalna-hirurgiya', 'Хірургія лор': 'hirurgiya-lor', 'Щелепно-лицева хірургія': 'shhelepno-lytseva-hirurgiya',
             'Хірургія гінекологія': 'hirurgiya-ginekologiya', 'Пластична хірургія': 'plastychna-hirurgiya', 'Анестезіологія': 'anesteziologiya',
             'Ендоскопія': 'endoskopiya', 'Отоларингологія': 'otolaryngoliya', 'Дитяча стоматологія': 'dytyacha-stomatologiya', 'Гінеколог': 'ginekolog-lviv',
             'Урологія': 'urologiya', 'Ендокринологія': 'endokrynologiya', 'Гастроентерологія': 'gastroenterologiya', 'Кардіологія': 'kardiologiya',
             'Неврологія': 'nevrologiya', 'Дерматологія': 'dermatologia'}
PRICE_GROUPS = []
for g in D['prices']['groups']:
    slug = PRICE_MAP.get(g['title'])
    PRICE_GROUPS.append({'title': DISPLAY[slug] if slug else ('Check-up пакети' if 'Пакет' in g['title'] else g['title']),
                         'id': slug or 'pakety', 'path': f'/services/{slug}/' if slug else '/pakety/', 'rows': g['rows']})
# include price lists that exist only on service pages (e.g. УЗД)
have = {g['id'] for g in PRICE_GROUPS}
for p in PARENTS:
    if S[p]['slug'] not in have and S[p]['prices']:
        PRICE_GROUPS.insert(len(PRICE_GROUPS) - 1, {'title': S[p]['name'], 'id': S[p]['slug'], 'path': p, 'rows': S[p]['prices']})
PRICE_TOTAL = sum(len(g['rows']) for g in PRICE_GROUPS)

# ------------------------------------------------------------------ doctors
DOC = D['doctors']
for p, dc in DOC.items():
    exp = next((f['value'] for f in dc['fields'] if f['label'] == 'Досвід'), '')
    m = re.search(r'(19|20)\d\d', exp)
    dc['years'] = TODAY.year - int(m.group(0)) if m else None
    dc['since'] = int(m.group(0)) if m else None
    dirs = []
    for sp in dc.get('services', []):
        par = sp if sp in PARENTS else S.get(sp, {}).get('parent')
        par = ALIAS.get(par, par)
        if par in PARENTS and par not in dirs:
            dirs.append(par)
    for f in dc['fields']:
        for l in f['links']:
            lp = ALIAS.get(l['path'], l['path'])
            if lp in PARENTS and lp not in dirs:
                dirs.append(lp)
    dc['dirs'] = dirs
    dc['role_text'] = ' '.join(dc['role']).strip() or next((f['value'] for f in dc['fields'] if f['label'] == 'Спеціалізація'), '')
DOC_ORDER = D['doctor_order']
DOC_FILTERS = [p for p in PARENTS if any(p in DOC[d]['dirs'] for d in DOC)]

# ------------------------------------------------------------------ packages
PKG_ORDER = D['package_order']
PKG = D['packages']
for item in PKG_ORDER:
    pk = PKG[item['path']]
    pk['sub'] = item['sub']
    pk['img'] = pk['img'] or item['img']
    pk['price_num'] = pk['price'].replace(' грн', '').replace(' ', '') if pk['price'] else ''

# ------------------------------------------------------------------ articles
MONTHS = ['січня', 'лютого', 'березня', 'квітня', 'травня', 'червня', 'липня', 'серпня', 'вересня', 'жовтня', 'листопада', 'грудня']
ART = {p: a for p, a in D['articles'].items() if a['title'] and a['chars'] > 100}
for p, a in ART.items():
    y, m, dd = (int(x) for x in a['iso'].split('-'))
    a['date_h'] = f'{dd} {MONTHS[m - 1]} {y}'
    a['read'] = max(1, round(a['chars'] / 1100))
    if not a.get('excerpt'):
        t = BeautifulSoup(a['html'], 'lxml').get_text(' ')
        a['excerpt'] = re.sub(r'\s+', ' ', t).strip()[:220]
    a['excerpt'] = re.sub(r'\s+', ' ', a['excerpt']).strip()
    if len(a['excerpt']) > 200:
        a['excerpt'] = a['excerpt'][:200].rsplit(' ', 1)[0] + '…'
ART_ORDER = sorted(ART, key=lambda p: ART[p]['iso'], reverse=True)

# ------------------------------------------------------------------ helpers
def rel_root(path):
    if path == '/404/':
        return BASE
    depth = len([x for x in path.strip('/').split('/') if x])
    return '../' * depth


class Ctx:
    root = ''


def url(path):
    if not path:
        return '#'
    if path.startswith(('http', 'mailto:', 'tel:', '#')):
        return path
    return Ctx.root + path.lstrip('/')


def asset(p):
    return Ctx.root + 'assets/' + p + ('?v=' + VERSION if p.endswith(('.css', '.js')) else '')


def img(src, alt='', sizes='100vw', cls='', loading='lazy', fetch=None, width=None):
    if not src or src not in MANIFEST:
        return Markup('')
    m = MANIFEST[src]
    ws = m['widths']
    srcset = ', '.join(f"{Ctx.root}assets/img/{m['name']}-{w}.webp {w}w" for w in ws)
    pick = ws[-1] if width is None else next((w for w in ws if w >= width), ws[-1])
    h = round(m['h'] * ws[-1] / m['w'])
    a = f' class="{cls}"' if cls else ''
    f = ' fetchpriority="high"' if fetch else ''
    return Markup(f'<img src="{Ctx.root}assets/img/{m["name"]}-{pick}.webp" srcset="{srcset}" sizes="{sizes}" width="{ws[-1]}" height="{h}" alt="{htmlmod.escape(alt)}" loading="{loading}" decoding="async"{a}{f}>')


def img_url(src, w=1600):
    if not src or src not in MANIFEST:
        return ''
    m = MANIFEST[src]
    pick = next((x for x in m['widths'] if x >= w), m['widths'][-1])
    return f"{Ctx.root}assets/img/{m['name']}-{pick}.webp"


def abs_img(src):
    if not src or src not in MANIFEST:
        return DOMAIN + '/assets/og.jpg'
    m = MANIFEST[src]
    return f"{DOMAIN}/assets/img/{m['name']}-{m['widths'][-1]}.webp"


KNOWN = set()


COSMO_H2 = {  # all-caps source headings -> readable case (same wording)
    'АКВА-ПІЛІНГ': 'Аква-пілінг та безін’єкційна мезотерапія з апаратом AQUA JET 5000',
    'БАГАТОФУНКЦІОНАЛЬНИЙ': 'Багатофункціональний косметологічний апарат ALVI PRAGUE E-6',
    'DMK': 'DMK — світовий лідер у корекції шкіри',
    'PCA SKIN': 'PCA SKIN-пілінги',
    'DERMALOGICA': 'Dermalogica',
}


def restructure_cosmo(h):
    """Structure-only cleanup of the legacy cosmetology page: headings, real lists, merged broken lines.
    Wording is kept; only dash-prefixed pseudo-lists become <ul> and caps headings get normal case."""
    soup = BeautifulSoup(h, 'html.parser')
    nodes = [n for n in soup.contents if getattr(n, 'name', None)]
    out, section = [], None
    DASH = re.compile(r'^\s*[-–—]\s*')

    def only_strong(p):
        txt = p.get_text(' ', strip=True)
        st = ' '.join(x.get_text(' ', strip=True) for x in p.find_all(['strong', 'b']))
        return txt and st and len(st) >= len(txt) - 2

    def imgs_of(p):
        return [i.extract() for i in p.find_all('img')]

    # merge "…косметологічних" + "патологій…" (paragraph broken mid-sentence)
    merged = []
    for n in nodes:
        if merged and n.name == 'p' and merged[-1].name == 'p' and not n.find('img') and not merged[-1].find('img'):
            prev = merged[-1].get_text(strip=True)
            cur = n.get_text(strip=True)
            if prev and cur and prev[-1].isalpha() and cur[0].islower() and not only_strong(merged[-1]):
                merged[-1].append(' ' + cur)
                continue
        merged.append(n)
    nodes = merged

    items, pend = [], []

    def flush():
        for im in pend:
            pp = soup.new_tag('p'); pp.append(im); out.append(pp)
        pend.clear()
        if items:
            ul = soup.new_tag('ul')
            for t in items:
                li = soup.new_tag('li'); li.string = t.rstrip(';').rstrip('.') if not t.endswith('..') else t; ul.append(li)
            out.append(ul); items.clear()

    for n in nodes:
        if n.name == 'ul':
            ims = imgs_of(n)
            if not n.get_text(strip=True):
                flush(); pend.extend(ims)
                continue
        if n.name != 'p':
            flush(); out.append(n); continue
        txt = re.sub(r'\.(?=[А-ЯІЇЄҐA-Z])', '. ', n.get_text(' ', strip=True))
        key = next((k for k in COSMO_H2 if txt.upper().replace('“', '').replace('”', '').startswith(k)), None)
        if key and only_strong(n) and not txt.endswith('!'):
            flush(); ims = imgs_of(n)
            hh = soup.new_tag('h2'); hh.string = COSMO_H2[key]; out.append(hh)
            pend.extend(ims)
            section = key; continue
        if only_strong(n) and txt.endswith('!'):
            flush(); pp = soup.new_tag('p'); st = soup.new_tag('strong'); st.string = re.sub(r'!+$', '!', txt); pp.append(st); out.append(pp)
            continue
        if only_strong(n) and len(txt) < 120:
            flush(); ims = imgs_of(n)
            hh = soup.new_tag('h3'); hh.string = txt.rstrip('.').rstrip(':') + (':' if txt.endswith(':') else ''); out.append(hh)
            pend.extend(ims)
            continue
        limit = 400 if section == 'DMK' else 160
        is_dash = bool(DASH.match(txt))
        ends_semi = txt.endswith(';')
        in_list_section = section in ('DMK', 'DERMALOGICA') and len(txt) < limit and not only_strong(n)
        cont = items and len(txt) < limit and (items[-1].endswith(';') or in_list_section)
        if (is_dash or ends_semi or cont or in_list_section) and txt:
            pend.extend(imgs_of(n))
            for part in re.split(r';\s+(?=[-–—])', txt):
                part = DASH.sub('', part).strip()
                if section == 'DERMALOGICA':
                    part = re.sub(r'(\S)\s*[-–]\s', r'\1 — ', part, count=1)
                items.append(part)
            continue
        flush()
        if not txt and not n.find('img'):
            continue
        out.append(n)
    flush()
    return ''.join(str(x) for x in out)


PAGE_TITLES = {'/': 'Головна сторінка «Вік здоров’я»', '/video/': 'Відео', '/partners/': 'Партнери', '/articles/': 'Статті',
               '/services/': 'Послуги', '/tsiny/': 'Ціни', '/doctors/': 'Лікарі', '/pakety/': 'Check-up пакети',
               '/kontakty/': 'Контакти', '/pro-nas/': 'Про клініку', '/photo/': 'Фото', '/3d-tur/': '3D-тур',
               '/medychnyj-turyzm/': 'Медичний туризм', '/nashe-obladnannya-dlya-kosmetologiyi/': 'Обладнання та препарати для косметології'}


def page_title(path):
    if path in D['services']:
        return D['services'][path]['name']
    if path in D['doctors']:
        return D['doctors'][path]['name']
    if path in D['articles']:
        return D['articles'][path]['title']
    return PAGE_TITLES.get(path, 'Детальніше')


def fix_html(h, alt=''):
    """Rewrite migrated HTML: local responsive images, relative internal links, lazy video."""
    if not h:
        return Markup('')
    soup = BeautifulSoup(f'<div id="__r">{h}</div>', 'lxml')
    r = soup.find(id='__r')
    for im in r.find_all('img'):
        src = im.get('src')
        if src not in MANIFEST:
            im.decompose(); continue
        new = BeautifulSoup(str(img(src, im.get('alt') or alt, '(max-width: 800px) 100vw, 760px', ' '.join(im.get('class') or []))), 'lxml').find('img')
        im.replace_with(new)
    for a in r.find_all('a'):
        hrf = a.get('href', '')
        if 'l.facebook.com/l.php' in hrf:  # unwrap Facebook redirect wrappers
            q = parse_qs(urlparse(hrf).query).get('u')
            if q:
                hrf = q[0]
                a['href'] = hrf
                a['rel'] = 'noopener'
        hrf = re.sub(r'[?&]fbclid=[^&#]*', '', hrf)
        a['href'] = hrf
        p = re.sub(r'^https?://(www\.)?vikzdorovia\.com\.ua', '', hrf)
        if p != hrf or (hrf.startswith('/') and not hrf.startswith('//')):
            if '/wp-content/' in p:
                a['href'] = DOMAIN + p
                continue
            path = unquote(p.split('#')[0].split('?')[0]) or '/'
            if not path.endswith('/'):
                path += '/'
            path = ALIAS.get(path, path)
            # unknown legacy page -> nearest existing parent section
            while path != '/' and path not in KNOWN:
                path = ALIAS.get(path.rstrip('/').rsplit('/', 1)[0] + '/', path.rstrip('/').rsplit('/', 1)[0] + '/')
            a['href'] = url(path)
            a.attrs.pop('target', None)
            if a.get_text(strip=True).startswith(('http', 'www.')):
                a.string = page_title(path)
    for v in r.find_all('video'):
        v['preload'] = 'none'
        v['playsinline'] = ''
    for y in r.find_all('div', class_='yt'):
        y['aria-label'] = alt or 'Відео'
    # wrap tables for overflow
    for t in r.find_all('table'):
        w = soup.new_tag('div', attrs={'style': 'overflow-x:auto'})
        t.wrap(w)
    out = ''.join(str(c) for c in r.contents)
    return Markup(out)


def first_para(h, limit=260):
    s = BeautifulSoup(h or '', 'lxml')
    for p in s.find_all('p'):
        t = re.sub(r'\s+', ' ', p.get_text(' ')).strip()
        if len(t) > 60:
            return t if len(t) <= limit else t[:limit].rsplit(' ', 1)[0] + '…'
    return ''


def split_intro(h):
    """Split migrated service html: lead paragraph(s) before first h2 vs rest."""
    soup = BeautifulSoup(f'<div id="__r">{h}</div>', 'lxml')
    r = soup.find(id='__r')
    intro, rest, seen = [], [], False
    for c in list(r.contents):
        if getattr(c, 'name', None) in ('h2', 'section') or (getattr(c, 'name', None) == 'div' and c.get('class')):
            seen = True
        (rest if seen else intro).append(str(c))
    return ''.join(intro), ''.join(rest)


def toc_from(h):
    soup = BeautifulSoup(f'<div id="__r">{h}</div>', 'lxml')
    r = soup.find(id='__r')
    items = []
    for i, h2 in enumerate(r.find_all('h2')):
        t = re.sub(r'\s+', ' ', h2.get_text(' ')).strip().rstrip(':')
        h2['id'] = f's{i + 1}'
        items.append((h2['id'], t))
    return ''.join(str(c) for c in r.contents), items


def plural(n, one, few, many):
    n = abs(n) % 100
    if 11 <= n <= 19: return many
    n %= 10
    if n == 1: return one
    if 2 <= n <= 4: return few
    return many


def money(v):
    try:
        f = float(str(v).replace(' ', '').replace('\xa0', '').replace(',', '.').replace('..', '.'))
    except ValueError:
        return v
    s = f'{int(f):,}'.replace(',', ' ') if f == int(f) else f'{f:,.2f}'.replace(',', ' ')
    return s


def jsonld(o):
    return Markup('<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + '</script>')


ICONS = {
    'arrow': '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
    'arrow-left': '<path d="M19 12H5"/><path d="m11 18-6-6 6-6"/>',
    'arrow-up-right': '<path d="M7 17 17 7"/><path d="M8 7h9v9"/>',
    'phone': '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>',
    'pin': '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    'clock': '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    'mail': '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
    'search': '<circle cx="11" cy="11" r="7.5"/><path d="m21 21-4.3-4.3"/>',
    'menu': '<path d="M4 7h16M4 12h16M4 17h10"/>',
    'x': '<path d="M18 6 6 18M6 6l12 12"/>',
    'chev': '<path d="m6 9 6 6 6-6"/>',
    'chev-r': '<path d="m9 18 6-6-6-6"/>',
    'check': '<path d="M20 6 9 17l-5-5"/>',
    'check-circle': '<path d="M22 11.1V12a10 10 0 1 1-5.9-9.1"/><path d="m22 4-10 10-3-3"/>',
    'shield': '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
    'award': '<circle cx="12" cy="8" r="6"/><path d="M15.5 13 17 22l-5-3-5 3 1.5-9"/>',
    'users': '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
    'bed': '<path d="M2 4v16M2 8h18a2 2 0 0 1 2 2v10M2 17h20M6 8v9"/>',
    'stethoscope': '<path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6 6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3"/><path d="M8 15v1a6 6 0 0 0 6 6 6 6 0 0 0 6-6v-4"/><circle cx="20" cy="10" r="2"/>',
    'microscope': '<path d="M6 18h8M3 22h18M14 22a7 7 0 1 0 0-14h-1M9 14h2M9 12a2 2 0 0 1-2-2V6h6v4a2 2 0 0 1-2 2Z"/><path d="M12 6V3a1 1 0 0 0-1-1H9a1 1 0 0 0-1 1v3"/>',
    'pulse': '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    'calendar': '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    'heart': '<path d="M19 14c1.5-1.5 3-3.2 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.8 0-3 .5-4.5 2-1.5-1.5-2.7-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4 3 5.5l7 7Z"/>',
    'plane': '<path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/>',
    'globe': '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    'home': '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
    'car': '<path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9L18 10l-2.7-3.6A2 2 0 0 0 13.7 6H8.3a2 2 0 0 0-1.6.8L4 10l-2.5 1.1C.7 11.3 0 12.1 0 13v3c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><circle cx="17" cy="17" r="2"/>',
    'wind': '<path d="M17.7 7.7a2.5 2.5 0 1 1 1.8 4.3H2M9.6 4.6A2 2 0 1 1 11 8H2M12.6 19.4A2 2 0 1 0 14 16H2"/>',
    'lock': '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    'star': '<path d="m12 2 3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21l1.2-6.8-5-4.9 6.9-1z"/>',
    'file': '<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5z"/><path d="M14 2v6h6M16 13H8M16 17H8M10 9H8"/>',
    'play': '<path d="M8 5.5v13l11-6.5z"/>',
    'image': '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.1-3.1a2 2 0 0 0-2.8 0L6 21"/>',
    'video': '<path d="m22 8-6 4 6 4V8Z"/><rect x="2" y="6" width="14" height="12" rx="2"/>',
    'box': '<path d="M21 8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4a2 2 0 0 0 1-1.7Z"/><path d="m3.3 7 8.7 5 8.7-5M12 22V12"/>',
    'cube': '<path d="M21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><path d="m7.5 4.2 9 5.2M3.3 7 12 12l8.7-5M12 22V12"/>',
    'handshake': '<path d="m11 17 2 2a1 1 0 1 0 3-3"/><path d="m14 14 2.5 2.5a1 1 0 1 0 3-3l-3.9-3.9a3 3 0 0 0-4.2 0l-.9.9a1 1 0 1 1-3-3l2.8-2.8a5.8 5.8 0 0 1 7 .9l.2.2L22 9"/><path d="m21 3 1 11h-2M3 3 2 14l6.5 6.5a1 1 0 1 0 3-3M3 4h8"/>',
    'sparkle': '<path d="M9.9 15.5A2 2 0 0 0 8.5 14l-6.1-1.6a.5.5 0 0 1 0-1L8.5 9.9A2 2 0 0 0 9.9 8.5l1.6-6.1a.5.5 0 0 1 1 0l1.6 6.1a2 2 0 0 0 1.4 1.4l6.1 1.6a.5.5 0 0 1 0 1L15.5 14a2 2 0 0 0-1.4 1.4l-1.6 6.1a.5.5 0 0 1-1 0z"/>',
    'baby': '<path d="M9 12h.01M15 12h.01M10 16c.5.3 1.2.5 2 .5s1.5-.2 2-.5"/><path d="M19 6.3a9 9 0 0 1 1.8 3.9 2 2 0 0 1 0 3.6 9 9 0 0 1-17.6 0 2 2 0 0 1 0-3.6A9 9 0 0 1 12 3c2 0 3.5 1.1 3.5 2.5s-.9 2.5-2 2.5c-.8 0-1.5-.4-1.5-1"/>',
    'syringe': '<path d="m18 2 4 4M17 7l3-3M19 9 8.7 19.3c-1 1-2.5 1-3.4 0l-.6-.6c-1-1-1-2.5 0-3.4L15 5M9 11l4 4M5 19l-3 3M14 4l6 6"/>',
    'facebook': '<path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/>',
    'instagram': '<rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><path d="M17.5 6.5h.01"/>',
    'youtube': '<path d="M2.5 17a24 24 0 0 1 0-10 2 2 0 0 1 1.4-1.4 49.6 49.6 0 0 1 16.2 0A2 2 0 0 1 21.5 7a24 24 0 0 1 0 10 2 2 0 0 1-1.4 1.4 49.6 49.6 0 0 1-16.2 0A2 2 0 0 1 2.5 17"/><path d="m10 15 5-3-5-3z"/>',
    'up': '<path d="m18 15-6-6-6 6"/>',
}


def icon(name, cls=''):
    c = f' class="{cls}"' if cls else ''
    fill = 'currentColor' if name in ('play',) else 'none'
    return Markup(f'<svg{c} viewBox="0 0 24 24" fill="{fill}" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{ICONS[name]}</svg>')


# ------------------------------------------------------------------ jinja
env = Environment(loader=FileSystemLoader(os.path.join(SRC, 'templates')), autoescape=select_autoescape(['html']), trim_blocks=True, lstrip_blocks=True)
env.globals.update(url=url, asset=asset, img=img, img_url=img_url, icon=icon, SITE=SITE, S=S, CATS=CATS, PARENTS=PARENTS, DOC=DOC,
                   PKG=PKG, PKG_ORDER=PKG_ORDER, ART=ART, plural=plural, money=money, jsonld=jsonld, fix_html=fix_html, VERSION=VERSION,
                   DOMAIN=DOMAIN, YEAR=TODAY.year)
env.filters['money'] = money

PAGES = []


def render(path, tpl, **ctx):
    Ctx.root = rel_root(path)
    ctx.setdefault('path', path)
    ctx['root'] = Ctx.root
    ctx['canonical'] = DOMAIN + path
    if ctx.get('title'):
        ctx['title'] = meta_title(ctx['title'])
    if path != '/404/':
        d0 = (ctx.get('desc') or '').strip()
        if len(d0) < 50:  # missing/too short in the original: take the page's own first meaningful paragraph
            probe = BeautifulSoup(env.get_template(tpl).render(**ctx), 'lxml')
            for el in probe.select('main .prose p, main .lead, main p'):
                tx = el.get_text(' ', strip=True)
                if el.find_parent(class_=['book', 'cta-strip', 'price-group', 'modal', 'card-box']) or tx.startswith('Ціни на послуги'):
                    continue
                if len(tx) > 60:
                    d0 = tx; break
            else:
                h = probe.find('h1')
                ht = h.get_text(' ', strip=True) if h else ''
                d0 = ht + ' — медичний центр «Вік здоров’я», Львів, вул. Погулянка, 6. Запис на консультацію ☎ (095) 332-78-14'
        ctx['desc'] = clip(d0, 160)
    out = env.get_template(tpl).render(**ctx)
    out = re.sub(r'\n\s*\n+', '\n', out)
    fp = os.path.join(OUT, path.strip('/'), 'index.html') if path != '/404/' else os.path.join(OUT, '404.html')
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, 'w', encoding='utf-8').write(out)
    if ctx.get('index', True) and path != '/404/':
        PAGES.append(path)


def redirect(path, to):
    Ctx.root = rel_root(path)
    target = url(to)
    fp = os.path.join(OUT, path.strip('/'), 'index.html')
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, 'w', encoding='utf-8').write(
        f'<!DOCTYPE html><html lang="uk"><head><meta charset="utf-8"><title>Переадресація…</title><meta name="robots" content="noindex">'
        f'<link rel="canonical" href="{DOMAIN}{to}"><meta http-equiv="refresh" content="0; url={target}"></head>'
        f'<body><p>Сторінку переміщено: <a href="{target}">{DOMAIN}{to}</a></p><script>location.replace("{target}"+location.hash)</script></body></html>')
    REDIRECTS.append((path, to))


REDIRECTS = []


def crumbs(*items):
    return [{'name': 'Головна', 'path': '/'}] + [{'name': n, 'path': p} for n, p in items]


def bc_ld(items):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': it['name'], 'item': DOMAIN + it['path']} for i, it in enumerate(items)]}


CLINIC_LD = {
    '@context': 'https://schema.org', '@type': 'MedicalClinic', 'name': SITE['full'], 'url': DOMAIN + '/',
    'telephone': '+380953327814', 'email': SITE['email'], 'logo': DOMAIN + '/assets/brand/logo.svg',
    'image': DOMAIN + '/assets/og.jpg', 'medicalSpecialty': ['Surgery', 'Otolaryngologic', 'Gynecologic', 'PlasticSurgery', 'Anesthesia', 'Urologic', 'Endocrine', 'Gastroenterologic', 'Cardiovascular', 'Neurologic', 'Dermatology'],
    'address': {'@type': 'PostalAddress', 'streetAddress': 'вул. Погулянка, 6', 'addressLocality': 'Львів', 'postalCode': '79000', 'addressCountry': 'UA'},
    'geo': {'@type': 'GeoCoordinates', 'latitude': SITE['geo'][0], 'longitude': SITE['geo'][1]},
    'openingHoursSpecification': [
        {'@type': 'OpeningHoursSpecification', 'dayOfWeek': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'], 'opens': '09:00', 'closes': '19:00'},
        {'@type': 'OpeningHoursSpecification', 'dayOfWeek': 'Saturday', 'opens': '09:00', 'closes': '16:00'}],
    'sameAs': [SITE['facebook'], SITE['instagram'], SITE['youtube']],
}


BRAND_RE = re.compile(r"\s*[-—–|]+\s*(медичний центр\s*)?[«\"]?Вік здоров[’']я[»\"]?\s*$", re.I)


def meta_title(t):
    t = BRAND_RE.sub('', t.strip()).strip(' -—|')
    return t if len(t) > 56 or re.search(r"Вік здоров['’]я", t) else f'{t} — Вік здоров’я'


def clip(t, n=160):
    t = re.sub(r'\s+', ' ', t).strip()
    if len(t) <= n:
        return t
    cut = t[:n].rsplit(' ', 1)[0].rstrip(',;:—–- ')
    return cut + '…'


# ------------------------------------------------------------------ build
def build():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(SRC, 'assets'), os.path.join(OUT, 'assets'))
    css_dir = os.path.join(OUT, 'assets', 'css')
    merged = open(os.path.join(css_dir, 'fonts.css'), encoding='utf-8').read() + open(os.path.join(css_dir, 'main.css'), encoding='utf-8').read()
    open(os.path.join(css_dir, 'main.css'), 'w', encoding='utf-8').write(merged)
    os.remove(os.path.join(css_dir, 'fonts.css'))

    KNOWN.update(S.keys())
    KNOWN.update(DOC.keys()); KNOWN.update(PKG.keys()); KNOWN.update(ART.keys())
    KNOWN.update(['/services/', '/doctors/', '/pakety/', '/tsiny/', '/articles/', '/pro-nas/', '/kontakty/', '/medychnyj-turyzm/', '/photo/', '/video/',
                  '/3d-tur/', '/partners/', '/polityka-konfidentsijnosti/', '/nashe-obladnannya-dlya-kosmetologiyi/'])

    # popular search suggestions (only names that exist)
    want = ['Відеогастроскопія', 'УЗД вагітних', 'Герніопластика', 'Тонзилектомія, Тонзилотомія', 'Лапароскопічна Холецистектомія']
    by_name = {S[p]['name']: p for p in S}
    hero_tags = [(n.split(',')[0], by_name[n]) for n in want if n in by_name]

    docs_feat = [p for p in DOC_ORDER if DOC[p]['bio'] and DOC[p]['photo']]
    render('/', 'home.html', title=meta_title(D['home_meta']['title'].replace(' - Вік здоров’я', '')),
           desc=D['home_meta']['desc'], hero_tags=hero_tags, docs=docs_feat[:12], arts=ART_ORDER[:3],
           partners=D['partners'], ld=[CLINIC_LD], body_class='page-home')

    # services hub
    render('/services/', 'services.html', title='Послуги медичного центру у Львові — Вік здоров’я',
           desc='Усі медичні послуги центру «Вік здоров’я» у Львові: хірургія, анестезіологія, консультації спеціалістів, УЗД, ендоскопія та лабораторна діагностика. Запис ☎ (095) 332-78-14',
           crumbs=crumbs(('Послуги', '/services/')), total=len(S))
    for p, sv in S.items():
        if sv['parent'] is None and p not in PARENTS:
            continue
        is_parent = sv['parent'] is None
        par = S[sv['parent']] if not is_parent else sv
        body, toc = toc_from(sv['html'])
        intro, rest = split_intro(body)
        docs = [d for d in sv['doctors'] if d in DOC]
        if not docs and not is_parent:
            docs = [d for d in par['doctors'] if d in DOC]
        cr = crumbs(('Послуги', '/services/'), (par['name'], par['path'])) if not is_parent else crumbs(('Послуги', '/services/'), (sv['name'], p))
        if not is_parent:
            cr.append({'name': sv['name'], 'path': p})
        title = sv['meta']['title'] or sv['h1']
        desc = sv['meta']['desc'] or first_para(sv['html'], 155)
        prices = sv['prices']
        render(p, 'service.html', sv=sv, par=par, is_parent=is_parent, intro=Markup(intro), rest=Markup(rest), toc=toc, docs=docs,
               prices=prices, crumbs=cr, title=meta_title(title), desc=desc, og=sv.get('thumb') or par.get('thumb'),
               ld=[bc_ld(cr), {'@context': 'https://schema.org', '@type': 'MedicalProcedure' if not is_parent else 'MedicalSpecialty' if False else 'MedicalWebPage',
                               'name': sv['h1'], 'url': DOMAIN + p, 'description': desc}],
               body_service=par['name'] if is_parent else sv['name'])
    for a, b in ALIAS.items():
        redirect(a, b)

    # prices
    render('/tsiny/', 'prices.html', title=meta_title(D['prices']['meta']['title']), desc=D['prices']['meta']['desc'],
           crumbs=crumbs(('Ціни', '/tsiny/')), groups=PRICE_GROUPS, total=PRICE_TOTAL)

    # doctors
    render('/doctors/', 'doctors.html', title='Лікарі медичного центру у Львові — Вік здоров’я',
           desc='Команда «Вік здоров’я»: хірурги, гінекологи, отоларингологи, анестезіологи та інші спеціалісти вищої категорії, кандидати й доктори медичних наук. Запис ☎ (095) 332-78-14',
           crumbs=crumbs(('Лікарі', '/doctors/')), order=DOC_ORDER, filters=DOC_FILTERS)
    for p in DOC_ORDER:
        dc = DOC[p]
        cr = crumbs(('Лікарі', '/doctors/'), (dc['name'], p))
        others = [x for x in DOC_ORDER if x != p and set(DOC[x]['dirs']) & set(dc['dirs'])][:4]
        desc = dc['meta']['desc'] if len(dc['meta']['desc'] or '') >= 50 else f"{dc['name']} — {dc['role_text']}. Медичний центр «Вік здоров’я», Львів. Запис ☎ (095) 332-78-14"
        render(p, 'doctor.html', dc=dc, crumbs=cr, others=others, title=meta_title(f"{dc['name']}, {dc['role_text'].split('.')[0][:40].rstrip(' ,')}" if dc.get('role_text') else dc['name']), desc=desc, og=dc['photo'],
               ld=[bc_ld(cr), {'@context': 'https://schema.org', '@type': 'Physician', 'name': dc['name'], 'description': dc['role_text'],
                               'image': abs_img(dc['photo']), 'url': DOMAIN + p, 'worksFor': {'@type': 'MedicalClinic', 'name': SITE['full']},
                               'address': CLINIC_LD['address'], 'telephone': CLINIC_LD['telephone']}])

    # packages
    render('/pakety/', 'packages.html', title='Check-up пакети обстежень у Львові — Вік здоров’я',
           desc='Комплексні Check-up програми медичного центру «Вік здоров’я»: жіночий, чоловічий, гінекологічний, урологічний, кардіологічний, терапевтичний та гастро. Разом — дешевше.',
           crumbs=crumbs(('Check-up пакети', '/pakety/')))
    for it in PKG_ORDER:
        pk = PKG[it['path']]
        cr = crumbs(('Check-up пакети', '/pakety/'), (pk['title'], it['path']))
        render(it['path'], 'package.html', pk=pk, crumbs=cr, title=meta_title(pk['meta']['title'] or pk['title']),
               desc=pk['meta']['desc'] or pk['sub'] or first_para(pk['html'], 155), og=pk['img'],
               others=[x['path'] for x in PKG_ORDER if x['path'] != it['path']][:3], ld=[bc_ld(cr)])

    # articles
    render('/articles/', 'articles.html', title='Статті та новини — Вік здоров’я',
           desc='Корисні статті лікарів медичного центру «Вік здоров’я» про здоров’я жінки й чоловіка, профілактику, хірургію та діагностику.',
           crumbs=crumbs(('Статті', '/articles/')), order=ART_ORDER)
    for p in ART_ORDER:
        a = ART[p]
        cr = crumbs(('Статті', '/articles/'), (a['title'], p))
        body, toc = toc_from(a['html'])
        rel = [x for x in ART_ORDER if x != p][:3]
        render(p, 'article.html', a=a, body=Markup(body), toc=toc, crumbs=cr, title=meta_title(a['meta']['title'] or a['title']),
               desc=a['meta']['desc'] or a['excerpt'], og=a['img'], rel=rel,
               ld=[bc_ld(cr), {'@context': 'https://schema.org', '@type': 'MedicalWebPage', 'headline': a['title'], 'datePublished': a['iso'],
                               'image': abs_img(a['img']), 'publisher': {'@type': 'MedicalClinic', 'name': SITE['full']}, 'inLanguage': 'uk'}])
    for p in D['articles']:
        if p not in ART:
            redirect(p, '/articles/')
    redirect('/novyny-i-statti1/', '/articles/')

    # static pages
    def mt(k, fallback):
        t = D['metas'].get(k, {}).get('title', '')
        return meta_title(t) if t and not t.startswith(fallback.split(' ')[0] + ' - ') else fallback

    render('/pro-nas/', 'about.html', title=meta_title(D['about_meta']['title']), desc=D['about_meta']['desc'],
           crumbs=crumbs(('Про клініку', '/pro-nas/')), team=[p for p in ['/doctors/savka-taras-bogdanovych/', '/doctors/iryna-savka/', '/doctors/yan-vares/', '/doctors/pidgirnyj-yaroslav-myhajlovych/'] if p in DOC],
           og='https://vikzdorovia.com.ua/wp-content/uploads/2021/12/img-2443-scaled.jpg')
    render('/medychnyj-turyzm/', 'tourism.html', title=meta_title(D['metas']['medychnyj-turyzm']['title']), desc=D['metas']['medychnyj-turyzm']['desc'],
           crumbs=crumbs(('Медичний туризм', '/medychnyj-turyzm/')))
    render('/kontakty/', 'contacts.html', title=meta_title(D['metas']['kontakty']['title']), desc=D['metas']['kontakty']['desc'],
           crumbs=crumbs(('Контакти', '/kontakty/')), ld=[CLINIC_LD])
    render('/photo/', 'photo.html', title='Фото медичного центру «Вік здоров’я» у Львові',
           desc='Фото операційної, палат, діагностичних кабінетів і рецепції медичного центру «Вік здоров’я» у Львові.',
           crumbs=crumbs(('Про клініку', '/pro-nas/'), ('Фото', '/photo/')), gallery=[g for g in D['gallery'] if g in MANIFEST])
    render('/video/', 'video.html', title='Відео — медичний центр «Вік здоров’я»',
           desc='Відео про роботу лікарів медичного центру «Вік здоров’я»: хірургія, ЛОР, гінекологія, гастроентерологія, анестезіологія.',
           crumbs=crumbs(('Про клініку', '/pro-nas/'), ('Відео', '/video/')), videos=D['videos'])
    redirect('/video/page/2/', '/video/')
    for a, b in D.get('legacy_redirects', []):
        redirect(a, b)
    render('/3d-tur/', 'tour.html', title='3D-тур медичним центром «Вік здоров’я»',
           desc='Віртуальна 3D-екскурсія медичним центром «Вік здоров’я» у Львові: рецепція, кабінети, операційна та палати.',
           crumbs=crumbs(('Про клініку', '/pro-nas/'), ('3D-тур', '/3d-tur/')))
    render('/partners/', 'partners.html', title='Партнери — медичний центр «Вік здоров’я»',
           desc='Лабораторії та страхові компанії — партнери медичного центру «Вік здоров’я» у Львові.',
           crumbs=crumbs(('Про клініку', '/pro-nas/'), ('Партнери', '/partners/')), partners=D['partners'], names=D['partner_names'])
    render('/nashe-obladnannya-dlya-kosmetologiyi/', 'prose_page.html', title='Обладнання та препарати для косметології — Вік здоров’я',
           desc='Апарати AQUA JET 5000, ALVI PRAGUE E-6 та інші: газорідинний пілінг, алмазна мікродермабразія, ультразвукова терапія у медичному центрі «Вік здоров’я».',
           crumbs=crumbs(('Про клініку', '/pro-nas/'), ('Обладнання для косметології', '/nashe-obladnannya-dlya-kosmetologiyi/')),
           h1='Обладнання та препарати для косметології', lead='Апаратні методики, які використовують косметологи медичного центру «Вік здоров’я».',
           body=fix_html(restructure_cosmo(D['cosmo_html'])), aside_book=True)
    render('/polityka-konfidentsijnosti/', 'prose_page.html', title='Політика конфіденційності — Вік здоров’я', desc='Політика обробки персональних даних сайту vikzdorovia.com.ua.',
           crumbs=crumbs(('Політика конфіденційності', '/polityka-konfidentsijnosti/')), h1='Політика конфіденційності', lead='',
           body=fix_html(D['policy_html']), aside_book=False)
    render('/404/', '404.html', title='Сторінку не знайдено — Вік здоров’я', desc='', index=False, crumbs=[])

    # search index
    idx = []
    for p in PARENTS:
        idx.append({'t': S[p]['name'], 'u': p.lstrip('/'), 'k': 'Напрямок', 's': S[p]['h1'], 'w': 30, 'pop': 1})
    for p, sv in S.items():
        if sv['parent']:
            idx.append({'t': sv['name'], 'u': p.lstrip('/'), 'k': S[sv['parent']]['name'], 's': sv['h1'], 'w': 10})
    for p in DOC_ORDER:
        idx.append({'t': DOC[p]['name'], 'u': p.lstrip('/'), 'k': 'Лікар', 's': DOC[p]['role_text'], 'w': 5})
    for it in PKG_ORDER:
        idx.append({'t': PKG[it['path']]['title'], 'u': it['path'].lstrip('/'), 'k': 'Check-up', 's': 'чекап пакет обстеження check up', 'w': 8})
    for p in ART_ORDER:
        idx.append({'t': ART[p]['title'], 'u': p.lstrip('/'), 'k': 'Стаття', 's': '', 'w': 0})
    for t, u, k in [('Ціни на послуги', 'tsiny/', 'Сторінка'), ('Контакти', 'kontakty/', 'Сторінка'), ('Медичний туризм', 'medychnyj-turyzm/', 'Сторінка'),
                    ('3D-тур клінікою', '3d-tur/', 'Сторінка'), ('Про клініку', 'pro-nas/', 'Сторінка')]:
        idx.append({'t': t, 'u': u, 'k': k, 's': '', 'w': 2})
    open(os.path.join(OUT, 'assets', 'js', 'search-index.js'), 'w', encoding='utf-8').write('window.VZ_INDEX=' + json.dumps(idx, ensure_ascii=False, separators=(',', ':')) + ';')

    # sitemap / robots / redirects map
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for p in PAGES:
        pr = '1.0' if p == '/' else '0.8' if p.count('/') <= 3 else '0.6'
        sm.append(f'  <url><loc>{DOMAIN}{p}</loc><lastmod>{TODAY.isoformat()}</lastmod><priority>{pr}</priority></url>')
    sm.append('</urlset>')
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write('\n'.join(sm))
    open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nDisallow: /wp-admin/\n\nSitemap: {DOMAIN}/sitemap.xml\n')
    open(os.path.join(OUT, '_redirects'), 'w').write('\n'.join(f'{a} {b} 301' for a, b in REDIRECTS) + '\n')
    # og image
    og_src = 'https://vikzdorovia.com.ua/wp-content/uploads/2021/04/img_8686.png'
    if og_src in MANIFEST:
        from PIL import Image
        m = MANIFEST[og_src]
        im = Image.open(os.path.join(OUT, 'assets', 'img', f"{m['name']}-{m['widths'][-1]}.webp")).convert('RGB')
        w, h = im.size; tw, th = 1200, 630
        sc = max(tw / w, th / h); im = im.resize((round(w * sc), round(h * sc)))
        l = (im.width - tw) // 2; t = (im.height - th) // 2
        im.crop((l, t, l + tw, t + th)).save(os.path.join(OUT, 'assets', 'og.jpg'), quality=82)
    print('pages', len(PAGES), 'redirects', len(REDIRECTS))


if __name__ == '__main__':
    build()
