"""Outils communs : ffmpeg, typo, pastilles, emojis, sons fabriqués par le code (aucun droit à payer)."""
import functools, json, math, os, re, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H, FPS = 1080, 1920, 30
POL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "polices")
def _ff():
    try:
        import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        import shutil; return shutil.which("ffmpeg") or "ffmpeg"
FFMPEG = _ff()
def ff(*a, **k):
    r = subprocess.run([FFMPEG, "-hide_banner", "-y", "-loglevel", "error", *map(str, a)], capture_output=True, **k)
    if r.returncode: raise SystemExit("Erreur ffmpeg : " + r.stderr.decode(errors="ignore")[-1500:])
    return r.stdout
MARQUE = {"principale": "#6C3BFF", "secondaire": "#C9B6FF", "clair": "#FFFFFF", "encre": "#1A1620", "police_titre": "Inter", "police_accent": "PlayfairDisplay-Italic", "police_main": "GloriaHallelujah",
          "sous_titres": "pastille", "motif": "✨", "compte": "ton.compte"}
def charge_marque(d):
    p = os.path.join(d, "marque.json")
    if os.path.exists(p): MARQUE.update(json.load(open(p, encoding="utf-8")))
    MARQUE["_dossier"] = d
def rgb(c, a=255):
    c = {"marque": MARQUE["principale"], "secondaire": MARQUE["secondaire"], "blanc": MARQUE["clair"], "encre": MARQUE["encre"], "vert": "#16A358", "rouge": "#E2343C"}.get(c, c).lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (a,)
def contraste(c):
    r, g, b = [(v / 255) ** 2.2 for v in rgb(c)[:3]]; return "encre" if .2126 * r + .7152 * g + .0722 * b > .42 else "blanc"
@functools.lru_cache(None)
def font(kind, size):
    n = {"titre": MARQUE["police_titre"], "accent": MARQUE["police_accent"], "main": MARQUE["police_main"], "semi": "Inter"}[kind]
    for p in (n, os.path.join(MARQUE.get("_dossier", "."), n), os.path.join(POL, n + ".ttf")):
        if os.path.isfile(p): f = ImageFont.truetype(p, int(size)); break
    else: raise SystemExit(f"Police introuvable : {n}")
    try:
        ax = f.get_variation_axes(); w = {"titre": 900, "semi": 650, "accent": 600}.get(kind, 500)
        f.set_variation_by_axes([min(a["maximum"], max(a["minimum"], w)) if a["name"] in (b"Weight", "Weight") else a["default"] for a in ax])
    except OSError: pass
    return f
EMO = ImageFont.truetype(os.path.join(POL, "NotoColorEmoji-extrait.ttf"), 109)
@functools.lru_cache(None)
def emoji(e, size):
    im = Image.new("RGBA", (150, 150)); ImageDraw.Draw(im).text((5, 5), e[0], font=EMO, embedded_color=True); b = im.getbbox()
    if not b: raise SystemExit(f"Emoji absent de la police fournie : {e} — choisis-en un plus courant.")
    im = im.crop(b); s = size / max(im.size); return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
