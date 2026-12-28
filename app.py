#!/usr/bin/env python3
"""Application web : carte stylisée "façon GTA" d'une ville, depuis OpenStreetMap.

Lancement local :  streamlit run app.py
Données © OpenStreetMap contributors (ODbL 1.0). Style original inspiré Vice City.
"""
import io

import streamlit as st

import gta_style_map as gm

st.set_page_config(page_title="GTA Map Style", page_icon="🗺️", layout="wide")

st.title("🗺️ GTA Map Style")
st.caption(
    "Carte stylisée façon GTA générée depuis OpenStreetMap "
    "(© contributeurs OpenStreetMap, ODbL 1.0) — style original, aucun asset Rockstar."
)

with st.sidebar:
    st.header("Zone à cartographier")
    mode = st.radio("Mode", ["Ville (nom)", "Coordonnées (bbox)"])
    if mode == "Ville (nom)":
        place = st.text_input("Ville", "Miami Beach, Floride, USA")
        bbox_arg = None
    else:
        place = None
        bbox_arg = st.text_input(
            "Bbox (nord,sud,est,ouest)", "25.7920,25.7720,-80.1400,-80.1200"
        )
    dpi = st.slider("Résolution (dpi)", 100, 300, 200, step=25)
    run = st.button("🎨 Générer la carte", type="primary")

if run:
    with st.spinner("Téléchargement des données OpenStreetMap et rendu…"):
        try:
            bbox = gm.resolve_bbox(place, bbox_arg)
            title = place or "ZONE"
            edges = gm.fetch_edges(bbox)
            feats = gm.fetch_features(bbox)
            layers = {
                "land": feats[feats["landuse"].notna()] if "landuse" in feats else None,
                "water": feats[feats["natural"].notna()] if "natural" in feats else None,
                "park": feats[feats["leisure"].notna()] if "leisure" in feats else None,
                "building": feats[feats["building"].notna()] if "building" in feats else None,
            }
            fig = gm.build_figure(edges, layers, title, dpi=dpi)
            buf = io.BytesIO()
            fig.savefig(buf, format="png", facecolor=gm.BG,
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
