#!/usr/bin/env python3
"""Application web : carte stylisée "façon GTA" d'une ville, depuis OpenStreetMap.

Lancement local :  streamlit run app.py
Données © OpenStreetMap contributors (ODbL 1.0). Style original inspiré Vice City.
"""
import io
import math

import streamlit as st

import gta_style_map as gm

st.set_page_config(page_title="GTA Map Style", page_icon="🗺️", layout="wide")

st.title("🗺️ GTA Map Style")
st.caption(
    "Carte stylisée façon GTA générée depuis OpenStreetMap "
    "(© contributeurs OpenStreetMap, ODbL 1.0) — style original, aucun asset Rockstar."
)

zone_title = "ZONE"  # valeur neutre (Streamlit exécute tout le script à chaque run)

with st.sidebar:
    st.header("Zone à cartographier")
    mode = st.radio("Mode", ["Ville (nom)", "Coordonnées (bbox)"])
    if mode == "Ville (nom)":
        place = st.text_input("Ville", "Miami Beach, Floride, USA")
        bbox_arg = None
    else:
        place = None
        raw = st.text_input(
            "Bbox (nord,sud,est,ouest) ou point Google Maps (lat,lon)",
            "48.55778837731341, -4.698608175544857",
        )
        radius = st.slider("Rayon autour du point (km)", 0.3, 3.0, 0.7, 0.1)
        zone_title = st.text_input("Titre de la carte", "PORTSALL")
        bbox_arg = None
        try:
            parts = [float(v) for v in raw.replace(" ", "").split(",")]
        except ValueError:
            parts = []
        if len(parts) == 4:                          # nord,sud,est,ouest
            bbox_arg = raw
        elif len(parts) == 2:                        # lat,lon Google Maps
            lat, lon = parts
            dlat = radius / 111.0                    # 1° de latitude ≈ 111 km
            dlon = dlat / math.cos(math.radians(lat))  # 1° de longitude ≈ 111·cos(lat) km
            bbox_arg = (f"{lat + dlat:.5f},{lat - dlat:.5f},"
                        f"{lon + dlon:.5f},{lon - dlon:.5f}")
        else:
            st.error("Saisis soit 4 valeurs (nord,sud,est,ouest), soit 2 (lat,lon).")
    dpi = st.slider("Résolution (dpi)", 100, 300, 200, step=25)
    run = st.button("🎨 Générer la carte", type="primary")

if run:
    if not place and not bbox_arg:
        st.error("Saisis une ville, ou des coordonnées valides (4 ou 2 valeurs).")
    else:
      with st.spinner("Téléchargement des données OpenStreetMap et rendu…"):
        try:
            bbox, limit = gm.resolve_bbox(place, bbox_arg)
            title = place or zone_title
            edges = gm.fetch_edges(bbox)
            feats = gm.fetch_features(bbox)
            layers = gm.build_layers(feats)
            fig = gm.build_figure(edges, layers, title, land_gdf=limit, bbox=bbox, dpi=dpi)
            buf = io.BytesIO()
            fig.savefig(buf, format="png", facecolor=gm.SEA,
                        bbox_inches="tight", pad_inches=0.15, dpi=dpi)
            import matplotlib.pyplot as plt
            plt.close(fig)
            png = buf.getvalue()
            st.image(png, caption=f"{title} — {len(edges)} routes")
            st.download_button(
                "⬇️ Télécharger le PNG", png,
                file_name="carte_gta_style.png", mime="image/png",
            )
        except Exception as e:
            st.error(f"Erreur pendant la génération : {e}")
            st.info("Conseils : réessayez, testez un nom de ville plus connu "
                    "(ex. « Paris, France »), ou utilisez le mode « Coordonnées (bbox) » "
                    "pour les petits lieux.")
else:
    st.info("Choisissez une ville ou une zone dans la barre latérale, puis cliquez sur « Générer la carte ».")
