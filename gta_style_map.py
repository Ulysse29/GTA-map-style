#!/usr/bin/env python3
"""Create an original, GTA-inspired street map from OpenStreetMap data."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
import osmnx as ox


BACKGROUND = "#172b36"
ROAD_COLORS = {
    "local": "#91aaa8",
    "collector": "#d2ae70",
    "arterial": "#e48b75",
    "motorway": "#f0d7a1",
}
ROAD_WIDTHS = {
    "local": 0.45,
    "collector": 0.8,
    "arterial": 1.15,
    "motorway": 1.55,
}

ROAD_TYPES = {
    "motorway": {"motorway", "motorway_link"},
    "arterial": {"trunk", "trunk_link", "primary", "primary_link"},
    "collector": {
        "secondary",
        "secondary_link",
        "tertiary",
        "tertiary_link",
    },
}


def _road_class(highway):
    highway_types = set(highway) if isinstance(highway, (list, tuple, set)) else {highway}
    for road_class in ("motorway", "arterial", "collector"):
        if highway_types & ROAD_TYPES[road_class]:
            return road_class
    return "local"


def create_map(place, output, network_type="drive", dpi=300):
    """Fetch and render a place's road network to an image file."""
    graph = ox.graph_from_place(place, network_type=network_type, simplify=True)
    graph = ox.project_graph(graph)

    segments = {road_class: [] for road_class in ROAD_COLORS}
    for start, end, _, data in graph.edges(keys=True, data=True):
        geometry = data.get("geometry")
        if geometry is not None:
            segment = list(geometry.coords)
        else:
            segment = [
                (graph.nodes[start]["x"], graph.nodes[start]["y"]),
                (graph.nodes[end]["x"], graph.nodes[end]["y"]),
            ]
        segments[_road_class(data.get("highway"))].append(segment)

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(12, 12), facecolor=BACKGROUND)
    ax.set_facecolor(BACKGROUND)
    for road_class in ("local", "collector", "arterial", "motorway"):
        if segments[road_class]:
            ax.add_collection(
                LineCollection(
                    segments[road_class],
                    colors=ROAD_COLORS[road_class],
                    linewidths=ROAD_WIDTHS[road_class],
                    capstyle="round",
                    zorder=("local", "collector", "arterial", "motorway").index(
                        road_class
                    ),
                )
            )

    ax.autoscale()
    ax.margins(0.025)
    ax.set_aspect("equal", adjustable="datalim")
    ax.axis("off")

    fig.text(
        0.055,
        0.94,
        place.upper(),
        color="#f0d7a1",
        fontsize=19,
        fontweight="bold",
        ha="left",
        va="top",
        family="sans-serif",
    )
    fig.text(
        0.057,
        0.91,
        "STREET NETWORK  /  OPENSTREETMAP",
        color="#91aaa8",
        fontsize=7,
        ha="left",
        va="top",
        family="sans-serif",
        linespacing=1.5,
    )
    legend = [
        Line2D([0], [0], color=ROAD_COLORS[name], lw=ROAD_WIDTHS[name] + 0.5, label=label)
        for name, label in (
            ("motorway", "Motorways"),
            ("arterial", "Main roads"),
            ("collector", "Secondary roads"),
            ("local", "Local streets"),
        )
    ]
    ax.legend(
        handles=legend,
        loc="lower left",
        frameon=False,
        labelcolor="#d6e0d9",
        fontsize=8,
        handlelength=2.2,
    )

    fig.savefig(
        output,
        dpi=dpi,
        facecolor=BACKGROUND,
        bbox_inches="tight",
        pad_inches=0.25,
    )
    plt.close(fig)
    return output


def main():
    parser = argparse.ArgumentParser(
        description="Generate an original GTA-inspired street map using OpenStreetMap."
    )
    parser.add_argument("place", help='Place to map, e.g. "Los Angeles, California, USA"')
    parser.add_argument("-o", "--output", default="map.png", help="Output image path")
    parser.add_argument(
        "--network-type",
        choices=("drive", "walk", "bike", "all", "all_private"),
        default="drive",
        help="OpenStreetMap network type to download (default: drive)",
    )
    parser.add_argument("--dpi", type=int, default=300, help="Image resolution (default: 300)")
    args = parser.parse_args()

    if args.dpi <= 0:
        parser.error("--dpi must be a positive integer")

    output = create_map(args.place, args.output, args.network_type, args.dpi)
    print(f"Map saved to {output}")


if __name__ == "__main__":
    main()
