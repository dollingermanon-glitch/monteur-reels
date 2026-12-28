#!/usr/bin/env python3
"""Étape 3. Fabrique le Reel à partir de <dossier>/plan.json (format : references/format-du-plan.md).
Usage : monter.py <dossier> --verifier            contrôle le plan et écrit apercu.jpg (rapide)
        monter.py <dossier> --images 2.5,8,14.2   images précises
        monter.py <dossier>                       export final reel.mp4"""
import json, math, os, re, subprocess, sys, functools
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
import outils as o
from outils import W, H, FPS, rgb, pastille, ombrer, arrondi, carte, sortie, rebond, emoji, font
RYTHME = {"vif": (.06, .10), "normal": (.08, .16), "pose": (.12, .28)}
SUR = (36, 230, 1044, 1330)   # zone sûre : au-delà, l'interface d'Instagram ou le bouton de pub recouvre
TYPES = {"titre", "etiquette", "story", "image", "grille", "liste", "chiffre", "message", "emoji", "fleches", "comparaison", "suite"}
class Montage:
    def __init__(s, dos):
        s.dos = dos; o.charge_marque(dos); L = lambda n: json.load(open(os.path.join(dos, n), encoding="utf-8")); s.an, s.plan = L("analyse.json"), L("plan.json"); s.err, s.av = [], []; s.coupes(); s.charge(); s.sous_titres()
    # ── coupes et temps ──
    def coupes(s):
        P = s.plan; sup = {i for a, b in P.get("supprimer", []) for i in range(a, b + 1)}; cor = {int(k): v for k, v in P.get("corrections", {}).items()}; res = {int(k): float(v) for k, v in P.get("respirations", {}).items()}
        av, ap = RYTHME[P.get("rythme", "vif")]; T = []; tous = [m for x in s.an["prises"] for m in x["mots"]]; s.nmots = len(tous)
        for x in s.an["prises"]:
            cur = None; ms = x["mots"]
            for n, m in enumerate(ms):
                if m["i"] in sup: cur = None; continue
                if cur is None:
                    a = x["debut"] - av if n == 0 else max(ms[n - 1]["b"], (ms[n - 1]["b"] + m["a"]) / 2 - .01); cur = {"s": max(0, a), "mots": [], "p": x}; T.append(cur)
                cur["mots"].append(m); fin = n == len(ms) - 1; cur["v"] = x["fin"] + ap if fin else (m["b"] + min(ms[n + 1]["a"], m["b"] + .1)) / 2; cur["libre"] = fin
        if not T: raise SystemExit("Le plan supprime tous les mots.")
        for k, t in enumerate(T):
            deb = [x["debut"] for x in s.an["prises"] if x["debut"] > t["p"]["debut"]]; t["max"] = (deb[0] - .05 if deb else s.an["duree"] - .05) if t["libre"] else t["v"]; t["r"] = res.get(t["mots"][-1]["i"], 0); t["fin_v"] = min(t["v"], max(t["max"], t["mots"][-1]["b"]))
        for i in res:
            if i not in {t["mots"][-1]["i"] for t in T}: s.av.append(f"respiration après le mot {i} ignorée : ce n'est pas la fin d'une prise")
        s.ch = P.get("chrono"); idx = lambda i: next((k for k, t in enumerate(T) if t["mots"][-1]["i"] >= i), len(T) - 1)
        def n(t, f): return max(2, round((max(t["fin_v"], min(t["fin_v"] + t["r"] * f, t["max"])) - t["s"]) * FPS))
        f = 1.
        if s.ch:
            ka, kb = idx(s.ch["de"]), idx(s.ch["a"]); s.ch["duree"] = D = s.ch.get("duree", 60); tot = lambda f: sum(n(t, f) for t in T[ka:kb + 1]) / FPS; vis = D + .5
            if tot(0) > vis: s.err.append(f"chrono : la partie dure {tot(0):.1f} s sans aucune respiration, donc plus que {D} s. Supprime des phrases ou mets un chrono plus long.")
            lo, hi = 0., 8.
            for _ in range(40): f = (lo + hi) / 2; lo, hi = (f, hi) if tot(f) < vis else (lo, f)
            if tot(8) < vis - .1: s.av.append(f"chrono : il s'arrêtera avant 0 ({tot(8):.1f} s de contenu pour {D} s). Ajoute des respirations ou réduis la durée.")
            if f > 2.2 and tot(8) >= vis - .1: s.av.append(f"chrono : respirations étirées ×{f:.1f}, ça peut traîner. Répartis-les sur plus de prises, ou réduis la durée du chrono.")
        fr = 0
        for k, t in enumerate(T):
            t["n"] = n(t, f if s.ch and ka <= k <= kb else 1); t["f0"] = fr; t["t0"] = fr / FPS; fr += t["n"]; t["t1"] = fr / FPS; t["tv"] = t["t0"] + t["fin_v"] - t["s"]
        s.T, s.nf, s.tot = T, fr, fr / FPS; s.mots = {}; s.L = []
        for k, t in enumerate(T):
            for m in t["mots"]: w = [cor.get(m["i"], m["mot"]), t["t0"] + max(0, m["a"] - t["s"]), min(t["t1"], t["t0"] + m["b"] - t["s"]), k]; s.mots[m["i"]] = w; s.L.append(w)
        s.c0 = T[ka]["t0"] if s.ch else 1e9; s.c1 = T[kb]["t1"] if s.ch else 1e9
        s.sec = [(s.t(x["de"]), s.t(x["a"], True, True)) for x in P.get("cadre", [])]; s.vis = P.get("visage"); s.cy = P.get("sous_titres_y", 1232)
        if not s.vis: s.av.append("« visage » absent du plan : les éléments ne peuvent pas être protégés")
        s.vis = s.vis or [330, 500, 750, 1150]; s.gauche = (s.vis[0] + s.vis[2]) / 2 >= 540
    def t(s, i, fin=False, prise=False):
        """instant où le mot i est dit (ou fini) ; mot supprimé → le suivant gardé"""
        if isinstance(i, str): return float(i.rstrip("s"))
        if not 0 <= i < s.nmots: raise SystemExit(f"Mot {i} inexistant (0 à {s.nmots - 1}).")
        k = [j for j in s.mots if (j <= i if fin else j >= i)]; w = s.mots[(max if fin else min)(k)] if k else s.L[-1]
        return s.T[w[3]]["t1"] if prise else w[2] if fin else w[1]
    # ── éléments ──
    def charge(s):
        s.E = []; s.st = {}
        for n, e in enumerate(s.plan.get("elements", [])):
            e = dict(e); e["n"] = n
            if e.get("type") not in TYPES: raise SystemExit(f"Élément {n} : type « {e.get('type')} » inconnu. Types : {', '.join(sorted(TYPES))}")
            e["t0"] = max(0, s.t(e["de"]) + e.get("decalage", 0)); e["t1"] = s.t(e["a"], True, True) if "a" in e else min(s.tot, e["t0"] + e.get("duree", 2.5))
            if e["t1"] - e["t0"] < .5: s.err.append(f"{s.nom(e)} : affiché moins d'une demi-seconde")
            for l in e.get("lignes", []) + e.get("messages", []) + (e.get("cases", []) if isinstance(e.get("cases", [None])[0], dict) else []): l["t"] = max(e["t0"], s.t(l["de"])) if "de" in l else None
            if e["type"] == "story": s.st[e.get("id", n)] = e
            for c in ("image", "fond_story"):
                if str(e.get(c, "")).lower().endswith((".png", ".jpg", ".jpeg", ".webp")) and not os.path.exists(s.ch_(e[c])): raise SystemExit(f"Image introuvable : {e[c]}")
            s.E.append(e)
        for e in s.E:
            for i in e.get("stories", []) + [e[c] for c in ("avant", "apres") if c in e]:
                if i not in s.st: raise SystemExit(f"{s.nom(e)} : story « {i} » inconnue")
    def nom(s, e): return f"élément {e['n']} ({e['type']}, {e['t0']:.1f} s)"
    def ch_(s, p): return p if os.path.isabs(p) else os.path.join(s.dos, p)
    @functools.lru_cache(64)
    def img(s, p): return Image.open(s.ch_(p)).convert("RGBA")
    @functools.lru_cache(8)
    def fond(s):
        im = o.degrade(W, H, "marque", "secondaire"); m = o.MARQUE["motif"]
        if m:
            g = emoji(m, 96) if o.ISE.match(m) else s.img(m).copy()
            if g.width > 130: g.thumbnail((120, 120))
            g = g.copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * .17)))
            for j in range(9):
                for i in range(5): r = g.rotate((-12, 10)[(i + j) % 2], expand=True, resample=Image.BICUBIC); im.alpha_composite(r, (max(0, i * 250 + (j % 2) * 125 - 40), j * 225 + 20))
        return im
    def zone(s, e, t):
        """(centre x, centre y, largeur max, hauteur max)"""
        z = e.get("zone") or ("centre" if e.get("fond") else "cote" if e["type"] == "story" else "haut"); k = s.carte(t) > .5; g = s.gauche; ring = s.c0 <= t < s.c1
        if z == "haut": return (W / 2 + ((-110 if g else 110) if ring else 0), 385, 760 if ring else 980, 290)
        if z == "cote": w = 470 if k else 400; x = 22 + w / 2 if g else W - 22 - w / 2; return (x, 760 if k else 720, w, 836 if k else 712)
        if z == "centre": return (W / 2, 800 if ring else 740, 980, 800)
        if z == "bas": return (W / 2, 1500, 900, 260)
        raise SystemExit(f"{s.nom(e)} : zone « {z} » inconnue (haut, cote, centre, bas)")
    # story dessinée en 720×1280 : les textes arrivent quand le mot est dit et se rangent tout seuls
    @functools.lru_cache(16)
    def st_plan(s, i):
        e = s.st[i]; it = []
        for l in e.get("lignes", []):
            if "image" in l: p = s.img(l["image"]).copy(); p.thumbnail((l.get("largeur", 380), 420)); p = arrondi(p, 28)
            elif "lien" in l: q = pastille("🔗 " + l["lien"], 50, "#146EE6", None, 600, "titre", ombre=False); p = carte(q.width + 56, q.height + 34, 26, "#FFFFFF"); p.alpha_composite(q, (28, 17))
            elif "emoji" in l: p = emoji(l["emoji"], l.get("largeur", 190))
            else: p = pastille(l["texte"], {"s": 46, "m": 56, "l": 70}[l.get("taille", "m")], None, l.get("couleur", "blanc"), 660, ombre=False)
            it.append([l["t"] if l["t"] is not None else e["t0"], p])
        gap, h = 34, sum(p.height for _, p in it); q = min(1, (1040 - 16 * len(it)) / max(1, h)); gap = min(48, (1060 - h * q) / max(1, len(it))); y = 150 + max(0, (1090 - h * q - gap * (len(it) - 1)) / 2) * .8; r = []
        if q < .72: s.err.append(f"{s.nom(e)} : trop de texte dans la story, il devient trop petit")
        for t, p in it:
            if q < 1: p = p.resize((int(p.width * q), int(p.height * q)), Image.LANCZOS)
            r.append((t, p, y + p.height / 2)); y += p.height + gap
        return r
    def story(s, i, t):
        it = s.st_plan(i); e = s.st[i]; av = round(20 * min(1, max(0, (t - e["t0"]) / (e["t1"] - e["t0"])))); return s._story(i, tuple(min(8, max(-1, int((t - x[0]) * FPS))) for x in it), av)
    @functools.lru_cache(300)
    def _story(s, i, cle, av):
        e = s.st[i]; f = e.get("fond_story", "clair"); photo = f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
        if photo:
            m = s.img(f); q = max(720 / m.width, 1280 / m.height); m = m.resize((math.ceil(m.width * q), math.ceil(m.height * q)), Image.LANCZOS); im = m.crop(((m.width - 720) // 2, (m.height - 1280) // 2, (m.width - 720) // 2 + 720, (m.height - 1280) // 2 + 1280)); im.alpha_composite(Image.new("RGBA", im.size, (0, 0, 0, 80))); c = "blanc"
        else: a, b = {"clair": ("#FFFFFF", "secondaire"), "gris": ("#ECECEE", "#CECED4"), "sombre": ("#46325C", "#1C1628"), "marque": ("marque", "secondaire")}.get(f, (f, f)); im = o.degrade(720, 1280, a, b); c = o.contraste(a)
        d = ImageDraw.Draw(im); n, x = e.get("total", 1), e.get("index", 1); bw = (672 - 8 * (n - 1)) / n
        for j in range(n):
            u = 24 + j * (bw + 8); d.rounded_rectangle((u, 24, u + bw, 32), 4, fill=(255, 255, 255, 255) if j < x - 1 else (185, 185, 190, 255))
            if j == x - 1: d.rounded_rectangle((u, 24, u + max(8, bw * av / 20), 32), 4, fill=(255,) * 4)
        d.ellipse((24, 52, 92, 120), fill=rgb("marque")); d.ellipse((29, 57, 87, 115), fill=(255,) * 4); g = emoji(e.get("avatar", o.MARQUE["motif"] if o.ISE.match(o.MARQUE["motif"] or "x") else "✨"), 40); im.alpha_composite(g, (58 - g.width // 2, 86 - g.height // 2)); d.text((108, 66), e.get("compte", o.MARQUE["compte"]), font=font("semi", 32), fill=rgb(c))
        for k, (_, p, y) in zip(cle, s.st_plan(i)):
            if k >= 0: s.pose(im, p, 360, y, .6 + .4 * rebond((k + 1) / 7), min(1, (k + 1) / 4))
        return arrondi(im, 44)
    def pose(s, c, p, x, y, z=1., a=1., rot=0, boite=None):
        if a <= .01 or z <= .01: return
        if abs(z - 1) > .004: p = p.resize((max(1, int(p.width * z)), max(1, int(p.height * z))), Image.BILINEAR)
        if rot: p = p.rotate(rot, expand=True, resample=Image.BICUBIC)
        if a < .99: p = p.copy(); p.putalpha(p.getchannel("A").point(lambda v: int(v * a)))
        u, v = int(x - p.width / 2), int(y - p.height / 2); c.alpha_composite(p, (max(0, u), max(0, v)), (max(0, -u), max(0, -v))) if u < c.width and v < c.height and u + p.width > 0 and v + p.height > 0 else None
        if boite is not None: b = p.getchannel("A").point(lambda q: 255 if q > 200 else 0).getbbox(); b and boite.append((u + b[0], v + b[1], u + b[2], v + b[3]))
    @functools.lru_cache(400)
    def fixe(s, n):
        """visuel d'un élément simple, à la bonne taille pour sa zone"""
        e = s.E[n]; _, _, mw, mh = s.zone(e, e["t0"]); k = e["type"]
        if k == "etiquette": p = pastille(e["texte"], e.get("taille", 62), None, e.get("couleur", "blanc"), mw - 40, e.get("police", "titre"))
        elif k == "image": p = s.img(e["image"]); q = min(mw * .97 / p.width, mh / p.height); p = ombrer(arrondi(p.resize((int(p.width * q), int(p.height * q)), Image.LANCZOS), 0 if e.get("detoure") else 30))
        elif k == "emoji": p = emoji(e["emoji"], e.get("taille", 220))
        if max(p.width / (mw + 90), p.height / (mh + 90)) > 1: q = min((mw + 90) / p.width, (mh + 90) / p.height); p = p.resize((int(p.width * q), int(p.height * q)), Image.LANCZOS)
        return p
    def draw(s, c, e, t, B):
        x, y, mw, mh = s.zone(e, t); i = (t - e["t0"]) / .28; out = min(1, max(0, (e["t1"] - t) / .13)) if e["t1"] < s.tot - .05 and not e.get("fond") else 1; k = e["type"]; rot = e.get("rotation", 0); ap = min(1, i * 2) * out
        if k in ("etiquette", "image", "emoji"): s.pose(c, s.fixe(e["n"]), x, y + (10 * math.sin(t * 6) if k == "emoji" else 0), .7 + .3 * rebond(i), ap, rot or (0 if k == "emoji" else -2), B)
        elif k == "titre":
            L = [(pastille(l["texte"], l.get("taille", 88), None, l.get("couleur", "blanc"), mw, l.get("police", "titre")), l["t"] if l["t"] is not None else e["t0"]) for l in e["lignes"]]; hs = [p.height - 74 for p, _ in L]; v = y - sum(hs) / 2 - 7 * (len(L) - 1)
            for (p, a), h in zip(L, hs):
                if t >= a - .04 or (a <= .4 and t < .4): s.pose(c, p, x, v + h / 2, .72 + .28 * (rebond((t - a + .04) / .24) if a > .4 else 1), out, rot, B)
                v += h + 14
        elif k == "story":
            q = s.grand(e, t); w = mw + (610 - mw) * q
            if q > 0: c.alpha_composite(Image.new("RGBA", (W, H), rgb("encre", int(170 * q))))
            p = s.story(e.get("id", e["n"]), t); p = p.resize((int(w), int(w * 16 / 9)), Image.LANCZOS); cx = x + ((480 if s.gauche else 600) - x) * q; pr = e.get("index", 1) == 1; s.pose(c, ombrer(p, 18, 10), cx + ((-300 if s.gauche else 300) * (1 - sortie(i)) if pr else 0), y, 1 if pr else .92 + .08 * rebond(i), 1, 0, B)
            if e.get("croix") and q > 0: s.pose(c, emoji("❌", 300), cx, y, 1.4 - .4 * q, q)
            if e.get("legende") and q < .5: p = pastille(e["legende"], 38, None, e.get("couleur_legende", "marque"), 600); s.pose(c, p, min(max(x, p.width / 2 - 10), W + 10 - p.width / 2), y - mw * 8 / 9 - 34)
        elif k == "grille":
            C = e["cases"]; nc = e.get("colonnes", 2 if len(C) > 2 else 1); nl = math.ceil(len(C) / nc); w = (mw - 24 * (nc - 1)) / nc; h = min(226, (mh - 24 * (nl - 1) - (130 if e.get("titre") else 0)) / nl); v = y - (nl * h + (nl - 1) * 24) / 2 + (65 if e.get("titre") else 0)
            if e.get("titre"): s.pose(c, pastille(e["titre"], 62, None, "blanc", mw), x, v - 80, .8 + .2 * rebond(i), ap, 0, B)
            for j, q in enumerate(C):
                q = q if isinstance(q, dict) else {"texte": q}; a = q.get("t") if q.get("t") is not None else e["t0"] + .12 + min(.27, (e["t1"] - e["t0"]) * .5 / len(C)) * j; u = (t - a) / .25
                if u > 0: s.pose(c, s.case(q["texte"], j, int(w), int(h), bool(e.get("numeros", True))), x - mw / 2 + w / 2 + (j % nc) * (w + 24), v + h / 2 + (j // nc) * (h + 24), .7 + .3 * rebond(u), min(1, u * 2) * out, 0, B)
        elif k in ("liste", "message"):
            L = e["lignes"] if k == "liste" else e["messages"]; P = [pastille(("" if k == "message" else e.get("puce", "✅") + " ") + l["texte"], 50 if k == "liste" else 60, None, l.get("couleur", "blanc"), mw, "titre" if k == "liste" else "semi", .5 if k == "message" else .22) for l in L]; hs = [p.height - 66 for p in P]; v = y - sum(hs) / 2 - 10 * (len(L) - 1)
            for j, (l, p, h) in enumerate(zip(L, P, hs)):
                a = l["t"] if l["t"] is not None else e["t0"] + .45 * j; u = (t - a) / .26
                if u > 0: s.pose(c, p, x + ((-1) ** j * 40 if k == "message" else 0), v + h / 2 + 40 * (1 - sortie(u)), .85 + .15 * rebond(u), min(1, u * 2) * out, 0, B)
                v += h + 20
        elif k == "chiffre":
            m = re.search(r"\d[\d\s\u202f.,]*\d|\d", e["valeur"]); u = sortie((t - e["t0"]) / .9); val = e["valeur"]
            if m and u < 1:
                n = re.sub(r"\D", "", m[0]) if not re.search(r"[.,]\d{1,2}$", m[0]) else None
                if n: val = val[:m.start()] + f"{int(int(n) * u):,}".replace(",", " ") + val[m.end():]
            s.pose(c, pastille(val, 170 if mh > 400 else 128, None, e.get("couleur", "marque"), mw), x, y - (45 if e.get("legende") else 0), .7 + .3 * rebond(i), ap, 0, B)
            if e.get("legende"): s.pose(c, pastille(e["legende"], 50, None, "blanc", mw), x, y + (125 if mh > 400 else 80), 1, ap, 0, B)
        elif k == "fleches":
            for j in range(3): s.pose(c, s.fleche(), W / 2 + (j - 1) * 210, 1490 + 34 * math.sin(t * 9 - j * .7), rebond((t - e["t0"] - .1 * j) / .25), out)
        elif k == "comparaison":
            for j, (cle, col, tx) in enumerate((("avant", "rouge", e.get("texte_avant", "❌ Avant")), ("apres", "vert", e.get("texte_apres", "✅ Après")))):
                u = (t - e["t0"] - .22 * j) / .28
                if u > 0: z = .7 + .3 * rebond(u); a = min(1, u * 2); s.pose(c, ombrer(s.story(e[cle], 1e6).resize((315, 560), Image.LANCZOS), 18, 10), 288 + 504 * j, y + 20, z, a, (2, -2)[j], B); s.pose(c, pastille(tx, 52, None, col, 480), 288 + 504 * j, y + 270, z, a, 0, B)
        elif k == "suite":
            S = e["stories"]; n = len(S); w = min(340, (1000 - 16 * n) / n)
            if e.get("titre"): s.pose(c, pastille(e["titre"], 58, None, "blanc", 760), x - (100 if s.c0 <= t < s.c1 and s.gauche else 0), y - w * 8 / 9 - 90, .8 + .2 * rebond(i), ap, 0, B)
            for j, q in enumerate(S):
                u = (t - e["t0"] - .1 * j) / .28; cx = W / 2 + (j - (n - 1) / 2) * (w + 16)
                if u > 0: s.pose(c, ombrer(s.story(q, 1e6).resize((int(w), int(w * 16 / 9)), Image.LANCZOS), 12, 8), cx, y, .6 + .4 * rebond(u), min(1, u * 2), (-2, 2)[j % 2], B)
                if j and u > .8: s.pose(c, pastille("➡", 50, None, "marque", 200), cx - w / 2 - 8, y)
    @functools.lru_cache(64)
    def case(s, tx, j, w, h, num):
        im = carte(w, h, 34, "#FFFFFF"); g = 76 if num else 0; p = pastille(tx, 46, "encre", None, w - g - 40, ombre=False, lh=1.18)
        if p.height > h - 20: q = (h - 20) / p.height; p = p.resize((int(p.width * q), int(p.height * q)), Image.LANCZOS)
        if num: ImageDraw.Draw(im).text((26, 10), str(j + 1), font=font("accent", 80), fill=rgb("marque"))
        im.alpha_composite(p, (int(g + (w - g - p.width) / 2), int((h - p.height) / 2))); return ombrer(im)
    @functools.lru_cache(1)
    def fleche(s):
        im = Image.new("RGBA", (190, 250))
        for dx, dy, c in ((10, 12, "marque"), (0, 0, "#FFFFFF")):
            d = ImageDraw.Draw(im); q = lambda *p: [(a + dx, b + dy) for a, b in p]; d.line(q((88, 16), (88, 204)), fill=rgb(c), width=26); d.line(q((20, 132), (88, 210), (156, 132)), fill=rgb(c), width=26, joint="curve")
        return ombrer(im, 10, 4)
    def grand(s, e, t):
        """la story passe en grand pendant les respirations (on a le temps de la lire)"""
        if not e.get("grand", True): return 0
        for k in s.T:
            if k["t0"] <= t < k["t1"] and k["t1"] - k["tv"] > .4 and e["t0"] < k["tv"] and t > k["tv"]: return sortie((t - k["tv"]) / .22) if t < min(e["t1"], k["t1"]) else 0
        return 0
    def carte(s, t):
        for a, b in s.sec:
            if a <= t < b: return sortie((t - a) / .42) if a > 0 else 1
            if b <= t < b + .4: return 1 - sortie((t - b) / .4)
        return 0
    # ── chrono ──
    @functools.lru_cache(300)
    def rond(s, n, arc, chaud):
        q = 3; r = 100 * q; im = Image.new("RGBA", (2 * r, 2 * r)); d = ImageDraw.Draw(im); c = rgb("rouge" if chaud else "marque"); d.ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=(255,) * 4); b = (8 * q, 8 * q, 2 * r - 8 * q, 2 * r - 8 * q); d.ellipse(b, outline=(232, 230, 236, 255), width=15 * q)
        if arc: d.arc(b, -90, -90 + arc * 1.5, fill=c, width=15 * q)
        f = font("titre", 86 * q if n < 100 else 66 * q); u = d.textbbox((0, 0), str(n), font=f); d.text((r - (u[0] + u[2]) / 2, r - (u[1] + u[3]) / 2), str(n), font=f, fill=c if chaud else rgb("encre")); return ombrer(im.resize((200, 200), Image.LANCZOS))
    def chrono(s, c, t):
        if not s.c0 <= t < s.c1: return
        D = s.ch["duree"]; g = D - (t - s.c0); n = max(0, min(D, math.ceil(g - 1e-6))); fr = g - math.floor(g) if 0 < g < D else 0; z = 1 + (.12 if n <= 5 else .05) * max(0, (fr - .8) / .2)
        if n == 0: z = 1 + .3 * rebond((t - s.c0 - D) / .25)
        s.pose(c, s.rond(n, int(240 * max(0, min(1, g / D))), n <= 5), 912 if s.gauche else 168, 412, z * min(1, .4 + (t - s.c0) * 3))
    # ── sous-titres ──
    def sous_titres(s):
        FAIBLE = {"de", "à", "en", "un", "la", "le", "du", "que", "tes", "ton", "ta", "te", "me", "je", "tu", "ce", "et", "des", "une", "mon", "ma", "mes", "lui", "qu'elle", "qui", "sur", "pour", "dans", "les", "the", "a", "to", "of"}; s.C = []
        for k in range(len(s.T)):
            ws = [w for w in s.L if w[3] == k and w[0].strip()]; best = {0: (0, [])}
            for j in range(1, len(ws) + 1):
                for i in range(max(0, j - 5), j):
                    g = ws[i:j]; n = len(" ".join(w[0] for w in g))
                    if i not in best or (n > 21 and len(g) > 1): continue
                    p = best[i][0] + 25 + (max(0, 17 - n) ** 2) + 60 * sum(bool(re.search(r"[,.!?]$", w[0])) for w in g[:-1]) - 40 * bool(re.search(r"[,.!?]$", g[-1][0])) + 45 * (g[-1][0].lower() in FAIBLE)
                    if j not in best or p < best[j][0]: best[j] = (p, best[i][1] + [g])
            s.C += best[len(ws)][1]
    @functools.lru_cache(400)
    def st_img(s, ws, act):
        st = o.MARQUE["sous_titres"]; size = 76 if st != "sobre" else 62; f = font("titre", size); L = lambda: f.getlength(" ".join(ws))
        while L() > 880: size -= 3; f = font("titre", size)
        sp = f.getlength(" ") * 1.15; wd = [f.getlength(w) for w in ws]; im = Image.new("RGBA", (int(sum(wd) + sp * (len(ws) - 1)) + 80, int(size * 1.65))); d = ImageDraw.Draw(im); x, y = 40, size * .18
        if st == "sobre": d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), 24, fill=rgb("encre", 225))
        for j, w in enumerate(ws):
            a = j == act
            if a and st == "pastille": d.rounded_rectangle((x - 15, y - 2, x + wd[j] + 15, y + size * 1.26), 18, fill=rgb("marque"))
            c = rgb(o.contraste("marque")) if a and st == "pastille" else rgb("secondaire") if a else (255,) * 4; d.text((x, y), w, font=f, fill=c, stroke_width=0 if st == "sobre" or (a and st == "pastille") else 5, stroke_fill=rgb("encre")); x += wd[j] + sp
        return ombrer(im, 10, 5)
    def cap(s, c, t, B=None):
        for i, g in enumerate(s.C):
            nx = s.C[i + 1][0][1] if i + 1 < len(s.C) else s.tot
            if g[0][1] - .03 <= t < min(nx - .03, g[-1][2] + .3): return s.pose(c, s.st_img(tuple(re.sub(r"[.,]$", "", w[0]) for w in g), max([j for j, w in enumerate(g) if w[1] - .03 <= t] or [0])), W / 2, s.cy, .88 + .12 * sortie((t - g[0][1] + .03) / .12), boite=B)
    # ── une image ──
    def compose(s, t, k, src, B=None):
        T = s.T[k]; z = (1. if k % 2 == 0 else 1.07) + .012 * (t - T["t0"]); kk = s.carte(t); vis = [e for e in s.E if e["t0"] <= t < e["t1"]]; coupe = any(e.get("fond") for e in vis); c = s.fond().copy() if kk > 0 or coupe else None
        q = max(W / src.width, H / src.height); vx = s.plan.get("centre_x", .5) * src.width
        if not coupe:
            cx = 170 if s.gauche else 24; x, y, w, h = [round(a + (b - a) * kk) for a, b in zip((0, 0, W, H), (cx, 300, 886, 1360))]; lw = W / q / z; lh = min(src.height, lw * h / w); haut = 250 / q * kk; x0 = min(max(vx - lw / 2 + (W / q - lw) * (.25 if s.gauche else -.25), 0), src.width - lw); y0 = min(haut + (src.height - H / q) / 2 + (H / q - haut - lh) * .3 * (1 - kk) + (z - 1) * 300 / q * kk, src.height - lh); s.map = (x, y, w / lw, x0, y0, q, vx)
            im = src.resize((w, h), Image.LANCZOS if kk in (0, 1) else Image.BILINEAR, (x0, max(0, y0), x0 + lw, max(0, y0) + lh))
            if kk <= 0: c = im.convert("RGBA")
            else: r, b = int(54 * kk), int(9 * kk); g = carte(w + 2 * b, h + 2 * b, r + b, "#FFFFFF"); g.alpha_composite(arrondi(im, r), (b, b)); c.alpha_composite(g, (max(0, x - b), max(0, y - b)))
        for e in vis:
            b = []; s.draw(c, e, t, b)
            if B is not None: B += [(e, u) for u in b]
        s.chrono(c, t); b = []; s.cap(c, t, b)
        if B is not None: B += [(None, u) for u in b]
        for a in [x for y in s.sec for x in y]:
            if 0 < a and 0 <= t - a < .2: c.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(165 * (1 - (t - a) / .2)))))
        return c
    def visage(s):
        """position du visage dans l'image finale, à l'instant composé"""
        x, y, e, x0, y0, q, vx = s.map; a = [vx - W / q / 2 if W / q < s.an["largeur"] - 1 else 0, (s.an["hauteur"] - H / q) / 2]; f = lambda u, v: (x + (u / q + a[0] - x0) * e, y + (v / q + a[1] - y0) * e); return f(*s.vis[:2]) + f(*s.vis[2:])
    def frames(s, k, n0=0, n=None):
        T = s.T[k]; n = n or T["n"]; w, h = s.an["largeur"], s.an["hauteur"]; q = min(1, max(1.1 * W / w, 1.1 * H / h)); w, h = round(w * q / 2) * 2, round(h * q / 2) * 2; vf = f"fps={FPS},scale={w}:{h}"
        if s.an["hdr"]: vf += ",zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=0.8:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
        g = s.plan.get("image", {}); vf += f",eq=contrast={g.get('contraste', 1.04)}:brightness={g.get('lumiere', .015)}:saturation={g.get('couleur', 1.06)},tpad=stop_mode=clone:stop_duration=2"
        p = subprocess.Popen([o.FFMPEG, "-loglevel", "error", "-ss", f"{T['s'] + n0 / FPS:.4f}", "-i", s.an["video"], "-map", "0:v:0", "-vf", vf, "-frames:v", str(n), "-pix_fmt", "rgb24", "-f", "rawvideo", "-threads", "2", "-"], stdout=subprocess.PIPE)
        for _ in range(n):
            b = p.stdout.read(w * h * 3)
            if len(b) < w * h * 3: raise SystemExit(f"Image manquante dans la prise {k}")
            yield Image.frombuffer("RGB", (w, h), b)
        p.stdout.close(); p.wait()
    def une(s, t, B=None): k = max(j for j, x in enumerate(s.T) if x["t0"] <= t + 1e-6); return s.compose(t, k, next(s.frames(k, min(s.T[k]["n"] - 1, int((t - s.T[k]["t0"]) * FPS)), 1)), B)
    # ── son ──
    def son(s, out):
        SR = o.SR; N = int(s.tot * SR); v = np.frombuffer(o.ff("-i", s.an["video"], "-map", "0:a:0", "-ac", 1, "-ar", SR, "-af", "highpass=f=80,afftdn=nr=8:nf=-60", "-f", "f32le", "-"), np.float32); m = np.zeros(N + SR, np.float32)
        for T in s.T:
            x = v[int(T["s"] * SR):int(T["fin_v"] * SR) + 960].copy(); r = 480; x[:r] *= np.linspace(0, 1, r); x[-2 * r:] *= np.linspace(1, 0, 2 * r); i = int(T["t0"] * SR); m[i:i + len(x)] += x[:len(m) - i]
        w = os.path.join(s.dos, "_travail"); a, b = os.path.join(w, "a.f32"), os.path.join(w, "b.f32"); fm = ["-f", "f32le", "-ar", SR, "-ac"]; m[:N].tofile(a); C = "acompressor=threshold=-24dB:ratio=2.5:attack=8:release=120:makeup=1"
        def lufs(p, f): r = subprocess.run(list(map(str, [o.FFMPEG, *fm, 1, "-i", p, "-af", f + "loudnorm=print_format=json", "-f", "null", "-"])), capture_output=True).stderr.decode(errors="ignore"); return float(json.loads(r[r.rindex("{"):r.rindex("}") + 1])["input_i"])
        g = -20 - lufs(a, ""); g2 = -17 - lufs(a, f"volume={g:.2f}dB,{C},"); o.ff(*fm, 1, "-i", a, "-af", f"volume={g:.2f}dB,{C},volume={g2:.2f}dB,alimiter=limit=0.8:level=0", *fm, 1, b); m = np.fromfile(b, np.float32); m = np.pad(m, (0, max(0, N - len(m))))[:N]
        if s.plan.get("musique"):
            u = np.frombuffer(o.ff("-stream_loop", -1, "-i", s.ch_(s.plan["musique"]), "-t", s.tot, "-ac", 1, "-ar", SR, "-f", "f32le", "-"), np.float32)[:N]; q = s.plan.get("volume_musique", .06); u = u / (np.sqrt((u ** 2).mean()) + 1e-6) * q; u[-SR:] *= np.linspace(1, 0, SR) if len(u) >= SR else 1; m[:len(u)] += u
        def add(n, t, vol): x = o.son(n) * vol; i = int(max(0, t) * SR); x = x[:max(0, N - i)]; m[i:i + len(x)] += x
        if s.plan.get("bruitages", True):
            for e in s.E:
                if e.get("son") != "aucun" and e["t0"] > .3: add(e.get("son") or ("woosh" if e.get("fond") or e["type"] == "story" else "notif" if e["type"] == "message" else "ding" if e["type"] == "chiffre" else "pop"), e["t0"] - (.08 if e.get("fond") else 0), .13)
                for l in e.get("lignes", []) + e.get("messages", []) + [q for q in e.get("cases", []) if isinstance(q, dict)]:
                    if l["t"] and l["t"] > e["t0"] + .1: add("pop", l["t"], .08)
            for a_ in [x for y in s.sec for x in y]:
                if .1 < a_ < s.tot - .1: add("woosh", a_ - .05, .18)
            if s.ch:
                for j in range(int(s.ch["duree"])): s.c0 + j < s.c1 and add("tic" if j % 2 else "tac", s.c0 + j, .1 if s.ch["duree"] - j <= 5 else .035)
                if s.c0 + s.ch["duree"] < s.c1: add("ding", s.c0 + s.ch["duree"], .13)
        np.stack([m, m], 1).astype(np.float32).tofile(b); o.ff(*fm, 2, "-i", b, "-af", "alimiter=limit=0.85:level=0", out)
    # ── contrôles : les règles de montage, vérifiées par le code ──
    def controle(s):
        BI = []; pts = sorted({round(min(s.tot - .1, max(e["t0"] + .7, min(e["t1"] - .25, l["t"] + .4 if l and l["t"] else e["t0"] + .9))), 2) for e in s.E for l in [None] + e.get("lignes", [])[-1:] + e.get("messages", [])[-1:]} | {.1}); src = {}
        for t in pts:
            B = []; k = max(j for j, x in enumerate(s.T) if x["t0"] <= t); img = src.setdefault(k, next(s.frames(k, 0, 1))); s.compose(t, k, img, B); vis = [e for e in s.E if e["t0"] <= t < e["t1"]]; coupe = any(e.get("fond") for e in vis); f = None if coupe else s.visage(); par = {}
            for e, b in B:
                n = s.nom(e) if e else "sous-titres"; par.setdefault(e["n"] if e else -1, (n, e, []))[2].append(b)
                if e and s.grand(e, t) > 0: continue
                if b[0] < SUR[0] - 26 or b[2] > SUR[2] + 26 or b[1] < SUR[1] or (b[3] > SUR[3] + 20 and (not e or e.get("zone") != "bas")): BI.append(f"{n} : sort de la zone sûre à {t:.1f} s (caché par l'interface d'Instagram)")
                if f:
                    ix = max(0, min(b[2], f[2]) - max(b[0], f[0])) * max(0, min(b[3], f[3]) - max(b[1], f[1]))
                    if ix > .07 * (f[2] - f[0]) * (f[3] - f[1]): BI.append(f"{n} : couvre le visage à {t:.1f} s → autre zone, ou « fond »: true")
            L = list(par.values())
            for i in range(len(L)):
                for j in range(i):
                    if any(e and (e["type"] == "story" and s.grand(e, t) > 0) for e in (L[i][1], L[j][1])): continue
                    if any(min(a[2], b[2]) - max(a[0], b[0]) > 24 and min(a[3], b[3]) - max(a[1], b[1]) > 24 for a in L[i][2] for b in L[j][2]): BI.append(f"{L[j][0]} et {L[i][0]} se chevauchent à {t:.1f} s")
        s.err += list(dict.fromkeys(BI))
        for e in s.E:
            tx = " ".join([str(e.get(c, "")) for c in ("texte", "titre", "legende") if e["type"] != "story"] + [l.get("texte", "") for l in e.get("lignes", []) + e.get("messages", []) if l["t"] is None] + [q if isinstance(q, str) else q["texte"] for q in e.get("cases", [])]); d = e["t1"] - e["t0"]
            if e.get("fond") and d > 6: s.av.append(f"{s.nom(e)} : plein écran pendant {d:.0f} s, on ne voit plus la personne. Garde 1 à 4 s, ou enlève « fond »")
            if len(tx) > 12 and len(tx) / d > 24: s.av.append(f"{s.nom(e)} : {len(tx)} lettres en {d:.1f} s, trop court pour être lu")
        fin = 0.
        for a, b in sorted((e["t0"], e["t1"]) for e in s.E) + [(s.tot, s.tot)]:
            if a - fin > 4: s.av.append(f"aucun visuel entre {fin:.1f} et {a:.1f} s : illustre ce qui est dit")
            fin = max(fin, b)
        if s.E and min(e["t0"] for e in s.E) > .3: s.av.append("rien à l'écran sur la première image : mets l'accroche dès 0 s")
        for T in s.T:
            if T["t1"] - T["tv"] > .55 and not any(e["t0"] < T["tv"] and e["t1"] >= T["t1"] - .05 and (e.get("fond") or (e["type"] == "story" and e.get("grand", True))) for e in s.E): s.av.append(f"respiration à {T['tv']:.1f} s : le regard part souvent sur les notes à ce moment-là. Couvre-la avec une story ou un élément « fond »: true, ou retire-la")
        print(f"durée {s.tot:.1f} s · {len(s.T)} plans · {len(s.E)} éléments" + (f" · chrono de {s.c0:.1f} à {min(s.c1, s.c0 + s.ch['duree']):.1f} s" if s.ch else ""))
        for x in dict.fromkeys(s.err): print("✗", x)
        for x in dict.fromkeys(s.av): print("⚠", x)
        if not s.err and not s.av: print("✓ toutes les règles sont respectées")
