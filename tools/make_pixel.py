import os, random
from PIL import Image, ImageDraw, ImageFont

FONT = os.environ.get("VT323", "/tmp/VT323-Regular.ttf")
OUT = "assets"
os.makedirs(OUT, exist_ok=True)
FS = 16  # tamano donde VT323 cae exacto en su cuadricula de pixeles
_font = ImageFont.truetype(FONT, FS)
_cache = {}

def glyph(ch):
    if ch in _cache:
        return _cache[ch]
    img = Image.new("L", (16, 24), 0)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    d.text((1, 2), ch, font=_font, fill=255)
    pts = [(x, y) for y in range(24) for x in range(16) if img.getpixel((x, y)) > 127]
    _cache[ch] = pts
    return pts

def text_pts(text, adv=6):
    out = []
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        for x, y in glyph(ch):
            out.append((x + i * adv, y, i))
    return out

def bounds(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)

def rects(pts, x0, y0, s, color):
    rows = {}
    for x, y, *_ in pts:
        rows.setdefault(y, set()).add(x)
    out = []
    for y, xs in rows.items():
        xs = sorted(xs)
        a = b = xs[0]
        for x in xs[1:]:
            if x != b + 1:
                out.append((a, y, b - a + 1)); a = x
            b = x
        out.append((a, y, b - a + 1))
    return "".join(f'<rect x="{x0 + a*s}" y="{y0 + y*s}" width="{n*s}" height="{s}" fill="{color}"/>' for a, y, n in out)

# ============ 1) BANNER PIXEL ============
random.seed(7)
px, W, H = 5, 160, 48
bands = [(0, "#050105"), (8, "#12040d"), (15, "#220817"), (22, "#3a0b26"),
         (29, "#5c0f38"), (35, "#8a1450"), (41, "#c2307f")]
def sky(y):
    c = bands[0][1]
    for start, col in bands:
        if y >= start:
            c = col
    return c

parts = [f'<rect x="0" y="{y*px}" width="{W*px}" height="{px}" fill="{sky(y)}"/>' for y in range(H)]
peaks = [(14, 20, 1.1), (142, 23, 1.0), (92, 13, 1.2)]
tops = []
for x in range(W):
    h = 0
    for cx, ph, sl in peaks:
        h = max(h, ph - abs(x - cx) * sl)
    tops.append(int(round(h)))

for _ in range(60):
    x, y = random.randrange(W), random.randrange(0, 30)
    if y >= H - tops[x] or (38 <= x <= 122 and 8 <= y <= 38):
        continue
    col = random.choice(["#FFFFFF", "#FFB6C1", "#FF69B4"])
    dur, beg = random.choice([2, 3, 4]), round(random.uniform(0, 3), 1)
    parts.append(f'<rect x="{x*px}" y="{y*px}" width="{px}" height="{px}" fill="{col}">'
                 f'<animate attributeName="opacity" values="1;0.15;1" dur="{dur}s" begin="{beg}s" repeatCount="indefinite"/></rect>')

for dy in range(-4, 5):
    for dx in range(-4, 5):
        if dx*dx + dy*dy <= 16 and (dx - 2)**2 + dy*dy > 12:
            parts.append(f'<rect x="{(10+dx)*px}" y="{(7+dy)*px}" width="{px}" height="{px}" fill="#FFD6E8"/>')

for x in range(W):
    t = tops[x]
    if t > 0:
        parts.append(f'<rect x="{x*px}" y="{(H-t)*px}" width="{px}" height="{t*px}" fill="#07020a"/>')
    if t >= 21:
        parts.append(f'<rect x="{x*px}" y="{(H-t)*px}" width="{px}" height="{(t-20)*px}" fill="#FFB6C1"/>')

