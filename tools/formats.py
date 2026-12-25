"""
formats — дополнительные визуальные форматы Reels (дополняет reelkit, старые сцены не меняет).

Сцены: hook2, split, checklist, timer, quiz, table, wipe, myth, bignum, strike, phone, story, service, cta2.
Общие поля сцены: accent=(r,g,b) — цветовой акцент ролика (подставляет specs.new_reel).
Все моменты появления элементов заданы долями длины сцены, поэтому при озвучке растягиваются сами.
Каждый элемент рисуется один раз в 2x и кешируется (спрайт), дальше только накладывается — быстро и сглаженно.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import reelkit as rk
from reelkit import W, H, FB, FBo, FM, font, clamp, ease_out, ease_back, prog

BLUE = (56, 200, 255); GOLD = (255, 196, 46); LIME = (52, 211, 120); RED = (239, 68, 68)
WHITE = (255, 255, 255); MUTED = (165, 185, 205); INK = (4, 14, 26); CARD = (17, 30, 46)
S = 2                       # суперсэмплинг спрайтов
_sp, _bg = {}, {}

# ---------- спрайты ----------
def sprite(key, w, h, fn):
    if key not in _sp:
        im = Image.new("RGBA", (int(w * S), int(h * S)), (0, 0, 0, 0))
        fn(ImageDraw.Draw(im), im)
        _sp[key] = im.resize((int(w), int(h)), Image.LANCZOS)
    return _sp[key]

def put(img, sp, x, y, a=1.0, sc=1.0):
    """x, y — левый верхний угол спрайта при sc=1 (масштаб — от центра)."""
    if a <= 0.004: return
    if abs(sc - 1) > 0.003:
        nw, nh = max(2, int(sp.width * sc)), max(2, int(sp.height * sc))
        x += (sp.width - nw) / 2; y += (sp.height - nh) / 2
        sp = sp.resize((nw, nh), Image.BILINEAR)
    if a < 0.996:
        r, g, b, al = sp.split(); sp = Image.merge("RGBA", (r, g, b, al.point(lambda v: int(v * a))))
    x, y = int(round(x)), int(round(y))
    sx, sy = max(0, -x), max(0, -y)
    if sx >= sp.width or sy >= sp.height or x >= W or y >= H: return
    img.alpha_composite(sp, (max(0, x), max(0, y)), (sx, sy))

def wrap(s, path, size, maxw):
    f = font(path, size); out = []
    for part in s.split("\n"):
        cur = ""
        for w in part.split(" "):
            t = (cur + " " + w).strip()
            if f.getlength(t) <= maxw or not cur: cur = t
            else: out.append(cur); cur = w
        out.append(cur)
    return out

def block(s, path, size, col, maxw, align="c", lh=1.18, maxlines=4):
    """Многострочный текст: переносится по словам, при нехватке места уменьшается."""
    key = ("block", s, path, size, col, maxw, align, maxlines)
    if key in _sp: return _sp[key]
    while True:
        ls = wrap(s, path, size, maxw)
        if (len(ls) <= maxlines and max(font(path, size).getlength(l) for l in ls) <= maxw) or size <= 24: break
        size -= 2
    def fn(d, im):
        f = font(path, size * S)
        for i, l in enumerate(ls):
            x = {"c": (maxw * S - f.getlength(l)) / 2, "l": 0, "r": maxw * S - f.getlength(l)}[align]
            d.text((x, i * size * lh * S), l, font=f, fill=col + (255,))
    return sprite(key, maxw, len(ls) * size * lh + size * 0.25, fn)

def tint_bg(accent):
    if accent not in _bg:
        y = np.linspace(0, 1, H)[:, None]
        g = (np.array([5, 9, 16]) + np.array([4, 14, 24]) * y)[:, None, :].repeat(W, axis=1).reshape(H, W, 3)
        im = Image.fromarray(g.astype(np.uint8)).convert("RGBA")
        gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(gl)
        d.ellipse([-200, 150, 700, 900], fill=accent + (44,)); d.ellipse([500, 1050, 1300, 1800], fill=accent + (30,))
        gl = gl.filter(ImageFilter.GaussianBlur(170))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        for i in range(-H, W, 120): d.line([(i, H), (i + H, 0)], fill=(255, 255, 255, 7), width=2)
        _bg[accent] = Image.alpha_composite(Image.alpha_composite(im, gl), ov)
    return _bg[accent]

# ---------- значки ----------
def _check(d, cx, cy, r, col, w):
    d.line([(cx - r * .5, cy + r * .02), (cx - r * .12, cy + r * .4), (cx + r * .55, cy - r * .4)], fill=col, width=int(w), joint="curve")
def _cross(d, cx, cy, r, col, w):
    k = r * .4
    d.line([(cx - k, cy - k), (cx + k, cy + k)], fill=col, width=int(w)); d.line([(cx - k, cy + k), (cx + k, cy - k)], fill=col, width=int(w))
def mark(kind, size, bg, fg=WHITE):
    def fn(d, im):
        r = size * S / 2
        d.ellipse([2, 2, 2 * r - 2, 2 * r - 2], fill=bg + (255,))
        (_check if kind == "ok" else _cross)(d, r, r, r, fg + (255,), r * .2)
    return sprite(("mark", kind, size, bg, fg), size, size, fn)

def badge(s, bg, fg=INK, size=42, path=FB):
    w = font(path, size).getlength(s) + 64; h = size + 38
    def fn(d, im):
        d.rounded_rectangle([0, 0, w * S - 1, h * S - 1], h * S / 2, fill=bg + (255,))
        d.text((w * S / 2, h * S / 2), s, font=font(path, size * S), fill=fg + (255,), anchor="mm")
    return sprite(("badge", s, bg, fg, size, path), w, h, fn)

def card(w, h, border, fill=CARD, bw=4, r=34, fa=235):
    def fn(d, im): d.rounded_rectangle([bw, bw, w * S - bw, h * S - bw], r * S, fill=fill + (fa,), outline=border + (255,), width=bw * S)
    return sprite(("card", w, h, border, fill, bw, r, fa), w, h, fn)

def center(img, sp, y, a=1.0, sc=1.0, dx=0): put(img, sp, (W - sp.width) / 2 + dx, y, a, sc)
def io(t, s, tin=0.3, tout=0.2):
    """Прозрачность сцены: вход и выход; hold_in/hold_out — без затухания (непрерывный список между сценами)."""
    a = 1.0 if s.get("hold_in") else ease_out(prog(t, s["t0"], s["t0"] + tin))
    return a if s.get("hold_out") else a * (1 - prog(t, s["t1"] - tout, s["t1"]))
def at(t, s, frac, d=0.3): return ease_out(prog(t, s["t0"] + frac * (s["t1"] - s["t0"]), s["t0"] + frac * (s["t1"] - s["t0"]) + d))
def head(img, t, s, a, y=300):
    if s.get("h"): center(img, block(s["h"], FB, 70, WHITE, 940, maxlines=2), y, a)

# ---------- сцены ----------
def hook2(img, t, s):
    """Крючок: badge (плашка формата), lines=[(текст, цвет|None)], sub; align l|c; enter: slide|pop|drop."""
    lt = t - s["t0"]; out = 1 - prog(t, s["t1"] - 0.25, s["t1"]); ac = s["accent"]
    al = s.get("align", "c"); y = s.get("y", 560); x0 = 70 if al == "l" else (W - 940) / 2
    if s.get("badge"):
        b = badge(s["badge"], ac); a = ease_out(prog(lt, 0, .2)) * out
        put(img, b, x0 + 30 if al == "l" else (W - b.width) / 2, y - 130, a)
    sprs = [block(tx, FB, s.get("size", 124), col or WHITE, 910 if al == "l" else 940, al, 1.08, 3) for tx, col in s["lines"]]
    yy = y
    for i, sp in enumerate(sprs):
        p = prog(lt, .05 + i * .16, .4 + i * .16); a = ease_out(p) * out; e = ease_out(p)
        if s.get("enter", "slide") == "slide": put(img, sp, x0 + (30 if al == "l" else 0) - (1 - e) * 260, yy, a)
        elif s["enter"] == "pop": put(img, sp, x0 + (30 if al == "l" else 0), yy, a, .6 + .4 * ease_back(p))
        else: put(img, sp, x0 + (30 if al == "l" else 0), yy - (1 - ease_back(p)) * 160, a)
        yy += sp.height + 6
    if al == "l":
        hbar = int((yy - y - 20) * ease_out(prog(lt, 0, .5)))
        if hbar > 8: put(img, card(14, hbar, ac, ac, 1, 6, 255), 62, y + 8, out)
    if s.get("sub"):
        sp = block(s["sub"], FBo, 54, ac if al == "l" else WHITE, 900, al, maxlines=2)
        put(img, sp, x0 + (30 if al == "l" else 20), yy + 34, ease_out(prog(lt, .6, .9)) * out)

def split(img, t, s):
    """Разделённый экран: слева XATO (красный), справа TO'G'RI (зелёный)."""
    a = io(t, s); w, h, y = 472, 700, 520
    head(img, t, s, a, 320)
    for k, (x, col, lab, txt, kind, fr) in enumerate([
            (56, RED, "XATO", s["bad"], "no", 0.0), (W - 56 - w, LIME, "TO'G'RI", s["good"], "ok", 0.42)]):
        e = at(t, s, fr, .4); aa = e * a; dx = (1 - e) * (-300 if k == 0 else 300)
        put(img, card(w, h, col, (34, 16, 22) if k == 0 else (12, 36, 30)), x + dx, y, aa)
        m = mark(kind, 150, col); put(img, m, x + dx + (w - 150) / 2, y + 60, aa, .7 + .3 * ease_back(e))
        b = block(lab, FB, 60, col, w - 40); put(img, b, x + dx + 20, y + 240, aa)
        put(img, block(txt, FBo, 58, WHITE, w - 56, maxlines=6), x + dx + 30, y + 345, aa)

def checklist(img, t, s):
    """Чек-лист: items — весь список, k — номер пункта, который отмечается в этой сцене."""
    a = io(t, s); ac = s["accent"]; n = len(s["items"]); h = 176; gap = 26; y0 = 560
    center(img, block(s["h"], FB, 70, WHITE, 900, maxlines=2), 330, a)
    for i, (ti, su) in enumerate(s["items"]):
        y = y0 + i * (h + gap); cur = i == s["k"]; done = i < s["k"] or (cur and at(t, s, .35, .05) > 0)
        e = 1 if s["k"] else ease_out(prog(t, s["t0"] + .08 * i, s["t0"] + .08 * i + .3))
        put(img, card(940, h, ac if (cur or done) else (60, 78, 98)), 70, y, a * e * (1 if (cur or done) else .55))
        put(img, card(84, 84, ac if done else MUTED, INK, 4, 20, 255), 104, y + 46, a * e)
        if done:
            p = at(t, s, .35, .3) if cur else 1
            put(img, mark("ok", 84, ac, INK), 104, y + 46, a * p, .5 + .5 * ease_back(p))
        aa = a * e * (1 if (cur or done) else .5)
        put(img, block(ti, FBo, 50, WHITE, 760, "l", maxlines=1), 222, y + (36 if su else 58), aa)
        if su: put(img, block(su, FM, 40, ac if cur else MUTED, 760, "l", maxlines=1), 222, y + 102, aa)

def timer(img, t, s):
    """«1 daqiqada»: кольцо обратного отсчёта clock=(от, до) в секундах, под ним шаг."""
    a = io(t, s); ac = s["accent"]; p = prog(t, s["t0"], s["t1"]); c0, c1 = s["clock"]; sec = c0 + (c1 - c0) * p
    R = 190; cx, cy = W / 2, 500
    ring = Image.new("RGBA", (R * 4 + 80, R * 4 + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(ring); b = [40, 40, R * 4 + 40, R * 4 + 40]
    d.ellipse(b, outline=(255, 255, 255, 40), width=44); d.arc(b, -90, -90 + 360 * sec / 60, fill=ac + (255,), width=44)
    d.text((R * 2 + 40, R * 2 + 20), f"{int(math.ceil(sec))}", font=font(FB, 270), fill=WHITE + (255,), anchor="mm")
    d.text((R * 2 + 40, R * 2 + 190), "soniya", font=font(FM, 70), fill=MUTED + (255,), anchor="mm")
    ring = ring.resize((ring.width // 2, ring.height // 2), Image.LANCZOS)
    put(img, ring, cx - ring.width / 2, cy - ring.height / 2, 1.0 if s.get("solid") else a)
    center(img, block(s["h"], FB, 82, WHITE, 940, maxlines=2), 770, a, dx=(1 - ease_out(prog(t, s["t0"], s["t0"] + .35))) * 200)
    y = 980
    for i, (tx, kd) in enumerate(s["rows"]):
        e = at(t, s, .2 + i * .3); col = {"n": ac, "g": LIME, "r": RED}[kd]
        ln = block(tx, FBo, 50, WHITE, 760 if kd != "n" else 860, "c" if kd == "n" else "l", maxlines=2); h = ln.height + 60
        put(img, card(940, h, col), 70, y + (1 - e) * 40, a * e)
        if kd != "n": put(img, mark("ok" if kd == "g" else "no", 80, col), 106, y + (h - 80) / 2 + (1 - e) * 40, a * e)
        put(img, ln, 110 if kd == "n" else 214, y + 34 + (1 - e) * 40, a * e); y += h + 28

def quiz(img, t, s):
    """Викторина-чат: opts=[(буква, текст, разбор)]; mode: show | count | answer."""
    a = io(t, s); ac = s["accent"]; mode = s["mode"]; h = 236; y0 = 540
    center(img, block(s["h"], FB, 74, ac if mode == "answer" else WHITE, 940, maxlines=2), 330,
           a, .8 + .2 * ease_back(prog(t, s["t0"], s["t0"] + .4)))
    for i, (lt, tx, why) in enumerate(s["opts"]):
        y = y0 + i * (h + 34); L = i % 2 == 0; x = 56 if L else W - 56 - 900
        e = at(t, s, .02 + i * .3, .35) if mode == "show" else 1
        bad = s.get("right") is None or i != s["right"]; vc = RED if bad else LIME
        col = vc if mode == "answer" and at(t, s, .08 + i * .28, .05) > 0 else (70, 92, 118)
        put(img, card(900, h, col, (24, 40, 60), 4, 44), x + (1 - e) * (-200 if L else 200), y, a * e)
        ox = x + (1 - e) * (-200 if L else 200)
        put(img, badge(lt, ac if col not in (RED, LIME) else col, INK if col != RED else WHITE, 54), ox + 28, y + 70, a * e)
        put(img, block(tx, FBo, 48, WHITE, 700, "l", maxlines=3 if mode != "answer" else 2), ox + 170, y + (44 if mode != "answer" else 28), a * e)
        if mode == "answer":
            q = at(t, s, .08 + i * .28); put(img, block(why, FBo, 42, (255, 150, 150) if bad else (130, 240, 175), 700, "l", maxlines=1), ox + 170, y + 164, a * q)
    if mode == "count":
        n = 3 - min(2, int(prog(t, s["t0"], s["t1"]) * 3)); f = (prog(t, s["t0"], s["t1"]) * 3) % 1
        center(img, block(str(n), FB, 200, ac, 300), 1330, a * (1 - .5 * f), 1.25 - .3 * f)

def table(img, t, s):
    """Сравнение двух понятий: cols=[(имя, цвет)×2], rows=[(вопрос, левый, правый)], k — строка этой сцены."""
    a = io(t, s); y = 330; w = 460
    for j, (nm, col) in enumerate(s["cols"]):
        x = 64 + j * (w + 32); put(img, card(w, 120, col, col, 2, 30, 255), x, y, a)
        put(img, block(nm, FB, 58, INK, w - 40, maxlines=1), x + 20, y + 26, a)
    for i, (q, l, r) in enumerate(s["rows"]):
        if i > s["k"]: break
        cur = i == s["k"]; yy = 500 + i * 300; dim = 1 if cur else .62
        e = at(t, s, .02) if cur else 1
        center(img, block(q, FBo, 44, MUTED, 900), yy, a * e * dim)
        for j, tx in enumerate((l, r)):
            x = 64 + j * (w + 32); col = s["cols"][j][1]; e2 = at(t, s, .12 + j * .4) if cur else 1
            put(img, card(w, 200, col if cur else (60, 78, 98)), x, yy + 70 + (1 - e2) * 60, a * e2 * dim)
            sp = block(tx, FBo, 48, WHITE, w - 50, maxlines=3); put(img, sp, x + 25, yy + 70 + (200 - sp.height) / 2 + 4 + (1 - e2) * 60, a * e2 * dim)

def wipe(img, t, s):
    """OLDIN / KEYIN: экран перекрывается шторкой. side: 0 — до, 1 — после (шторка идёт снизу вверх)."""
    after = s["side"]; col = LIME if after else RED; p = ease_out(prog(t, s["t0"], s["t0"] + .55))
    edge = int(H * (1 - p)) if after else 0
    lay = tint_bg(col).copy(); a = 1.0
    b = badge("KEYIN" if after else "OLDIN", col, INK if after else WHITE, 74); center(lay, b, 330)
    center(lay, block(s["h"], FB, 84, WHITE, 940, maxlines=2), 500)
    lab, lvl, val = s["bar"]; q = at(t, s, .2, 1.0)
    center(lay, card(900, 230, (60, 78, 98)), 740); put(lay, block(lab, FM, 44, MUTED, 420, "l"), 130, 775)
    put(lay, block(val, FB, 52, col, 420, "r"), 530, 768)
    put(lay, card(820, 60, (50, 66, 84), (30, 44, 60), 1, 30, 255), 130, 870)
    put(lay, card(max(62, int(820 * lvl * q)), 60, col, col, 1, 30, 255), 130, 870)
    for i, tx in enumerate(s["pts"]):
        e = at(t, s, .35 + i * .22); y = 1030 + i * 130
        put(lay, mark("ok" if after else "no", 76, col), 100, y, e); put(lay, block(tx, FBo, 52, WHITE, 780, "l", maxlines=1), 204, y + 6, e)
    if edge > 0:
        if s.get("prev"): wipe(img, s["t0"] - .001, dict(s["prev"], t1=s["t0"]))
        img.paste(lay.crop((0, edge, W, H)), (0, edge)); ImageDraw.Draw(img).rectangle([0, edge - 10, W, edge], fill=col + (255,))
    else: img.paste(lay, (0, 0))

def myth(img, t, s):
    """Миф → штамп → факт."""
    a = io(t, s); ac = s["accent"]
    sp = block(f"«{s['claim']}»", FBo, 62, WHITE, 800, maxlines=4); h = sp.height + 130
    put(img, card(920, h, (90, 110, 134)), 80, 400, a); center(img, sp, 455, a)
    p = prog(t, s["t0"] + .3 * (s["t1"] - s["t0"]), s["t0"] + .3 * (s["t1"] - s["t0"]) + .22)
    if p > 0:
        def fn(d, im):
            d.rounded_rectangle([10, 10, 460 * S - 10, 170 * S - 10], 30 * S, outline=RED + (255,), width=12 * S, fill=(40, 8, 12, 235))
            d.text((230 * S, 85 * S), "MIF", font=font(FB, 120 * S), fill=RED + (255,), anchor="mm")
        if ("stamp", 1) not in _sp: _sp[("stamp", 1)] = sprite("stamp0", 460, 170, fn).rotate(9, expand=True, resample=Image.BICUBIC)
        st = _sp[("stamp", 1)]; put(img, st, 540, 400 + h - 110, a * p, 2.0 - 1.0 * ease_out(p))
    e = at(t, s, .45, .4); y = 400 + h + 170
    f = block(s["fact"], FBo, 60, WHITE, 800, maxlines=5); hh = f.height + 170
    put(img, card(920, hh, LIME, (12, 36, 30)), 80, y + (1 - e) * 120, a * e)
    b = badge("HAQIQAT", LIME, INK, 46); center(img, b, y - 40 + (1 - e) * 120, a * e); center(img, f, y + 85 + (1 - e) * 120, a * e)

def bignum(img, t, s):
    """Топ с гигантской цифрой; раскладка чередуется (n нечётное — слева, чётное — справа)."""
    a = io(t, s); ac = s["accent"]; L = s["n"] % 2 == 1; al = "l" if L else "r"; x = 80 if L else 80
    e = ease_back(prog(t, s["t0"], s["t0"] + .45))
    def fn(d, im): d.text((350 * S, 330 * S), str(s["n"]), font=font(FB, 620 * S), fill=ac + (255,), anchor="mm")
    num = sprite(("num", s["n"], ac), 700, 660, fn)
    put(img, num, (-90 if L else W - 610), 270 + (1 - e) * 200, a * clamp(e))
    q = at(t, s, .12); put(img, block(s["h"], FB, 96, WHITE, 920, al, 1.06, 2), x + (1 - q) * (-160 if L else 160), 960, a * q)
    q = at(t, s, .35); put(img, block(s["d"], FM, 56, MUTED, 920, al, maxlines=4), x, 1185, a * q)

def strike(img, t, s):
    """Список, который вычёркивается красной линией: items — весь список, ks — номера этой сцены."""
    a = io(t, s); ac = s["accent"]; h = 150; y0 = 570
    center(img, block(s["h"], FB, 76, WHITE, 940, maxlines=2), 340, a)
    for i, tx in enumerate(s["items"]):
        y = y0 + i * (h + 30); sp = block(tx, FBo, 56, WHITE, 800, "l", maxlines=1); tw = font(FBo, 56).getlength(tx)
        e = 1 if min(s["ks"]) else ease_out(prog(t, s["t0"] + .1 * i, s["t0"] + .1 * i + .3))
        if i < min(s["ks"]): p = 1
        elif i in s["ks"]: p = at(t, s, .12 + .42 * s["ks"].index(i), .4)
        else: p = 0
        put(img, card(940, h, ac if p > 0 else (60, 78, 98), (36, 16, 22) if p > 0 else CARD), 70, y, a * e)
        put(img, sp, 120, y + 40, a * e * (1 - .2 * p))
        if p > 0:
            put(img, card(max(16, int((min(tw, 800) + 30) * p)), 8, ac, ac, 1, 4, 255), 105, y + 74, a)
            put(img, mark("no", 70, ac), 910, y + 40, a * p, .5 + .5 * ease_back(p))

def phone(img, t, s):
    """Макет телефона: title, rows=[(текст, цвет значка)], tap — номер строки, куда нажать (или None), big — крупный значок."""
    a = io(t, s); ac = s["accent"]; center(img, badge(s["num"], ac, INK, 44), 270, a)
    center(img, block(s["h"], FB, 70, WHITE, 940, maxlines=1), 375, a)
    pw, ph = 620, 940; x = (W - pw) / 2; y = 490 + (1 - ease_out(prog(t, s["t0"], s["t0"] + .4))) * 60
    put(img, card(pw, ph, (120, 140, 160), (10, 18, 30), 6, 70, 255), x, y, a)
    put(img, card(150, 30, (30, 42, 56), (30, 42, 56), 1, 15, 255), x + pw / 2 - 75, y + 28, a)
    put(img, block(s["title"], FBo, 44, WHITE, pw - 90, "l", maxlines=1), x + 45, y + 90, a)
    for i, (tx, col) in enumerate(s.get("rows", [])):
        yy = y + 180 + i * 128; hit = s.get("tap") == i; q = at(t, s, .4, .25) if hit else 0
        put(img, card(pw - 60, 112, ac if q > 0 else (30, 46, 66), (22, 60, 66) if q > 0 else (20, 32, 48), 3, 26, 255), x + 30, yy, a, 1 + .04 * math.sin(math.pi * q))
        put(img, card(60, 60, col, col, 1, 16, 255), x + 52, yy + 26, a)
        put(img, block(tx, FBo, 38, WHITE, pw - 220, "l", maxlines=1), x + 136, yy + 34, a)
        if hit:
            r = prog(t, s["t0"] + .32 * (s["t1"] - s["t0"]), s["t0"] + .4 * (s["t1"] - s["t0"]) + .5)
            if 0 < r < 1:
                def fn(d, im): d.ellipse([8, 8, 232, 232], outline=WHITE + (255,), width=12)
                put(img, sprite("tap", 120, 120, fn), x + pw - 170, yy - 4, a * (1 - r), .5 + r)
    if s.get("big"):
        e = ease_back(at(t, s, .15, .5))
        def fp(d, im):
            c = 150 * S
            for k in range(5):
                r = (34 + k * 25) * S; d.arc([c - r, c - r * 1.15, c + r, c + r * 1.15], 150 + k * 8, 390 - k * 7, fill=ac + (255,), width=10 * S)
                d.line([(c + r * math.cos(math.radians(390 - k * 7)), c + r * 1.15 * math.sin(math.radians(390 - k * 7)))] * 2, fill=ac + (255,), width=1)
        fpr = sprite(("fp", ac), 300, 300, fp); put(img, fpr, x + pw / 2 - 150, y + 240, a, .6 + .4 * e)
        put(img, block(s["big"], FBo, 48, WHITE, pw - 100, maxlines=3), x + 50, y + 590, a)
        q = at(t, s, .55); put(img, mark("ok", 110, LIME, INK), x + pw / 2 - 55, y + 775, a * q, .5 + .5 * ease_back(q))

def story(img, t, s):
    """Мини-история «Muammo → Yechim»: mode=problem (text, note) или solve (items — весь список, ks — номера этой сцены)."""
    a = io(t, s)
    if s["mode"] == "problem":
        e = ease_back(prog(t, s["t0"], s["t0"] + .45)); center(img, badge("MUAMMO", RED, WHITE, 60), 360, a, .7 + .3 * e)
        sp = block(s["text"], FB, 82, WHITE, 800, maxlines=4); h = sp.height + 140; y = 520
        put(img, card(940, h, RED, (34, 16, 22)), 70, y + (1 - e) * 80, a); center(img, sp, y + 72 + (1 - e) * 80, a)
        q = at(t, s, .4); center(img, block(s["note"], FM, 52, MUTED, 860, maxlines=3), y + h + 60, a * q)
        q = at(t, s, .7, .4)
        def fn(d, im): d.polygon([(10 * S, 10 * S), (110 * S, 10 * S), (60 * S, 80 * S)], fill=LIME + (255,))
        center(img, sprite("arrow", 120, 90, fn), y + h + 260 + 14 * math.sin(t * 7), a * q); return
    center(img, badge("YECHIM", LIME, INK, 60), 330, a); center(img, block(s["h"], FB, 66, WHITE, 940, maxlines=2), 470, a)
    y0, st, n = 700, 190, len(s["items"]); f = []
    for i in range(n):
        f.append(1 if i < min(s["ks"]) else (at(t, s, .08 + .42 * s["ks"].index(i), .4) if i in s["ks"] else 0))
    ln = int((sum(f) - 1) * st)
    if ln > 12: put(img, card(10, ln, LIME, LIME, 1, 4, 255), 125, y0 + 50, a)
    for i, (ti, su) in enumerate(s["items"]):
        y = y0 + i * st; q = f[i]
        put(img, mark("ok", 100, LIME, INK), 80, y, a * q, .5 + .5 * ease_back(q))
        put(img, block(ti, FB, 56, WHITE, 780, "l", maxlines=1), 220 + (1 - q) * 120, y - 8, a * q)
        put(img, block(su, FM, 44, MUTED, 780, "l", maxlines=1), 220 + (1 - q) * 120, y + 66, a * q)

def service(img, t, s):
    """Карточка услуги с сайта в окне браузера: url, h, rows=[(метка|None, текст)], btn — кнопка внизу."""
    a = io(t, s); ac = s["accent"]; y = 330 + (1 - ease_out(prog(t, s["t0"], s["t0"] + .4))) * 90; w, h = 940, 1090
    put(img, card(w, h, (110, 130, 152), (12, 22, 36), 4, 44, 250), 70, y, a)
    put(img, card(w - 60, 92, (60, 78, 98), (24, 38, 56), 2, 46, 255), 100, y + 34, a)
    put(img, card(26, 26, ac, ac, 1, 13, 255), 130, y + 67, a); put(img, block(s["url"], FBo, 42, WHITE, 760, "l", maxlines=1), 180, y + 52, a)
    put(img, block(s["h"], FB, 76, WHITE, 840, "l", maxlines=2), 120, y + 180, a)
    y1 = y + 200 + block(s["h"], FB, 76, WHITE, 840, "l", maxlines=2).height
    for i, (lb, tx) in enumerate(s["rows"]):
        e = at(t, s, .1 + i * .2, .35); yy = y1 + 20 + i * 158
        put(img, card(w - 90, 136, ac if e > .5 else (60, 78, 98), (20, 34, 50), 3, 28), 115 + (1 - e) * 160, yy, a * e)
        put(img, badge(lb, ac, INK, 40) if lb else mark("ok", 78, ac, INK), 142 + (1 - e) * 160, yy + 29, a * e)
        put(img, block(tx, FBo, 48, WHITE, 680, "l", maxlines=1), 252 + (1 - e) * 160, yy + 38, a * e)
    q = at(t, s, .7); b = badge(s["btn"], ac, INK, 50); center(img, b, y + h - 130, a * q, (.8 + .2 * ease_back(q)) * (1 + .02 * math.sin(t * 7)))

def cta2(img, t, s):
    """Призыв: вопрос, действие, крупный адрес сайта, saqlab qo'ying. Всё появляется за 1.2 с."""
    lt = t - s["t0"]; ac = s["accent"]
    center(img, block(s["ask"], FB, 92, WHITE, 940, maxlines=2), 480, ease_out(prog(lt, 0, .25)))
    center(img, block(s["main"], FBo, 54, MUTED, 900, maxlines=2), 730, ease_out(prog(lt, .25, .5)))
    p = prog(lt, .5, .85); b = badge(s["tags"], ac, INK, 58); pulse = 1 + .025 * math.sin(max(0, lt - .9) * 7)
    center(img, b, 890, ease_out(p), (.7 + .3 * ease_back(p)) * pulse)
    q = ease_out(prog(lt, .8, 1.05)); center(img, block("Havola profilda", FBo, 48, ac, 900), 1025, q)
    q = ease_out(prog(lt, 1.0, 1.25)); center(img, block("Green IT • Qorovulbozor", FBo, 50, WHITE, 900), 1170, q)
    center(img, block("Saqlab qo'ying — kerak bo'ladi", FM, 46, MUTED, 900), 1250, q)

def _tinted(fn):
    def g(img, t, s):
        if not s.get("bg"): img.paste(tint_bg(s["accent"]), (0, 0))
        fn(img, t, s)
    return g
for _n, _f in dict(hook2=hook2, split=split, checklist=checklist, timer=timer, quiz=quiz, table=table, wipe=wipe,
                   myth=myth, bignum=bignum, strike=strike, phone=phone, story=story, service=service, cta2=cta2).items():
    rk.SCENES[_n] = _tinted(_f)
