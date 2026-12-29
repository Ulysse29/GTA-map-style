#!/usr/bin/env python3
"""Carte stylisée "façon GTA" d'une ville, à partir de données OpenStreetMap (ODbL).

Usage :
    python gta_style_map.py "Miami Beach, Floride, USA" carte.png
    python gta_style_map.py --bbox 25.7920,25.7720,-80.1400,-80.1200 carte.png

Données : OpenStreetMap via Overpass (© OpenStreetMap contributors, ODbL 1.0).
Le style est une création originale inspirée des visuels Vice City (aucun asset Rockstar).
"""
import argparse

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import geopandas as gpd
import osmnx as ox
from shapely.geometry import box, Point
from shapely.ops import unary_union, polygonize
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Polygon as MplPolygon

# Miroirs Overpass essayés dans l'ordre jusqu'à succès (le principal 403/rate-limit souvent).
# osmnx ajoute "/interpreter" lui-même : ne PAS inclure ce suffixe ici.
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api",
    "https://overpass.kumi.systems/api",
    "https://overpass.private.coffee/api",
    "https://overpass.osm.ch/api",
]
ox.settings.overpass_url = OVERPASS_ENDPOINTS[0]
ox.settings.use_cache = True
ox.settings.log_console = False


def _with_overpass_fallback(fetch_fn, *args, **kwargs):
    """Exécute fetch_fn en essayant chaque miroir Overpass à la suite."""
    last_err = None
    for url in OVERPASS_ENDPOINTS:
        ox.settings.overpass_url = url
        try:
            return fetch_fn(*args, **kwargs)
        except Exception as e:
            last_err = e
    raise RuntimeError(
        f"Tous les miroirs Overpass ont échoué. Dernière erreur ({url}) : {last_err}"
    )

BG = "#ebebeb"        # fond gris-blanc (terre)
SEA = "#01abc8"       # océan turquoise vif
LAND = "#ebebeb"      # terre claire
PARK = "#619f97"      # végétation vert sauge
WATER = "#9bc3c9"     # eau intérieure turquoise pâle
BEACH = "#f2e3c9"     # sable pâle
BUILDING = "#c9c9c9"  # blocs gris
ROAD = "#f28c28"      # routes orange
ROAD_GLOW = "#ff6b1a" # halo orange soutenu
TITLE = "#2b2b2b"     # titre gris anthracite
STROKE = "#ffffff"    # contour blanc

TAGS = {
    "landuse": ["residential", "commercial", "industrial", "retail", "grass",
                "cemetery", "forest", "meadow", "farmland", "orchard",
                "village_green", "recreation_ground"],
    "leisure": ["park", "garden", "pitch", "playground"],
    "natural": ["water", "bay", "beach", "coastline"],
    "waterway": ["river", "stream", "canal"],
    "building": True,
}

# Distinction des zones : urbain (sable), espaces verts, eau, plages
LAND_LANDUSE = {"residential", "commercial", "industrial", "retail"}
GREEN_LANDUSE = {"grass", "forest", "meadow", "farmland", "orchard",
                 "cemetery", "village_green", "recreation_ground"}
WATER_NATURAL = {"water", "bay"}


def resolve_bbox(place, bbox_arg, pad=0.002):
    """Retourne (bbox, limite_gdf) : bbox au format (left, bottom, right, top)
    attendu par osmnx, plus le GeoDataFrame de la limite administrative géocodée.
    limite_gdf vaut None en cas de bbox manuelle ou de repli sur un point."""
    if bbox_arg:
        n, s, e, w = (float(v) for v in bbox_arg.split(","))  # saisie : nord,sud,est,ouest
        return (w, s, e, n), None
    try:
        gdf = ox.geocode_to_gdf(place)
        w, s, e, n = gdf.total_bounds  # xmin, ymin, xmax, ymax
        return (w - pad, s - pad, e + pad, n + pad), gdf
    except Exception:
        lat, lon = ox.geocode(place)  # point (petit lieu)
        big = 0.01  # ~1 km
        return (lon - big, lat - big, lon + big, lat + big), None