def centered(text, s, y, color, adv=6, shadow=None):
    pts = text_pts(text, adv)
    x1, y1, x2, y2 = bounds(pts)
    pts = [(x - x1, y - y1, i) for x, y, i in pts]
    w = (x2 - x1 + 1) * s
    x0 = (W * px - w) // 2
    out = ""
    if shadow:
        out += rects(pts, x0 + s // 2, y + s // 2, s, shadow)
    out += rects(pts, x0, y, s, color)
    return out, (y2 - y1 + 1) * s

t_svg, t_h = centered("TOUKEN", 6, 9 * px, "#FFFFFF", adv=7, shadow="#FF1493")
sub_svg, _ = centered("Bolivia - Linux & Code", 3, 9 * px + t_h + 3 * px, "#FFB6C1")
parts += [t_svg, sub_svg]
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*px}" height="{H*px}" '
       f'viewBox="0 0 {W*px} {H*px}" shape-rendering="crispEdges">' + "".join(parts) + "</svg>")
open(f"{OUT}/pixel-banner.svg", "w", encoding="utf-8").write(svg)

# ============ 2) TEXTO QUE SE ESCRIBE (cambia las frases aqui) ============
LINES = [
    "Hola, bienvenido a mi perfil",
    "Python, Django y Docker",
    "Sistemas paralelos y machine learning",
    "Linux y Ubuntu todos los días",
    "Siempre construyendo algo nuevo",
]
S, ADV = 3, 6
CHAR_T, HOLD, GAP = 0.07, 1.6, 0.4
maxch = max(len(l) for l in LINES)
SW = maxch * ADV * S + 16 * S
allp = [p for l in LINES for p in text_pts(l, ADV)]
_, gy1, _, gy2 = bounds(allp)
SH = (gy2 - gy1 + 3) * S + 4 * S
total = sum(len(l) * CHAR_T + HOLD + GAP for l in LINES)

def kt(t):
    return min(max(t / total, 0.0), 1.0)

g, cur_times, cur_xs = [], [], []
t0 = 0.0
for line in LINES:
    x_off = (SW - len(line) * ADV * S) // 2
    end = t0 + len(line) * CHAR_T + HOLD
    by_char = {}
    for x, y, i in text_pts(line, ADV):
        by_char.setdefault(i, []).append((x, y - gy1 + 1, i))
    for i, pts in by_char.items():
        a = t0 + i * CHAR_T
        ks = f"0;{kt(a):.5f};{kt(end):.5f};1"
        g.append(f'<g opacity="0"><animate attributeName="opacity" dur="{total:.2f}s" repeatCount="indefinite" '
                 f'calcMode="discrete" keyTimes="{ks}" values="0;1;0;0"/>'
                 f'{rects(pts, x_off, 2*S, S, "#FF69B4")}</g>')
    for i in range(len(line) + 1):
        cur_times.append(t0 + i * CHAR_T); cur_xs.append(x_off + i * ADV * S)
    t0 = end + GAP

ct, cx = [0.0], [cur_xs[0]]
for t, x in zip(cur_times, cur_xs):
    if t > ct[-1]:
        ct.append(t); cx.append(x)
    elif t == ct[-1]:
        cx[-1] = x
if ct[-1] < total:
    ct.append(total - 0.0001); cx.append(cx[-1])
kts = ";".join(f"{kt(t):.5f}" for t in ct[:-1]) + ";1"
vals = ";".join(str(x) for x in cx[:-1]) + f";{cx[-1]}"
cursor = (f'<rect x="{cx[0]}" y="{2*S}" width="{4*S}" height="{(gy2-gy1+1)*S}" fill="#FF1493">'
          f'<animate attributeName="x" dur="{total:.2f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kts}" values="{vals}"/>'
          f'<animate attributeName="opacity" values="1;0;1" dur="0.9s" repeatCount="indefinite"/></rect>')
svg2 = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SW}" height="{SH}" viewBox="0 0 {SW} {SH}" '
        f'shape-rendering="crispEdges">' + "".join(g) + cursor + "</svg>")
open(f"{OUT}/pixel-typing.svg", "w", encoding="utf-8").write(svg2)
print("ok:", len(svg), "bytes banner,", len(svg2), "bytes typing")
