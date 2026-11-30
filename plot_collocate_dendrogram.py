#!/usr/bin/env python3
"""Draw the full dendrogram of the collocate lemmas (autism_collocate_tree.csv), every lemma a leaf.

Writes autism_collocate_dendrogram.svg (vector, searchable text; open it in a browser and zoom) and
autism_collocate_dendrogram.png. The tree is drawn exactly as clustered: nothing is cut or truncated.

Usage: python3 plot_collocate_dendrogram.py [--prefix autism_collocate] [--row-inches 0.075]
"""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.cluster.hierarchy import dendrogram

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", default=str(HERE / "autism_collocate"))
    ap.add_argument("--row-inches", type=float, default=0.075, help="height of one leaf")
    ap.add_argument("--width", type=float, default=14.0)
    ap.add_argument("--png-dpi", type=int, default=100)
    args = ap.parse_args()

    with open(args.prefix + "_tree.csv", newline="", encoding="utf-8") as f:
        Z = np.array([[float(r["child_1"]), float(r["child_2"]), float(r["distance"]), float(r["size"])]
                      for r in csv.DictReader(f)])
    with open(args.prefix + "_leaves.csv", newline="", encoding="utf-8") as f:
        words = [r["lemma"] for r in csv.DictReader(f)]
    n = len(words)
    assert len(Z) == n - 1

    fig, ax = plt.subplots(figsize=(args.width, n * args.row_inches + 1))
    dendrogram(Z, orientation="left", labels=words, leaf_font_size=args.row_inches * 72 * 0.8,
               color_threshold=0, above_threshold_color="#333333", ax=ax)
    ax.set_xlabel("Ward distance")
    ax.set_ylim(0, n * 10)
    ax.margins(y=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=2)
    fig.subplots_adjust(left=0.02, right=0.9, top=1 - 0.5 / (n * args.row_inches + 1),
                        bottom=0.5 / (n * args.row_inches + 1) + 0.005)
    fig.savefig(args.prefix + "_dendrogram.svg")
    fig.savefig(args.prefix + "_dendrogram.png", dpi=args.png_dpi)
    print(f"{n} leaves; wrote {args.prefix}_dendrogram.svg and .png")


if __name__ == "__main__":
    main()