def planche(m, ts, out):
    c = 7; im = Image.new("RGB", (305 * c, 545 * math.ceil(len(ts) / c)))
    for i, t in enumerate(ts): p = m.une(t).convert("RGB").resize((300, 533), Image.LANCZOS); ImageDraw.Draw(p).text((6, 4), f"{t:.1f}", font=font("semi", 24), fill=(255, 230, 0), stroke_width=2, stroke_fill=(0, 0, 0)); im.paste(p, (i % c * 305, i // c * 545))
    im.save(out, quality=88); print("→", out)
def bloc(a):
    dos, j, ks = a; m = Montage(dos); out = os.path.join(dos, "_travail", f"v{j:02d}.mp4")
    e = subprocess.Popen([o.FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-threads", "1", out], stdin=subprocess.PIPE)
    for k in ks:
        for i, im in enumerate(m.frames(k)): e.stdin.write(m.compose((m.T[k]["f0"] + i) / FPS, k, im).convert("RGB").tobytes())
    e.stdin.close()
    if e.wait(): raise SystemExit("Erreur d'encodage")
    return out
def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    dos = os.path.abspath(sys.argv[1]); os.makedirs(os.path.join(dos, "_travail"), exist_ok=True); m = Montage(dos)
    if "--images" in sys.argv: return planche(m, [min(m.tot - .05, float(x)) for x in sys.argv[sys.argv.index("--images") + 1].split(",")], os.path.join(dos, "images.jpg"))
    if "--verifier" in sys.argv:
        m.controle(); ts = sorted({.1, round(m.tot - .3, 2)} | {round(min(e["t1"] - .15, m.tot - .1), 2) for e in m.E}); return planche(m, ts[:35], os.path.join(dos, "apercu.jpg"))
    n = max(1, min(8, os.cpu_count() or 2)); G, cur = [], []
    for k, T in enumerate(m.T):
        cur.append(k)
        if sum(m.T[x]["n"] for x in cur) > m.nf / (n * 3): G.append(cur); cur = []
    if cur: G.append(cur)
    print(f"→ rendu de {m.tot:.0f} s de vidéo…", flush=True)
    with ProcessPoolExecutor(n) as p: V = list(p.map(bloc, [(dos, j, g) for j, g in enumerate(G)]))
    a = os.path.join(dos, "_travail", "son.wav"); m.son(a); l = os.path.join(dos, "_travail", "liste.txt"); open(l, "w", encoding="utf-8").write("".join(f"file '{os.path.basename(v)}'\n" for v in V)); f = os.path.join(dos, "reel.mp4")
    o.ff("-f", "concat", "-safe", 0, "-i", l, "-i", a, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", f); print(f"✓ {f} · {m.tot:.1f} s · {os.path.getsize(f) / 1e6:.0f} Mo")
if __name__ == "__main__": main()
