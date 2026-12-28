# Écrire plan.json

Tout se cale sur les **numéros de mots** de `transcription.txt` : si une coupe change, tout suit. Pour un temps fixe, écris `"12.5s"`.

## Structure
```json
{
 "rythme": "vif",
 "visage": [470, 560, 930, 1160],
 "supprimer": [[164, 164], [40, 52]],
 "corrections": {"86": "Basic-Fit"},
 "respirations": {"108": 1},
 "cadre": [{"de": 12, "a": 200}],
 "chrono": {"de": 12, "a": 200, "duree": 60},
 "elements": []
}
```
- `visage` : gauche, haut, droite, bas, lus sur `visages.jpg`. Il sert à placer les visuels du côté libre et à protéger le visage.
- `supprimer` : du mot X au mot Y inclus. `corrections` : change l'écrit, pas le son ; `""` cache un mot.
- `respirations` : secondes ajoutées après le **dernier mot d'une prise**. Prises dans le vrai silence de la vidéo.
- `cadre` : passages où la vidéo passe en carte sur le fond de marque.
- `chrono` : secondes réelles. Le script règle les respirations pour tomber à 0 ; il en faut donc quelques-unes dans la partie. Il refuse si la partie est trop longue.
- Facultatif : `centre_x` (0 à 1, pour une vidéo horizontale où la personne n'est pas au milieu), `sous_titres_y` (1232), `bruitages` (false pour couper), `musique` + `volume_musique` (0.06), `image` : `{"lumiere": 0.03, "contraste": 1.05, "couleur": 1.08}`.

## Tous les éléments
`type`, `de` (mot où il apparaît), `a` (mot où il part) ou `duree`. En option : `zone`, `decalage` (secondes), `rotation`, `son` (`pop`, `woosh`, `ding`, `notif`, `clic`, `aucun`), et `"fond": true` pour prendre tout l'écran sur le fond de marque.

**Zones** : `haut` (défaut), `cote` (à côté du visage, défaut des stories), `centre` (à utiliser avec `fond`), `bas` (seulement un détail décoratif).
**Couleurs** : `blanc`, `marque`, `secondaire`, `encre`, `rouge`, `vert`, ou un code `#...`.
**Textes** : `\n` force un retour à la ligne ; les emojis courants marchent partout.

| Type | Champs |
|---|---|
| `titre` | `lignes`: `[{"texte", "de", "couleur", "taille", "police"}]` ; chaque ligne arrive sur son mot |
| `etiquette` | `texte`, `couleur`, `taille`, `police` |
| `liste` | `lignes`: `[{"texte", "de"}]`, `puce` (✅) |
| `grille` | `cases`: textes, ou `[{"texte", "de"}]` ; `titre`, `colonnes`, `numeros` |
| `chiffre` | `valeur` (« 2 500 € », compte tout seul), `legende` |
| `message` | `messages`: `[{"texte", "de"}]` |
| `image` | `image` (chemin depuis le dossier), `detoure` pour un PNG transparent |
| `emoji` | `emoji`, `taille` |
| `fleches` | rien : trois flèches qui rebondissent vers le bas |
| `story` | voir dessous |
| `comparaison` | `avant`, `apres` : identifiants de deux stories ; `texte_avant`, `texte_apres` |
| `suite` | `stories`: identifiants ; `titre` |

## La fausse story
```json
{"type": "story", "id": "s1", "de": 81, "a": 108, "index": 1, "total": 2,
 "legende": "✅ L'exemple", "fond_story": "photo.jpg",
 "lignes": [
  {"texte": "Abonnée depuis + de 3 mois", "de": 83},
  {"texte": "et pourtant…", "de": 97, "couleur": "marque", "taille": "l"},
  {"image": "pancake.jpg", "de": 104},
  {"lien": "CALCULATEUR", "de": 139}]}
```
`fond_story` : `clair`, `gris`, `sombre`, `marque`, un code ou une photo. `taille` : `s`, `m`, `l`. `"croix": true` barre un mauvais exemple. Pendant une respiration, la story s'agrandit pour être lue (`"grand": false` pour l'éviter). 3 ou 4 lignes maximum.

## Exemple court, sans cadre ni chrono
```json
{"rythme": "pose", "visage": [330, 480, 760, 1050], "sous_titres_y": 1250,
 "elements": [
  {"type": "titre", "de": 0, "a": 9, "lignes": [{"texte": "J'ai failli tout arrêter"}]},
  {"type": "message", "de": 22, "a": 31, "messages": [{"texte": "C'est trop cher…", "de": 24}]},
  {"type": "chiffre", "de": 48, "a": 55, "valeur": "12 ventes", "legende": "en 3 semaines"}]}
```

## Si le contrôle dit…
- **couvre le visage** : autre `zone`, `"fond": true`, ou rectangle `visage` trop large.
- **sous-titres : couvre le visage** : augmente `sous_titres_y` (1300 maximum environ).
- **sort de la zone sûre** : texte trop long, coupe-le.
- **se chevauchent** : fais partir le premier plus tôt.
- **aucun visuel entre…** : il manque une illustration, sauf moment d'émotion voulu.
