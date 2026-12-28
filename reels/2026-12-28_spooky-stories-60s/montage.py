#!/usr/bin/env python3
"""Pub Spooky Stories « vendre en story en 60 s » — montage dédié (cadre + chrono + fausses stories).
Usage : montage.py <rush.MOV> [--photos t1,t2,…]   → work/…  puis spooky-60s_HD.mp4"""
import json, math, os, re, subprocess, sys, functools
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE, "../../tools")
sys.path.insert(0, TOOLS)
import types; sys.modules.setdefault("render_hd", types.ModuleType("render_hd"))   # plan de coupe non utilisé ici
from reel_v2 import font, put, ease_out, ease_back, rrect, shadowed, wrap, FD
import reel_v2 as rv
rv.FD = os.path.join(TOOLS, "fonts"); SFX = os.path.join(TOOLS, "sfx")
W, H, FPS = 1080, 1920, 30
PINK = (255, 0, 153, 255); WHITE = (255,) * 4; INK = (24, 20, 24, 255); SOFT = (255, 226, 243, 255); GREEN = (22, 163, 88, 255); RED = (226, 52, 60, 255)
A = lambda n: os.path.join(HERE, "assets", n)
RUSH = sys.argv[1] if len(sys.argv) > 1 else ""

# ───────── coupes ─────────
S = json.load(open(os.path.join(HERE, "segs.json"))); R = json.load(open(os.path.join(HERE, "words.json")))
KEEP = [k for k in range(len(S)) if k != 21]
# respirations (poids) : le temps de lire les stories ; ajustées pour que le chrono tombe pile à 0
HOLD = {6: 1.0, 7: .3, 8: .3, 9: .3, 10: .35, 11: .35, 16: 1.0, 19: .9, 20: .35, 23: .95, 25: .95, 26: 1.3, 28: .3, 29: .15}
FIXED = {0: .12, 1: .25, 30: .75, 32: .2, 38: .25, 40: .6}
def build():
    def dur(k, sc):
        a, b = S[k]; nxt = S[k + 1][0] - .05 if k + 1 < len(S) else 170.1
        s = a - .07; e = min(b + .11 + HOLD.get(k, 0) * sc + FIXED.get(k, 0), nxt)
        return s, max(2, round((e - s) * FPS))
    lo, hi = 0, 3
    for _ in range(40):
        m = (lo + hi) / 2
        n = sum(dur(k, m)[1] for k in KEEP if 1 <= k <= 30)
        lo, hi = (m, hi) if n < 60.5 * FPS else (lo, m)
    out, f = {}, 0
    for k in KEEP:
        s, n = dur(k, hi); out[k] = dict(s=s, n=n, f0=f, t0=f / FPS, t1=(f + n) / FPS); f += n
    return out, f, hi
SEG, NF, SC = build(); TOTAL = NF / FPS
C0 = SEG[1]["t0"]; C1 = SEG[30]["t1"]          # partie chrono
FIX = {"Feet": "Fit", "Basic": "Basic", "booty.": "", "Bootymax.": "Booty Max.", "Story.": "Stories.", "«": "", "»": "", "ne": "", "filles,": "filles,"}
WORDS = []
for k in KEEP:
    cur = []
    for w, a, b in R[k]:
        if k == 24 and w == "booty.": continue
        w = FIX.get(w, w) if w != "booty" else w
        if not w: continue
        t = lambda x: SEG[k]["t0"] + max(0, x - SEG[k]["s"])
        if cur and (w[0] in "'’-" or w in "!?"):
            cur[-1][0] += (" " if w in "!?" else "") + w; cur[-1][2] = t(b)
        elif cur and w == "Fit": cur[-1][0] += "-Fit"; cur[-1][2] = t(b)
        else: cur.append([w, t(a), t(b), k])
    WORDS.append(cur)
def tw(k, sub, n=0):
    """instant où le mot est prononcé"""
    h = [w for c in WORDS for w in c if w[3] == k and sub.lower() in w[0].lower()]
    return h[n][1]

# ───────── outils dessin ─────────
EMO = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
@functools.lru_cache(None)
def emoji(e, size):
    im = Image.new("RGBA", (150, 150)); ImageDraw.Draw(im).text((5, 5), e, font=EMO, embedded_color=True)
    im = im.crop(im.getbbox()); return im.resize((size, max(1, int(im.height * size / im.width))), Image.LANCZOS)
