# GTA Map Style

Générateur de cartes de rues inspirées de l'ambiance visuelle des cartes de jeux
en monde ouvert. Il télécharge le réseau routier depuis OpenStreetMap et le rend
avec une palette sombre et des couleurs distinctes selon l'importance des routes.
Le style est original et n'utilise aucun visuel du jeu.

## Prérequis

- Python 3.10 ou plus récent
- Une connexion Internet pour récupérer les données OpenStreetMap

## Installation

```bash
python -m venv .venv
source .venv/bin/activate  # Windows : .venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Utilisation

```bash
python gta_style_map.py "Los Angeles, California, USA" --output los-angeles.png
```

Le réseau routier est utilisé par défaut. Choisissez un autre type de réseau et
une résolution différente avec :

```bash
python gta_style_map.py "San Andreas, California, USA" \
  --network-type drive --output san-andreas.png --dpi 240
```

Types pris en charge : `drive`, `walk`, `bike`, `all` et `all_private`.
Le lieu doit être suffisamment précis pour être trouvé par le géocodeur
OpenStreetMap.

## Données et attribution

Les données proviennent d'OpenStreetMap et sont soumises à la licence
[ODbL](https://www.openstreetmap.org/copyright). Le géocodage et le téléchargement
des données sont effectués par OSMnx. Respectez les conditions d'utilisation des
services OpenStreetMap et fournissez une attribution appropriée lors de la
redistribution des cartes générées.
