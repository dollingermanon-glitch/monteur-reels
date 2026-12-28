#!/usr/bin/env python3
"""Installe tout ce qu'il faut (Mac, Windows, Linux) dans un dossier à part, sans rien modifier d'autre.
Usage : python3 installer.py        → affiche le chemin du Python à utiliser ensuite."""
import os, subprocess, sys, venv
ICI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(os.path.expanduser("~"), ".monteur-reels")
PY = os.path.join(BASE, "Scripts" if os.name == "nt" else "bin", "python.exe" if os.name == "nt" else "python")
if sys.version_info < (3, 9): sys.exit("✗ Python 3.9 ou plus récent est nécessaire (python.org).")
if not os.path.exists(PY):
    print("→ Création de l'espace de travail", BASE); venv.create(BASE, with_pip=True)
print("→ Installation des outils (montage, transcription)…", flush=True)
r = subprocess.run([PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", "numpy", "pillow", "faster-whisper", "imageio-ffmpeg"])
if r.returncode: sys.exit("✗ L'installation a échoué : vérifie la connexion internet, puis relance.")
test = f"""
import sys; sys.path.insert(0, {ICI!r})
import outils as o, analyser as a, subprocess
subprocess.run([o.FFMPEG, '-version'], check=True, capture_output=True); o.pastille('Prêt 🎬', 60)
print('✓ Montage : prêt', flush=True)
try: a.modele(); print('✓ Transcription : prête', flush=True)
except Exception as e: print('⚠ Transcription automatique indisponible (téléchargement du modèle refusé :', type(e).__name__ + ').\\n  Solution : autoriser huggingface.co, ou fournir un fichier .srt (option --srt).')
"""
print("→ Vérification (la première fois, le modèle de transcription se télécharge : environ 1,6 Go)…", flush=True)
r = subprocess.run([PY, "-c", test])
if r.returncode: sys.exit("✗ La vérification a échoué (voir le message ci-dessus).")
print(f"\nPython à utiliser pour la suite :\n{PY}")