ISE = re.compile(r"^[\U0001F000-\U0001FAFF\u203C\u2049\u231A-\u23F3\u2600-\u27BF\u2B00-\u2BFF\u27A1]")
@functools.lru_cache(None)
def pastille(texte, size, fg=None, bg="blanc", maxw=960, kind="titre", r=.22, lh=1.42, px=.42, ombre=True):
    """Texte façon story : une pastille par ligne, emojis compris. Pas d'emoji orphelin à la ligne."""
    fg = fg or (contraste(bg) if bg else "blanc"); f = font(kind, size); sp = f.getlength(" "); px = size * px if bg else 0
    lignes = []
    for para in texte.split("\n"):
        tks = []
        for w in para.split():
            if ISE.match(w) and tks: tks[-1].append(("e", w, size * 1.12))
            else: tks.append([("e", w, size * 1.12) if ISE.match(w) else ("t", w, f.getlength(w))])
        cur, cw = [], 0
        for g in tks:
            gw = sum(t[2] for t in g) + sp * (len(g) - 1)
            if cur and cw + sp + gw > maxw - 2 * px: lignes.append((cur, cw)); cur, cw = [], 0
            cw += (sp if cur else 0) + gw; cur += g
        lignes.append((cur, cw))
    if max(c for _, c in lignes) > maxw and size > 24: return pastille(texte, int(size * .92), fg, bg, maxw, kind, r, lh, px / size if bg else .42, ombre)
    lp = int(size * lh); wd = int(max(c for _, c in lignes) + 2 * px) + 4; im = Image.new("RGBA", (wd, lp * len(lignes) + 6)); d = ImageDraw.Draw(im); a, de = f.getmetrics()
    if bg:
        for j, (_, cw) in enumerate(lignes):
            x = (wd - cw - 2 * px) / 2; d.rounded_rectangle((x, j * lp, x + cw + 2 * px, (j + 1) * lp + 4), size * r, fill=rgb(bg))
    for j, (l, cw) in enumerate(lignes):
        x = (wd - cw) / 2; y = j * lp + (lp - a - de) / 2 + 2
        for t, s, w in l:
            if t == "t": d.text((x, y), s, font=f, fill=rgb(fg))
            else: e = emoji(s, int(size * 1.08)); im.alpha_composite(e, (int(x), max(0, int(j * lp + (lp - e.height) / 2 + 2))))
            x += w + sp
    return ombrer(im) if ombre else im
def ombrer(im, flou=14, dy=7, a=.45):
    p = flou * 3; o = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p)); s = Image.new("RGBA", im.size, (0, 0, 0, 255)); s.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    o.paste(s, (p, p + dy), s); o = o.filter(ImageFilter.GaussianBlur(flou)); o.alpha_composite(im, (p, p)); return o
def arrondi(im, r):
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    o = im.convert("RGBA"); o.putalpha(Image.fromarray(np.minimum(np.array(m), np.array(o.getchannel("A"))))); return o
def carte(w, h, r, c, a=255):
    im = Image.new("RGBA", (int(w), int(h))); ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=rgb(c, a)); return im
def degrade(w, h, a, b):
    g = (np.linspace(0, 1, h)[:, None] * .75 + np.linspace(0, 1, w)[None] * .25)[..., None]
    return Image.fromarray((np.array(rgb(a)[:3]) * (1 - g) + np.array(rgb(b)[:3]) * g).astype(np.uint8)).convert("RGBA")
def sortie(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def rebond(x, k=1.7): x = min(max(x, 0), 1); return 1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2
SR = 48000
@functools.lru_cache(None)
def son(n):
    r = np.random.default_rng(3); T = lambda d: np.arange(int(d * SR)) / SR
    if n == "woosh":
        t = T(.45); x = r.normal(size=len(t)); y = np.zeros_like(x); z = 0.; k = .02 + .3 * np.sin(np.pi * t / .45) ** 2
        for i in range(len(x)): z += k[i] * (x[i] - z); y[i] = z
        y *= np.sin(np.pi * t / .45) ** 2
    elif n == "pop": t = T(.09); y = np.sin(2 * np.pi * (420 * t + 2600 * t ** 2)) * np.exp(-t * 45)
    elif n == "clic": t = T(.03); y = r.normal(size=len(t)) * np.exp(-t * 260)
    elif n == "ding": t = T(1.1); y = (np.sin(2 * np.pi * 1318 * t) + .5 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t * 5)
    elif n == "notif": t = T(.5); y = np.sin(2 * np.pi * 880 * t) * np.exp(-t * 14) + np.where(t > .11, np.sin(2 * np.pi * 1318 * t) * np.exp(-np.maximum(t - .11, 0) * 11), 0)
    elif n in ("tic", "tac"): t = T(.05); y = np.sin(2 * np.pi * (1500 if n == "tic" else 1150) * t) * np.exp(-t * 110)
    else: raise SystemExit(f"Son inconnu : {n}")
    y[:48] *= np.linspace(0, 1, 48); return (y / abs(y).max()).astype(np.float32)