ISE = re.compile(r"^[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
def tokens(line, f, size):
    o = []
    for w in line.split(" "):
        o.append(("e", w[0], size * 1.12) if ISE.match(w) else ("t", w, f.getlength(w)))
    return o
@functools.lru_cache(None)
def box(text, size, fg=INK, bg=WHITE, maxw=700, kind="sans", px=None, r=14, lh=1.42):
    """texte façon story Insta : une pastille par ligne (gère les emojis)"""
    f = font(kind, size); sp = f.getlength(" "); px = size * .42 if px is None else px
    lines = []
    for para in text.split("\n"):
        cur, cw = [], 0
        for tk in tokens(para, f, size):
            if cur and cw + sp + tk[2] > maxw - 2 * px: lines.append((cur, cw)); cur, cw = [], 0
            cw += (sp if cur else 0) + tk[2]; cur.append(tk)
        lines.append((cur, cw))
    lhp = int(size * lh); wd = int(max(c for _, c in lines) + 2 * px) + 2
    im = Image.new("RGBA", (wd, lhp * len(lines) + 6)); d = ImageDraw.Draw(im); asc, desc = f.getmetrics()
    for j, (l, cw) in enumerate(lines):
        x0 = (wd - cw - 2 * px) / 2
        if bg: d.rounded_rectangle((x0, j * lhp, x0 + cw + 2 * px, (j + 1) * lhp + 4), r, fill=bg)
    for j, (l, cw) in enumerate(lines):
        x = (wd - cw) / 2; y = j * lhp + (lhp - asc - desc) / 2 + 2
        for ty, s, w in l:
            if ty == "t": d.text((x, y), s, font=f, fill=fg)
            else:
                e = emoji(s, int(size * 1.12)); im.alpha_composite(e, (int(x), max(0, int(j * lhp + (lhp - e.height) / 2 + 2))))
            x += w + sp
    return im
@functools.lru_cache(None)
def sbox(*a, **k): return shadowed(box(*a, **k), 14, (0, 6), 110)
@functools.lru_cache(None)
def pic(n, w=None):
    im = Image.open(A(n)).convert("RGBA")
    return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS) if w else im
def rounded(im, r):
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    o = im.convert("RGBA"); a = Image.fromarray(np.minimum(np.array(m), np.array(o.getchannel("A")))); o.putalpha(a); return o

# ───────── stories (dessinées en 720×1280) ─────────
SW, SH = 720, 1280
@functools.lru_cache(None)
def st_bg(bg, dark=70):
    if isinstance(bg, str):
        im = pic(bg).resize((SW, SH), Image.LANCZOS); im.alpha_composite(Image.new("RGBA", (SW, SH), (0, 0, 0, dark)))
    else:
        g = np.linspace(0, 1, SH)[:, None, None]; a, b = (np.array(c[:3]) for c in bg)
        im = Image.fromarray(np.broadcast_to(a * (1 - g) + b * g, (SH, SW, 3)).astype(np.uint8)).convert("RGBA")
    return im
class Story:
    def __init__(s, bg, items, idx=1, n=1, user="ta.coach.sportive", dark=70, tag=None):
        s.bg, s.items, s.idx, s.n, s.user, s.dark, s.tag = bg, items, idx, n, user, dark, tag
    def spr(s, t, prog=1.0):
        key = tuple(min(8, max(-1, int((t - it[0]) * FPS))) for it in s.items)
        return s._r(key, round(prog * 20))
    @functools.lru_cache(400)
    def _r(s, key, pg):
        im = st_bg(s.bg, s.dark).copy(); d = ImageDraw.Draw(im); bw = (SW - 48 - 8 * (s.n - 1)) / s.n
        for i in range(s.n):
            x = 24 + i * (bw + 8); d.rounded_rectangle((x, 24, x + bw, 32), 4, fill=(255, 255, 255, 255) if i < s.idx - 1 else (190, 190, 190, 255))
            if i == s.idx - 1: d.rounded_rectangle((x, 24, x + max(8, bw * pg / 20), 32), 4, fill=WHITE)
        d.ellipse((24, 52, 92, 120), fill=PINK); d.ellipse((29, 57, 87, 115), fill=WHITE); e = emoji("🍑" if "coach" in s.user else "👻", 40); im.alpha_composite(e, (38, 66))
        fc = WHITE if isinstance(s.bg, str) or s.bg[0][0] < 128 else INK
        d.text((108, 66), s.user, font=font("semi", 32), fill=fc)
        for k, it in zip(key, s.items):
            if k < 0: continue
            sp = it[1] if isinstance(it[1], Image.Image) else box(*it[1][0], **it[1][1])
            x = (k + 1) / 7; put(im, sp, it[2], it[3], scale=.6 + .4 * ease_back(x), alpha=min(1, x * 1.8), rot=it[4] if len(it) > 4 else 0)
        return rounded(im, 44)
def B(text, size=44, fg=INK, bg=WHITE, maxw=640, **k): return ((text, size, fg, bg, maxw), k)
def link(txt, size=44):
    t = box("🔗 " + txt, size, (20, 110, 230, 255), None, 640); im = rrect((t.width + 50, t.height + 34), 26, WHITE); im.alpha_composite(t, (25, 17)); return im
def calc_card():
    im = rrect((600, 430), 34, WHITE); d = ImageDraw.Draw(im)
    im.alpha_composite(box("🧮 TON CALCUL", 44, PINK, None, 560, kind="black"), (120, 24))
    for j, (a, b) in enumerate([("Ton poids", "… kg"), ("Tes séances", "… / sem."), ("Ton assiette", "… kcal")]):
        y = 112 + j * 74; d.rounded_rectangle((30, y, 570, y + 62), 18, fill=(245, 240, 244, 255))
        d.text((52, y + 11), a, font=font("semi", 32), fill=INK); f = font("sans", 32); d.text((548 - f.getlength(b), y + 11), b, font=f, fill=(140, 130, 140, 255))
    im.alpha_composite(box("= ce qui te manque", 40, WHITE, PINK, 560), (95, 348)); return im
