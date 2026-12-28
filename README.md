# GTA-map-style

Génère une carte stylisée « façon GTA » (inspiration Vice City : néon rose, sable chaud, nuit violette) d'une ville, à partir de données **OpenStreetMap** (licence ODbL).

> Le style est une création originale inspirée de l'esthétique Vice City — aucun asset, logo ou police de Rockstar Games n'est utilisé.
> Les données cartographiques proviennent d'OpenStreetMap © contributeurs OpenStreetMap (ODbL 1.0), pas de Google Earth/Maps (dont le scraping est interdit par leurs CGU).

## Installation

```bash
pip install -r requirements.txt
```

## Utilisation

```bash
# Toute une ville (géocodée via Nominatim) :
python gta_style_map.py "Miami Beach, Floride, USA" miami.png

# Ou une zone précise (nord,sud,est,ouest en degrés) :
python gta_style_map.py --bbox 25.7920,25.7720,-80.1400,-80.1200 zone.png
```

## Application web

Une interface web (Streamlit) permet de générer la carte dans le navigateur :

```bash
streamlit run app.py
```

Puis ouvrez http://localhost:8501, choisissez une ville ou une bbox, et cliquez sur « Générer la carte ».

### Déploiement en ligne (gratuit)
1. Connectez-vous sur [share.streamlit.io](https://share.streamlit.io) avec votre compte GitHub.
2. « New app » → dépôt `Ulysse29/GTA-map-style`, branche `vibe/gta-style-map-e1f0aa`, fichier `app.py`.
3. L'application sera accessible via une URL publique du type `https://<nom>.streamlit.app`.

## Personnalisation

La charte graphique se règle via les constantes de couleur en haut de `gta_style_map.py` (`BG`, `SEA`, `LAND`, `PARK`, `WATER`, `BUILDING`, `ROAD`, `ROAD_GLOW`, `TITLE`, `STROKE`), ainsi que l'épaisseur des routes et du halo.

## Exemple de rendu

Carte de Monaco générée avec ce script : fond nuit violette, routes néon rose avec halo, terre sable, parcs verts, bâtiments violets, titre jaune à contour violet.
