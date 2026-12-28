#!/usr/bin/env python3
"""Étape 1. Écoute la vidéo, numérote chaque mot, repère les silences, sort des images pour situer le visage.
Usage : analyser.py <video> <dossier> [--srt sous-titres.srt] [--vocab "Marque, Prénom, mots rares"]"""
import argparse, json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
import outils as o
MODELE = "deepdml/faster-whisper-large-v3-turbo-ct2"
def modele():
    from faster_whisper import WhisperModel
    return WhisperModel(MODELE, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
def son16(v): return np.frombuffer(o.ff("-i", v, "-map", "0:a:0", "-ac", 1, "-ar", 16000, "-f", "f32le", "-"), np.float32)
def prises(a):
    """plages de voix : seuil calculé sur CE son (bruit de fond → voix)"""
    h = 160; n = len(a) // h; r = 20 * np.log10(np.sqrt((a[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-7); r = np.convolve(r, np.ones(3) / 3, "same")
    bas, haut = np.percentile(r, [10, 92]); seuil = bas + .42 * (haut - bas); S = []
    for i in np.flatnonzero(r > seuil):
        if S and i - S[-1][1] <= 25: S[-1][1] = i
        else: S.append([i, i])
    return [(x / 100, (y + 1) / 100) for x, y in S if y - x >= 9], haut - bas
def colle(L):
    """recolle apostrophes et ponctuation, retire les guillemets"""
    out = []
    for w, a, b in L:
        w = w.replace("«", "").replace("»", "").replace('"', "").strip()
        if not w: continue
        if out and (w[0] in "'’-" or re.fullmatch(r"[!?:;%€]+", w)): out[-1][0] += (" " if w[0] in "!?:;%€" else "") + w; out[-1][2] = b
        else: out.append([w, a, b])
    return out
def transcrire(a, S, vocab=""):
    """chaque prise est séparée par un court silence artificiel : les temps des mots sont bien plus justes"""
    P, off, t = [], [], 0; g = 10 ** ((-3 - 20 * np.log10(np.percentile(abs(a), 99.9) + 1e-6)) / 20)
    for x, y in S:
        x = max(0, x - .06); p = a[int(x * 16000):int((y + .1) * 16000)] * g; off.append((t, t + len(p) / 16000, x)); P += [p, np.zeros(5600, np.float32)]; t += len(p) / 16000 + .35
    R = [[] for _ in S]; seg, inf = modele().transcribe(np.clip(np.concatenate(P), -1, 1), word_timestamps=True, condition_on_previous_text=False, initial_prompt=vocab or None)
    for w, a0, b0 in colle([[w.word.strip(), w.start, w.end] for s in seg for w in s.words]):
        c = (max(a0, b0 - .3) + b0) / 2; k = min(range(len(S)), key=lambda k: max(off[k][0] - c, c - off[k][1], 0)); R[k].append([w, off[k][2] + max(0, a0 - off[k][0]), off[k][2] + b0 - off[k][0]])
    return R
def depuis_srt(p, S):
    R = [[] for _ in S]; sec = lambda x: sum(float(v) * m for v, m in zip(x.replace(",", ".").split(":"), (3600, 60, 1)))
    for b in re.split(r"\n\s*\n", open(p, encoding="utf-8-sig").read().strip()):
        m = re.search(r"([\d:,.]+)\s*-->\s*([\d:,.]+)[^\n]*\n(.+)", b, re.S)
        if not m: continue
        a, z = sec(m[1]), sec(m[2]); ws = re.sub(r"<[^>]+>", "", m[3]).split()
        ks = [k for k, (x, y) in enumerate(S) if min(y, z) - max(x, a) > .05]
        if not ks or not ws: continue
        pl = [(k, max(S[k][0], a), min(S[k][1], z)) for k in ks]; tot = sum(y - x for _, x, y in pl); nc = sum(len(w) + 1 for w in ws); pos = 0
        def ou(q):
            q *= tot
            for k, x, y in pl:
                if q <= y - x + 1e-6: return k, x + q
                q -= y - x
            return pl[-1][0], pl[-1][2]
        for w in ws: k, t = ou(pos / nc); pos += len(w) + 1; _, t2 = ou(pos / nc); R[k].append([w, t, max(t + .05, min(t2, S[k][1]))])
    return [colle(r) for r in R]
def main():
    p = argparse.ArgumentParser(); p.add_argument("video"); p.add_argument("dossier"); p.add_argument("--srt"); p.add_argument("--vocab", default=""); q = p.parse_args()
    os.makedirs(q.dossier, exist_ok=True); a = son16(q.video); S, dyn = prises(a); R = depuis_srt(q.srt, S) if q.srt else transcrire(a, S, q.vocab)
    P = []; i = 0
    for (x, y), r in zip(S, R):
        if not r: continue      # bruit, respiration, papier
        ms = []
        for w, s, e in r: ms.append({"i": i, "mot": w, "a": round(max(x - .05, s), 3), "b": round(min(y + .05, e), 3)}); i += 1
        P.append({"debut": x, "fin": y, "mots": ms})
    info = subprocess.run([o.FFMPEG, "-hide_banner", "-i", q.video], capture_output=True).stderr.decode(errors="ignore"); im = os.path.join(q.dossier, "_image.png"); o.ff("-ss", P[0]["debut"], "-i", q.video, "-frames:v", 1, im); w, h = Image.open(im).size
    json.dump({"video": os.path.abspath(q.video), "largeur": w, "hauteur": h, "duree": round(len(a) / 16000, 3), "hdr": bool(re.search("arib-std-b67|smpte2084", info)), "prises": P}, open(os.path.join(q.dossier, "analyse.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(os.path.join(q.dossier, "transcription.txt"), "w", encoding="utf-8") as f:
        for k, x in enumerate(P):
            trou = x["debut"] - P[k - 1]["fin"] if k else 0; f.write(f"prise {k:3d} · {x['debut']:7.2f}s · silence avant {trou:4.1f}s | " + " ".join(f"[{m['i']}]{m['mot']}" for m in x["mots"]) + "\n")
    # planche : une image par prise dans le cadre 9:16, avec une grille pour lire les coordonnées
    pas = max(1, len(P) // 20 + 1); T = P[::pas]; s = max(1080 / w, 1920 / h); pl = Image.new("RGB", (220 * 7, 395 * ((len(T) + 6) // 7)))
    for n, x in enumerate(T):
        o.ff("-ss", (x["debut"] + x["fin"]) / 2, "-i", q.video, "-frames:v", 1, im); m = Image.open(im).convert("RGB").resize((round(w * s * .2), round(h * s * .2))); m = m.crop(((m.width - 216) // 2, (m.height - 384) // 2, (m.width - 216) // 2 + 216, (m.height - 384) // 2 + 384)); d = ImageDraw.Draw(m)
        for g in range(200, 1920, 200):
            d.line((0, g / 5, 216, g / 5), fill=(255, 255, 0)); d.text((1, g / 5), str(g), fill=(255, 255, 0))
            if g < 1080: d.line((g / 5, 0, g / 5, 384), fill=(0, 255, 255)); d.text((g / 5, 1), str(g), fill=(0, 255, 255))
        d.text((4, 370), f"prise {n * pas}", fill="white"); pl.paste(m, (n % 7 * 220, n // 7 * 395))
    pl.save(os.path.join(q.dossier, "visages.jpg"), quality=88); os.remove(im); voix = sum(x["fin"] - x["debut"] for x in P)
    print(f"✓ {len(a) / 16000:.0f} s de vidéo, {voix:.0f} s de vraie parole, {len(P)} prises, {i} mots · image {w}×{h}{' · HDR (sera converti)' if json.load(open(os.path.join(q.dossier, 'analyse.json'), encoding='utf-8'))['hdr'] else ''}")
    if dyn < 22: print("⚠ Son peu contrasté (bruit de fond ou musique) : vérifie les coupes avec attention.")
    print("  À lire : transcription.txt et visages.jpg")
if __name__ == "__main__": main()