T = SEG
bad = Story(((236, 236, 238), (206, 206, 212)), [
    (tw(4, "Hello"), B("Hello les filles ! 👋", 62, INK, WHITE, 690), 360, 360), (tw(5, "mon"), B("Mon accompagnement\nest disponible", 56, INK, WHITE, 690), 360, 570),
    (tw(6, "Voici"), B("Voici le lien\npour me payer 👇", 62, INK, WHITE, 690), 360, 810), (tw(6, "lien"), link("PAYER", 62), 360, 1010)], 1, 1)
def step(n, em, big, sub, k):
    return Story(((255, 236, 247), (255, 190, 226)), [
        (T[k]["t0"] + .05, B(f"STORY {n}", 60, WHITE, PINK, 640, kind="black"), 360, 300), (T[k]["t0"] + .12, emoji(em, 210), 360, 530),
        (T[k]["t0"] + .3, B(big, 62, INK, WHITE, 660, kind="black"), 360, 800), (T[k]["t0"] + .8, B(sub, 54, PINK, WHITE, 640), 360, 1010)], n, 4, "ta.sequence")
steps = {7: step(1, "🎯", "Une situation\nprécise", "que ta cible vit", 7), 8: step(2, "🤔", "Pourquoi elle a\nce problème", "fais-lui comprendre", 8),
         9: step(3, "💡", "Ce qu'elle peut\nfaire autrement", "explique-lui", 9), 10: step(4, "🎁", "Ton\naccompagnement", "seulement maintenant", 10)}
ex = {1: Story("gym.jpg", [
        (tw(12, "T'as"), B("T'as un abonnement\nchez Basic-Fit depuis\n+ de 3 mois", 53, INK, WHITE, 690), 360, 245), (tw(14, "T'y"), B("T'y vas chaque semaine", 54, INK, WHITE, 700), 360, 440),
        (tw(15, "Et"), B("Et pourtant ton booty…", 54, WHITE, PINK, 700), 360, 560), (tw(16, "pancake"), rounded(pic("pancake.jpg", 330).crop((0, 90, 330, 420)), 30), 360, 775, -5),
        (tw(16, "ressemble"), B("ressemble encore à\nun pancake sorti\nde la poêle 🥞", 56, INK, WHITE, 690), 360, 1085)], 1, 4),
      2: Story("salle.jpg", [
        (tw(17, "Mais"), B("Mais c'est normal 🩷", 62, WHITE, PINK, 700), 360, 300), (tw(18, "Contrairement"), B("Contrairement\nà ce que tu penses…", 58, INK, WHITE, 690), 360, 490),
        (tw(18, "suis"), B("je suis sûre\nque tu manges\nPAS ASSEZ 😱", 68, INK, WHITE, 690), 360, 755), (tw(19, "Et"), B("Et je vais\nte le prouver 👇", 60, WHITE, PINK, 690), 360, 1040)], 2, 4),
      3: Story("bol.jpg", [
        (tw(20, "Je"), B("Je te mets le lien\nd'un calculateur 👇", 58, INK, WHITE, 690), 360, 260), (tw(20, "calculateur"), link("CALCULATEUR", 54), 360, 440),
        (tw(22, "Voilà"), B("Voilà le calcul à faire :", 54, WHITE, PINK, 700), 360, 610), (tw(23, "tu"), calc_card(), 360, 920)], 3, 4),
      4: Story("barre.jpg", [
        (tw(24, "Et"), B("Et c'est EXACTEMENT\nce que je t'apprends\ndans mon programme", 53, INK, WHITE, 700), 360, 400), (tw(25, "Booty"), B("BOOTY MAX 🍑", 78, WHITE, PINK, 690, kind="black"), 360, 690),
        (tw(25, "Booty") + .3, link("JE VEUX LE PROGRAMME", 40), 360, 860)], 4, 4)}
# affichage à côté de la tête : (story, début, fin, étiquette, couleur, focus depuis)
def endspeech(k): return T[k]["t0"] + S[k][1] - T[k]["s"] + .06
SIDE = [(bad, tw(3, "en"), T[7]["t0"], "❌ La story qu'on voit partout", RED, endspeech(6))]
for n, k in enumerate((7, 8, 9, 10)): SIDE.append((steps[k], T[k]["t0"], T[k + 1]["t0"], f"Étape {n + 1} sur 4", PINK, None))
for n, (a, b, f) in enumerate(((12, 17, 16), (17, 20, 19), (20, 24, 23), (24, 26, 25))): SIDE.append((ex[n + 1], T[a]["t0"], T[b]["t0"], f"✅ L'exemple · story {n + 1}/4", GREEN, endspeech(f)))