def fetch_edges(bbox):
    G = _with_overpass_fallback(
        ox.graph_from_bbox, bbox, network_type="drive", simplify=True)
    _, edges = ox.graph_to_gdfs(G)
    return edges.to_crs(3857)


def fetch_features(bbox):
    return _with_overpass_fallback(
        ox.features_from_bbox, bbox, tags=TAGS).to_crs(3857)


def build_layers(feats):
    """Découpe les features OSM en calques : land / beach / water / park / building."""
    def mask(col, values=None):
        if col not in feats.columns:
            return feats.iloc[0:0]
        if values is None:
            return feats[feats[col].notna()]
        return feats[feats[col].isin(values)]

    return {
        "beach": mask("natural", {"beach"}),
        "water": mask("natural", WATER_NATURAL),
        "waterway": mask("waterway"),  # rivières / canaux (lignes)
        "coastline": mask("natural", {"coastline"}),  # lignes de côte (lignes)
        "park": pd.concat([mask("leisure"), mask("landuse", GREEN_LANDUSE)]),
        "building": mask("building"),
    }


def land_polygon(bbox, coast_gdf, edges):
    """Construit la masse terrestre depuis les lignes de côte OSM et le cadre.

    La côte traverse le cadre ; on polygonise (côte + bords du cadre) et on
    garde les polygones qui contiennent le centre du réseau routier (la terre).
    Retourne None si pas de côte dans le cadre (rendu intérieur)."""
    if coast_gdf is None or coast_gdf.empty:
        return None
    b = gpd.GeoSeries([box(*bbox)], crs=4326).to_crs(coast_gdf.crs).iloc[0]
    lines = []
    for g in coast_gdf.geometry:
        if g is None or g.is_empty:
            continue
        g = g.intersection(b)
        if g.geom_type == "LineString":
            lines.append(g)
        elif g.geom_type == "MultiLineString":
            lines.extend(g.geoms)
    if not lines:
        return None
    merged = unary_union([*lines, b.exterior])
    cx = (edges.total_bounds[0] + edges.total_bounds[2]) / 2
    cy = (edges.total_bounds[1] + edges.total_bounds[3]) / 2
    center = Point(cx, cy)
    land = [p for p in polygonize(merged) if p.contains(center)]
    if not land:
        return None
    return gpd.GeoDataFrame(geometry=[unary_union(land)], crs=coast_gdf.crs)


def polygons_of(gdf):
    patches = []
    for geom in gdf.geometry.dropna():
        geoms = geom.geoms if geom.geom_type == "MultiPolygon" else [geom]
        for g in geoms:
            if g.geom_type == "Polygon" and not g.is_empty:
                patches.append(MplPolygon(np.asarray(g.exterior.coords)))
    return patches


