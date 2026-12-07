"""Convert downloaded originals into responsive WebP variants + manifest.

Usage: python3 images.py <cache_dir>
Writes src/assets/img/*.webp and src/img-manifest.json
"""
import json, os, re, sys, hashlib
from PIL import Image, ImageOps

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = sys.argv[1]
OUT = os.path.join(SRC, 'assets', 'img')
os.makedirs(OUT, exist_ok=True)
data = json.load(open(os.path.join(SRC, 'data.json'), encoding='utf-8'))
WIDTHS = [480, 960, 1600]


def absu(u):
    u = u.strip()
    if u.startswith('/'):
        u = 'https://vikzdorovia.com.ua' + u
    return re.sub(r'^http://', 'https://', u)


def cache_name(a):
    return re.sub(r'[^\w.-]', '_', a.split('/uploads/')[-1] if '/uploads/' in a else a.split('/')[-1])


def slug(a):
    base = cache_name(a)
    base = re.sub(r'\.(jpe?g|png|gif|webp)$', '', base, flags=re.I).lower()
    base = re.sub(r'[^a-z0-9]+', '-', base).strip('-')[-48:].strip('-')
    return base + '-' + hashlib.md5(a.encode()).hexdigest()[:6]


manifest = {}
for u in data['images']:
    a = absu(u)
    f = os.path.join(CACHE, cache_name(a))
    if not os.path.exists(f):
        print('missing', a); continue
    try:
        im = Image.open(f)
        im = ImageOps.exif_transpose(im)
    except Exception as e:
        print('bad', a, e); continue
    alpha = im.mode in ('RGBA', 'LA', 'P') and ('transparency' in im.info or im.mode in ('RGBA', 'LA'))
    im = im.convert('RGBA' if alpha else 'RGB')
    W, H = im.size
    name = slug(a)
    widths = [w for w in WIDTHS if w < W] + [min(W, 1600)]
    widths = sorted(set(widths))
    for w in widths:
        out = os.path.join(OUT, f'{name}-{w}.webp')
        if not os.path.exists(out):
            r = im if w == W else im.resize((w, round(H * w / W)), Image.LANCZOS)
            r.save(out, 'WEBP', quality=80 if not alpha else 88, method=6)
    manifest[u] = {'name': name, 'w': W, 'h': H, 'widths': widths, 'alpha': alpha}
json.dump(manifest, open(os.path.join(SRC, 'img-manifest.json'), 'w'), indent=0)
total = sum(os.path.getsize(os.path.join(OUT, x)) for x in os.listdir(OUT))
print('images', len(manifest), 'files', len(os.listdir(OUT)), 'MB', round(total / 1e6, 1))