# ───────── fond rose, chrono ─────────
@functools.lru_cache(None)
def pinkbg():
    g = (np.linspace(0, 1, H)[:, None] * .75 + np.linspace(0, 1, W)[None] * .25)[..., None]
    im = Image.fromarray((np.array([255, 0, 153]) * (1 - g) + np.array([255, 112, 196]) * g).astype(np.uint8)).convert("RGBA")
    ov = Image.new("RGBA", (W, H)); gh = pic("fantome.webp", 120)
    for j in range(9):
        for i in range(5): put(ov, gh, i * 250 + (j % 2) * 125 - 20, j * 230 + 60, rot=(-12, 10)[(i + j) % 2], alpha=.16)
    im.alpha_composite(ov); return im
@functools.lru_cache(200)
def ring(n, arc, red):
    q = 3; r = 100 * q; im = Image.new("RGBA", (2 * r, 2 * r)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=WHITE); d.ellipse((8 * q, 8 * q, 2 * r - 8 * q, 2 * r - 8 * q), outline=SOFT, width=15 * q)
    if arc: d.arc((8 * q, 8 * q, 2 * r - 8 * q, 2 * r - 8 * q), -90, -90 + arc * 1.5, fill=RED if red else PINK, width=15 * q)
    f = font("black", 86 * q); s = str(n); b = d.textbbox((0, 0), s, font=f); d.text((r - (b[0] + b[2]) / 2, r - (b[1] + b[3]) / 2), s, font=f, fill=RED if red else INK)
    return shadowed(im.resize((200, 200), Image.LANCZOS), 14, (0, 6), 120)
def draw_ring(c, t):
    left = 60 - (t - C0); n = max(0, min(60, math.ceil(left - 1e-6)))
    t60 = tw(0, "60")
    if t < t60: return
    sp = ring(n, int(240 * max(0, min(1, left / 60))), n <= 5)
    if t < C0: put(c, sp, 180, 720, scale=1.15 * ease_back((t - t60) / .25)); return
    x = ease_out((t - C0) / .45); fr = left - math.floor(left) if 0 < left < 60 else 0
    pulse = 1 + (.12 if n <= 5 else .05) * max(0, (fr - .8) / .2 if fr > .8 else 0)
    if n == 0: pulse = 1 + .35 * ease_back((t - C0 - 60) / .25)
    put(c, sp, 180 + (912 - 180) * x, 720 + (412 - 720) * x, scale=pulse)

# ───────── sous-titres ─────────
CH = []
def balance(ws):
    """coupe en groupes équilibrés (pas de mot orphelin)"""
    L = lambda x: len(" ".join(w[0] for w in x)); best = {0: (0, [])}
    for j in range(1, len(ws) + 1):
        for i in range(max(0, j - 5), j):
            g = ws[i:j]; n = L(g)
            if i not in best or (n > 21 and len(g) > 1): continue
            p = (17 - n) ** 2 if n < 17 else 0
            p += 60 * sum(bool(re.search(r"[,.!?]$", w[0])) for w in g[:-1]) - (40 if re.search(r"[,.!?]$", g[-1][0]) else 0) + 25
            if g[-1][0].lower() in ("de", "à", "en", "un", "la", "le", "du", "que", "tes", "ton", "te", "me", "je", "tu", "ce", "et", "des", "une", "3", "mon", "lui", "6", "qu'elle", "basic"): p += 45
            c = best[i][0] + p
            if j not in best or c < best[j][0]: best[j] = (c, best[i][1] + [g])
    return best[len(ws)][1]
for c in WORDS:
    if c: CH += balance(c)
def cap_draw(c, t, y):
    for i, ch in enumerate(CH):
        nx = CH[i + 1][0][1] if i + 1 < len(CH) else TOTAL
        if ch[0][1] - .03 <= t < min(nx - .03, ch[-1][2] + .3):
            act = max([j for j, w in enumerate(ch) if w[1] - .03 <= t] or [0]); sp = cap_spr(tuple(re.sub(r"[.,]$", "", w[0]) for w in ch), act)
            put(c, sp, W / 2, y, scale=.88 + .12 * ease_out((t - ch[0][1] + .03) / .12)); return
@functools.lru_cache(300)
def cap_spr(ws, act):
    size = 76; f = font("black", size)
    while f.getlength(" ".join(ws)) > 900: size -= 3; f = font("black", size)
    sp = f.getlength(" ") * 1.15; wd = [f.getlength(w) for w in ws]; tot = sum(wd) + sp * (len(ws) - 1)
    im = Image.new("RGBA", (int(tot) + 70, int(size * 1.6))); d = ImageDraw.Draw(im); x = 35; yy = size * .16
    for j, w in enumerate(ws):
        if j == act: d.rounded_rectangle((x - 15, yy - 2, x + wd[j] + 15, yy + size * 1.24), 18, fill=PINK)
        d.text((x, yy), w, font=f, fill=WHITE, stroke_width=0 if j == act else 5, stroke_fill=(20, 10, 18, 255)); x += wd[j] + sp
    return shadowed(im, 10, (0, 5), 150)

