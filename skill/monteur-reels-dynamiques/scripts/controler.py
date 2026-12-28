#!/usr/bin/env python3
"""Étape 4. Contrôle le fichier final : durée, niveau du son, planche d'images, et réécoute (doublons, mots mangés).
Usage : controler.py <dossier> [--sans-ecoute]"""
import json, os, re, subprocess, sys
import outils as o, analyser as an
d = sys.argv[1]; f = os.path.join(d, "reel.mp4"); r = subprocess.run([o.FFMPEG, "-hide_banner", "-i", f, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"], capture_output=True).stderr.decode(errors="ignore")
b = r[r.rindex("Summary"):]; i, p = float(re.search(r"I:\s+(-?[\d.]+)", b)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", b)[1]); print("durée", re.search(r"Duration: ([\d:.]+)", r)[1], "·", f"son {i} LUFS (attendu : -16 à -12) · crête {p} dB", "✓" if -16 <= i <= -12 and p < -.5 else "✗ à corriger")
o.ff("-i", f, "-vf", "fps=2/3,scale=200:-2,tile=10x6", "-frames:v", 1, os.path.join(d, "planche-finale.jpg")); print("→ planche-finale.jpg")
if "--sans-ecoute" not in sys.argv:
    a = an.son16(f)
    for s in an.modele().transcribe(a, condition_on_previous_text=False)[0]: print(f"{s.start:6.1f} s  {s.text.strip()}")
    print("Relis : phrase en double ? mot coupé ? « euh » oublié ?")