def build_figure(edges, layers, title, land_gdf=None, bbox=None, dpi=200):
    """Construit la figure matplotlib stylisée (sans la sauvegarder).

    layers : dict nom -> GeoDataFrame (polygones et/ou lignes).
    land_gdf : polygone de la limite administrative (masse terrestre) ;
    si None, un rectangle englobant les routes fait office de terre.
    Retourne la figure ; l'appelant est responsable de la fermer (plt.close).
    """
    segments = [np.asarray(g.coords) for g in edges.geometry if g.geom_type == "LineString"]

    fig, ax = plt.subplots(figsize=(12, 12), dpi=dpi)
    fig.patch.set_facecolor(SEA)   # la mer turquoise est le fond partout
    ax.set_facecolor(SEA)

    # Masse terrestre : limite administrative si fournie, sinon construction
    # depuis les lignes de côte OSM ; repli rectangle si aucune côte (intérieur)
    if land_gdf is not None and not land_gdf.empty:
        land = land_gdf.to_crs(3857)
    else:
        coast = layers.pop("coastline", None)
        land = land_polygon(bbox, coast, edges) if (bbox and coast is not None) else None
    if land is None:
        xmin, ymin, xmax, ymax = edges.total_bounds
        land = gpd.GeoDataFrame(geometry=[box(xmin, ymin, xmax, ymax)], crs=edges.crs)
    ax.add_collection(PatchCollection(polygons_of(land), facecolor=LAND,
                                      edgecolor="none", alpha=1.0, zorder=1))

    style = {"beach": (BEACH, 0.95, 1.5, "none"),
             "water": (WATER, 0.95, 2, "none"),
             "waterway": (WATER, 1.0, 2.5, "none"),
             "park": (PARK, 0.95, 3, "none"),
             "building": (BUILDING, 0.9, 4, "#ffffff")}
    for name, gdf in layers.items():
        color, alpha, z, edge = style.get(name, ("#888888", 0.9, 1, "none"))
        if gdf is None or gdf.empty:
            continue
        lines = [np.asarray(g.coords) for g in gdf.geometry if g.geom_type == "LineString"]
        if lines:  # rivières, canaux, etc.
            ax.add_collection(LineCollection(lines, colors=color, linewidths=2.5,
                                             alpha=alpha, capstyle="round", zorder=z))
        polys = polygons_of(gdf)
        if polys:
            ax.add_collection(PatchCollection(polys, facecolor=color,
                                              edgecolor=edge, linewidths=0.3,
                                              alpha=alpha, zorder=z))

    ax.add_collection(LineCollection(segments, colors=ROAD_GLOW, linewidths=6,
                                     alpha=0.15, capstyle="round", zorder=5))
    ax.add_collection(LineCollection(segments, colors=ROAD, linewidths=1.6,
                                     capstyle="round", zorder=6))

    xmin, ymin, xmax, ymax = edges.total_bounds
    m = (xmax - xmin) * 0.15
    ax.set_xlim(xmin - m, xmax + m)
    ax.set_ylim(ymin - m, ymax + m)
    ax.set_aspect("equal")
    ax.axis("off")

    stroke = [pe.withStroke(linewidth=7, foreground=STROKE)]
    ax.text(0.03, 0.96, title.upper(), transform=ax.transAxes, fontsize=40,
            fontweight="bold", fontstyle="italic", color=TITLE, va="top",
            path_effects=stroke, zorder=10)
    ax.text(0.03, 0.885, "carte stylisée — données © OpenStreetMap (ODbL)",
            transform=ax.transAxes, fontsize=11, color="#4a4a4a", va="top",
            alpha=0.85, zorder=10)
    ax.annotate("", xy=(0.94, 0.92), xytext=(0.94, 0.85), xycoords=ax.transAxes,
                arrowprops=dict(arrowstyle="-|>", color=ROAD, lw=2.5), zorder=10)
    ax.text(0.94, 0.935, "N", transform=ax.transAxes, fontsize=18, fontweight="bold",
            color=ROAD, ha="center", va="bottom", path_effects=stroke, zorder=10)
    return fig


def render(edges, layers, title, out, land_gdf=None, bbox=None, dpi=200):
    fig = build_figure(edges, layers, title, land_gdf=land_gdf, bbox=bbox, dpi=dpi)
    fig.savefig(out, facecolor=SEA, bbox_inches="tight", pad_inches=0.15, dpi=dpi)
    plt.close(fig)
    n = sum(1 for g in edges.geometry if g.geom_type == "LineString")
    print(f"OK -> {out} ({n} segments de routes)")


def main():
    p = argparse.ArgumentParser(description="Carte stylisée façon GTA depuis OpenStreetMap")
    p.add_argument("place", nargs="?", help='ex: "Miami Beach, Floride, USA"')
    p.add_argument("out", nargs="?", default="gta_map.png")
    p.add_argument("--bbox", help="nord,sud,est,ouest en degrés (ex: 25.792,25.772,-80.140,-80.120)")
    a = p.parse_args()
    if not a.place and not a.bbox:
        p.error("indiquez une ville ou --bbox")
    bbox, limit = resolve_bbox(a.place, a.bbox)
    feats = fetch_features(bbox)
    render(fetch_edges(bbox), build_layers(feats), a.place or "ZONE", a.out,
           land_gdf=limit, bbox=bbox)


if __name__ == "__main__":
    main()