# ───────── inserts partie 3 ─────────
def pop(c, spr, t, t0, t1, x, y, rot=0, dy=0):
    if t0 <= t < t1:
        i = (t - t0) / .28; o = min(1, (t1 - t) / .12); put(c, spr, x, y + dy, scale=(.7 + .3 * ease_back(i)) * (.92 + .08 * o), alpha=min(1, i * 2) * o, rot=rot)
@functools.lru_cache(64)
def composer(txt, cur, day):
    im = st_bg(((70, 50, 92), (28, 22, 40))).copy(); d = ImageDraw.Draw(im)
    d.line((44, 50, 84, 90), fill=WHITE, width=6); d.line((84, 50, 44, 90), fill=WHITE, width=6); f = font("sans", 52); d.text((600, 46), "Aa", font=f, fill=WHITE)
    b = box(day, 46, WHITE, PINK, 640); im.alpha_composite(b, ((SW - b.width) // 2, 190))
    if txt: b = box(txt, 62, WHITE, None, 640, lh=1.3); im.alpha_composite(b, ((SW - b.width) // 2, 460))
    if cur: d.rectangle((356, 760, 364, 840), fill=WHITE)
    b = box("0 story publiée", 42, (220, 210, 230, 255), (90, 74, 110, 255), 640); im.alpha_composite(b, ((SW - b.width) // 2, 1080))
    return shadowed(rounded(im, 44).resize((376, 668), Image.LANCZOS), 18, (0, 10), 130)
TITRES = ["La basique", "Prise de\nconscience", "La preuve\nsociale", "L'avantage\nconcurrentiel", "Éducation\n+ vente", "Curiosité\net FOMO"]
@functools.lru_cache(None)
def tcard(i, on):
    im = rrect((440, 226), 36, PINK if on else WHITE); fg, nb = (WHITE, WHITE) if on else (INK, PINK); d = ImageDraw.Draw(im)
    d.text((30, 14), str(i + 1), font=font("serif_i", 84), fill=nb); b = box(TITRES[i], 46, fg, None, 440, kind="black", px=0, lh=1.15); im.alpha_composite(b, ((440 - b.width) // 2 + 36, (226 - b.height) // 2 + 4))
    return shadowed(im, 14, (0, 8), 110)
def arrow():
    im = Image.new("RGBA", (170, 230)); d = ImageDraw.Draw(im); d.line((85, 12, 85, 200), fill=WHITE, width=26); d.line((18, 128, 85, 208, 152, 128), fill=WHITE, width=26, joint="curve")
    for p in ((85, 12), (18, 128), (152, 128)): d.ellipse((p[0] - 13, p[1] - 13, p[0] + 13, p[1] + 13), fill=WHITE)
    b = Image.new("RGBA", im.size); b.paste(PINK, (0, 0), im); o = Image.new("RGBA", (190, 250)); o.alpha_composite(b, (12, 14)); o.alpha_composite(im, (4, 4)); return shadowed(o, 10, (0, 4), 120)
ARROW = arrow()
WB = shadowed(pic("workbook.png", 860), 22, (0, 14), 110)
DIANE = shadowed(rounded(pic("diane.png", 940), 28), 18, (0, 10), 130); EMI = shadowed(rounded(pic("emilie.png", 960), 34), 22, (0, 12), 120)
def seqmini(n): return shadowed(ex[n].spr(999).resize((236, 420), Image.LANCZOS), 12, (0, 8), 130)
MINI = {}
CUTS = []   # plans plein écran roses : (début, fin)
g0 = tw(34, "6"); g1 = T[36]["t0"]; CUTS.append((g0, g1))
e0 = tw(37, "je"); e1 = T[39]["t0"]; CUTS.append((e0, e1))
p0, p1 = tw(33, "Spooky"), g0; CUTS.append((p0, p1))
q0, q1 = tw(29, "appelle"), T[30]["t0"]; CUTS.append((q0, q1))
d0, d1 = endspeech(26) - .5, T[27]["t0"]; CUTS.append((d0, d1))
ENC = [tw(35, "encore", i) for i in range(3)]

def compose(t, k, src):
    s = T[k]; z = 1.0 if KEEP.index(k) % 2 == 0 else 1.07
    if k in (31, 32): z = 1.08
    z += .012 * (t - s["t0"])
    kk = ease_out((t - C0) / .45) if t < C1 else 1 - ease_out((t - C1) / .4)
    if t < C0: kk = 0
    cut = any(a <= t < b for a, b in CUTS)
    if kk > 0 or cut: c = pinkbg().copy()
    if not cut:
        x, y, w, h = [a + (b - a) * kk for a, b in zip((0, 0, 1080, 1920), (170, 300, 886, 1360))]; w, h = int(w), int(h)
        ws = 1080 / z; hs = min(1920, h / w * ws); fy = 250 * kk; x0 = (1080 - ws) * (0 if k in (31, 32) else .75 if k > 2 else .45); y0 = fy + (1920 - fy - hs) * .3 if kk < 1 else 250 + (z - 1) * 300
        y0 = min(y0, 1920 - hs); fr = src.resize((w, h), Image.LANCZOS if kk in (0, 1) else Image.BILINEAR, (x0, y0, x0 + ws, y0 + hs))
        if kk <= 0: c = fr.convert("RGBA")
        else:
            r = int(54 * kk); b = int(9 * kk); bd = rrect((w + 2 * b, h + 2 * b), r + b, WHITE); bd.alpha_composite(rounded(fr, r), (b, b)); c.alpha_composite(bd, (int(x) - b if x > b else 0, int(y) - b if y > b else 0))
    caps = 1330 if d0 <= t < d1 else 1232
    # accroche
    if t < T[1]["t0"]:
        put(c, sbox("VENDRE EN STORY", 92, INK, WHITE, 960, "black"), W / 2, 330, scale=1 + .06 * max(0, 1 - t / .3))
        if t > tw(0, "moins") - .1: x = (t - tw(0, "moins") + .1) / .25; put(c, sbox("en moins de 60 secondes", 66, WHITE, PINK, 960), W / 2, 460, scale=.7 + .3 * ease_back(x), alpha=min(1, x * 2))
    pop(c, sbox("C'EST PARTI !", 104, WHITE, PINK, 960, "black"), t, tw(1, "C'est") + .05, T[2]["t0"], 450, 440, -5)
    pop(c, sbox("🏋️ Coach sportive", 66, INK, WHITE, 900, "black"), t, tw(2, "coach"), tw(3, "story"), 440, 420, -3)
    # stories à côté de la tête, puis en grand pendant les respirations
    for st, a, b, lab, col, fo in SIDE:
        if a <= t < b:
            q = ease_out((t - fo) / .22) if fo and t > fo else 0
            if q > 0: c.alpha_composite(Image.new("RGBA", (W, H), (60, 0, 36, int(150 * q))))
            i = (t - a) / .28; first = st in (bad, steps[7], ex[1]); sx = -260 * (1 - ease_out(i)) if first else 0
            w = int(470 + (600 - 470) * q); sp = st.spr(t, min(1, (t - a) / (b - a))).resize((w, int(w * 16 / 9)), Image.LANCZOS)
            sp = shadowed(sp, 18, (0, 10), 140); put(c, sp, 256 + (480 - 256) * q + sx, 760 - 4 * q, scale=1 if first else .9 + .1 * ease_back(i))
            if q < .5: put(c, sbox(lab, 38, WHITE, col, 700), 36 + sbox(lab, 38, WHITE, col, 700).width / 2 - 20 , 305)
            if q > 0 and st is bad: put(c, emoji("❌", 300), 480, 760, scale=1.5 - .5 * ease_out((t - fo) / .25), alpha=q)
    pop(c, sbox("Ça donnerait ça 👇", 58, INK, WHITE, 900, "black"), t, tw(11, "Ça"), T[12]["t0"], 330, 450, -3)
    # comparaison
    if d0 <= t < d1:
        for st, x, lab, col, dl in ((bad, 290, "❌ Story au pif", RED, 0), (ex[1], 795, "✅ Séquence", GREEN, .22)):
            i = (t - d0 - dl) / .28
            if i > 0:
                put(c, shadowed(st.spr(999).resize((420, 747), Image.LANCZOS), 18, (0, 10), 140), x, 890, scale=.7 + .3 * ease_back(i), rot=(2, -2)[x > 500], alpha=min(1, i * 2)); put(c, sbox(lab, 52, WHITE, col, 500, "black"), x, 1225, scale=min(1, i))
    if T[27]["t0"] <= t < q0 and not cut:
        a = T[27]["t0"]; n = min(4, 1 + int((t - a) / ((q0 - a) / 4)))
        put(c, shadowed(ex[n].spr(999, 1).resize((470, 836), Image.LANCZOS), 18, (0, 10), 140), 256, 760, scale=.93 + .07 * ease_back(((t - a) % ((q0 - a) / 4)) / .2)); lab = sbox("✅ La séquence", 38, WHITE, GREEN, 700); put(c, lab, 36 + lab.width / 2 - 20, 305)
    pop(c, sbox("« Mais c'est\ntellement moi ! » 😳", 50, INK, WHITE, 700, "sans"), t, tw(28, "comprendre"), T[29]["t0"], 290, 1080, -3)
    if q0 <= t < q1:
        for n in range(1, 5):
            i = (t - q0 - .1 * n) / .28
            if n not in MINI: MINI[n] = seqmini(n)
            if i > 0: put(c, MINI[n], 150 + 260 * (n - 1), 800, scale=.6 + .4 * ease_back(i), alpha=min(1, i * 2), rot=(-3, 2, -2, 3)[n - 1])
            if n < 4 and i > .8: put(c, sbox("→", 64, WHITE, PINK, 200, "black"), 280 + 260 * (n - 1), 800)
        lab = sbox("1 séquence = 4 stories", 56, INK, WHITE, 1000, "black"); put(c, lab, 420, 420, scale=.8 + .2 * ease_back((t - q0) / .25))
    # partie 3
    a, b = tw(31, "improviser"), T[33]["t0"]
    if a <= t < b:
        dd = tw(32, "tous"); j = 0 if t < dd else 1 + min(2, int((t - dd) / ((b - dd) / 3)))
        full = "Euh… je poste quoi aujourd'hui ? 😅"; n = int((t - a) * 34); txt = full if t >= dd else full[:n].rstrip()
        pop(c, composer(txt, int(t * 3) % 2 == 0, ("LUNDI · 8h02", "MARDI · 8h02", "MERCREDI · 8h02", "JEUDI · 8h02")[j]), t, a, b, 206, 690, -2)
    if p0 <= t < p1:
        put(c, WB, W / 2, 740, scale=.8 + .2 * ease_back((t - p0) / .3), rot=-3); put(c, pic("fantome.webp", 210), 900, 420 + 14 * math.sin(t * 5), rot=10, scale=min(1, (t - p0) / .2)); put(c, sbox("Spooky Stories", 80, WHITE, INK, 900, "serif_i"), 420, 330)
    if g0 <= t < g1:
        lab = sbox("6 séquences à dupliquer", 62, INK, WHITE, 1000, "black"); put(c, lab, W / 2, 310, scale=.8 + .2 * ease_back((t - g0) / .25))
        done = sum(t >= e for e in ENC)
        for i in range(6):
            x = (t - g0 - .12 - .27 * i) / .25
            if x > 0:
                pu = max([0] + [1 - abs(t - e - .1) / .12 for e in ENC]); on = done and (t - ENC[done - 1]) < .3 and i % 3 == done - 1
                put(c, tcard(i, bool(on)), 290 + 500 * (i % 2), 500 + 254 * (i // 2), scale=(.7 + .3 * ease_back(x)) * (1 + .04 * pu), alpha=min(1, x * 2))
    pop(c, DIANE, t, T[36]["t0"] + .02, e0, W / 2, 420, -1.5)
    if e0 <= t < e1: put(c, EMI, W / 2, 740, scale=.8 + .2 * ease_back((t - e0) / .28), rot=1.5)
    if T[39]["t0"] <= t < T[40]["t0"]:
        for i, x in enumerate((330, 540, 750)): put(c, ARROW, x, 1480 + 34 * math.sin(t * 9 - i * .7), scale=ease_back((t - T[39]["t0"] - .1 * i) / .25))
        pop(c, WBS, t, tw(39, "récupérer"), T[40]["t0"], 240, 560, -4)
    a, b = tw(40, "première"), tw(40, "Je")
    pop(c, sbox("✅ Séquence 1 : la basique", 58, INK, WHITE, 960, "black"), t, a, TOTAL + 1, W / 2, 330, -2)
    pop(c, sbox("à tester dès aujourd'hui", 54, WHITE, PINK, 900), t, tw(40, "dès"), TOTAL + 1, W / 2, 445, -2)
    pop(c, emoji("🩷", 170), t, tw(40, "compte"), TOTAL + 1, 215, 760, -8, 10 * math.sin(t * 7))
    if t < C1: draw_ring(c, t)
    if C0 + 60 <= t < C1: pop(c, sbox("Temps écoulé ✅", 54, WHITE, GREEN, 700, "black"), t, C0 + 60.05, C1 + 1, 300, 740, -4)
    cap_draw(c, t, caps)
    # éclair de transition
    for tf in (C0, C1):
        if 0 <= t - tf < .2: c.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(170 * (1 - (t - tf) / .2)))))
    return c
WBS = shadowed(pic("workbook.png", 500), 18, (0, 10), 120)

GRADE = "eq=contrast=1.05:brightness=0.025:saturation=1.08"
def frames(k, n0=0, n=None):
    s = T[k]; n = n or s["n"]
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", f"{s['s'] + n0 / FPS:.4f}", "-i", RUSH, "-map", "0:v:0", "-vf", f"fps={FPS},{GRADE},tpad=stop_mode=clone:stop_duration=1", "-frames:v", str(n), "-pix_fmt", "rgb24", "-f", "rawvideo", "-threads", "1", "-"], stdout=subprocess.PIPE)
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: raise SystemExit(f"image manquante, plan {k}")
        yield Image.frombuffer("RGB", (W, H), b)
    p.stdout.close(); p.wait()
def chunk(a):
    j, ks = a; out = os.path.join(HERE, "work", f"v{j:02d}.mp4")
    e = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-threads", "1", out], stdin=subprocess.PIPE)
    for k in ks:
        for i, im in enumerate(frames(k)): e.stdin.write(compose((T[k]["f0"] + i) / FPS, k, im).convert("RGB").tobytes())
    e.stdin.close()
    if e.wait(): raise SystemExit("encodage")
    return out
def photos(ts):
    def one(t):
        k = [k for k in KEEP if T[k]["t0"] <= t][-1]; return compose(t, k, next(frames(k, int((t - T[k]["t0"]) * FPS), 1)))
    ims = [one(t).convert("RGB").resize((360, 640), Image.LANCZOS) for t in ts]; cols = 6
    sh = Image.new("RGB", (365 * cols, 645 * math.ceil(len(ims) / cols)))
    for i, m in enumerate(ims): sh.paste(m, (i % cols * 365, i // cols * 645)); ImageDraw.Draw(sh).text((i % cols * 365 + 6, i // cols * 645 + 6), f"{ts[i]:.1f}", fill="yellow", font=font("sans", 24))
    return sh
# ───────── son ─────────
def audio():
    sr = 48000; N = int(TOTAL * sr); raw = os.path.join(HERE, "work", "voix.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", RUSH, "-map", "0:a:0", "-ac", "1", "-ar", str(sr), "-af", "highpass=f=80,afftdn=nr=8:nf=-60", "-c:a", "pcm_f32le", "-f", "f32le", raw], check=True)
    v = np.fromfile(raw, np.float32); o = np.zeros(N + sr, np.float32)
    for k in KEEP:
        a = int(T[k]["s"] * sr); n = int((min(S[k][1] + .13, T[k]["s"] + T[k]["n"] / FPS) - T[k]["s"]) * sr); x = v[a:a + n].copy()
        r = int(.02 * sr); x[:r] *= np.linspace(0, 1, r); x[-2 * r:] *= np.linspace(1, 0, 2 * r); i = int(T[k]["t0"] * sr); o[i:i + n] += x
    vp = os.path.join(HERE, "work", "v.f32"); o[:N].tofile(vp)
    L = "highpass=f=80,acompressor=threshold=-38dB:ratio=2.5:attack=8:release=120:makeup=1,"
    pr = subprocess.run(["ffmpeg", "-f", "f32le", "-ar", "48000", "-ac", "1", "-i", vp, "-af", L + "loudnorm=I=-15:TP=-2:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(pr[pr.rindex("{"):pr.rindex("}") + 1])
    g = -17 - float(m["input_i"]); vq = os.path.join(HERE, "work", "v2.f32")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", "48000", "-ac", "1", "-i", vp, "-af", L + f"volume={g:.2f}dB,alimiter=limit=0.8:level=0", "-f", "f32le", "-ar", "48000", "-ac", "1", vq], check=True)
    mix = np.fromfile(vq, np.float32); mix = np.pad(mix, (0, max(0, N - len(mix))))[:N]
    lib = {}
    def add(n, t, vol, mx=None):
        if n not in lib: lib[n] = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(SFX, n + ".mp3"), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32); lib[n] = lib[n] / max(1e-6, abs(lib[n]).max())
        x = lib[n] if mx is None else lib[n][:int(mx * sr)]; i = int(max(0, t) * sr); x = x[:N - i]; x = x.copy(); f = min(len(x), 960); x[len(x) - f:] *= np.linspace(1, 0, f); mix[i:i + len(x)] += x * vol
    tt = np.arange(int(.05 * sr)) / sr
    for s in range(60):
        lo = s >= 55; f = 1500 if s % 2 else 1150; x = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 110) * (.11 if lo else .035); i = int((C0 + s) * sr); mix[i:i + len(x)] += x
    tt = np.arange(int(1.1 * sr)) / sr; x = (np.sin(2 * np.pi * 1318 * tt) + .5 * np.sin(2 * np.pi * 2637 * tt)) * np.exp(-tt * 5) * .13; i = int((C0 + 60) * sr); x = x[:N - i]; mix[i:i + len(x)] += x
    for t in (C0, C1, d0, q0, p0, e0): add("woosh", t - .05, .22)
    for a in SIDE:
        add("woosh" if a[0] in (bad, ex[1]) else "click1", a[1], .16)
        for it in a[0].items: add("pop", it[0], .10)
    add("pop", tw(0, "60"), .18); add("typing1", tw(31, "improviser"), .14, T[33]["t0"] - tw(31, "improviser"))
    for i in range(6): add("pop", g0 + .12 + .27 * i, .13)
    add("notif1", T[36]["t0"], .2); add("notif1", tw(28, "comprendre"), .13); add("click2", tw(40, "première"), .2)
    out = os.path.join(HERE, "work", "mix.wav"); np.stack([mix, mix], 1).astype(np.float32).tofile(out + ".raw")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", out + ".raw", "-af", "alimiter=limit=0.85:level=0", out], check=True); return out
if __name__ == "__main__":
    print(f"durée {TOTAL:.2f}s · chrono {C0:.2f}→{C0 + 60:.2f} (fin partie {C1:.2f}) · respiration ×{SC:.2f}", flush=True)
    if "--photos" in sys.argv:
        photos([float(x) for x in sys.argv[sys.argv.index("--photos") + 1].split(",")]).save(sys.argv[-1] if sys.argv[-1].endswith(".jpg") else os.path.join(HERE, "work", "photos.jpg"), quality=88); sys.exit()
    # 12 blocs équilibrés
    G, cur = [], []
    for k in KEEP:
        cur.append(k)
        if sum(T[x]["n"] for x in cur) > NF / 12: G.append(cur); cur = []
    if cur: G.append(cur)
    with ProcessPoolExecutor(4) as p: vs = list(p.map(chunk, enumerate(G)))
    a = audio(); l = os.path.join(HERE, "work", "l.txt"); open(l, "w").write("".join(f"file '{v}'\n" for v in vs))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", l, "-i", a, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", os.path.join(HERE, "spooky-60s_HD.mp4")], check=True)
    print("✓ terminé")
