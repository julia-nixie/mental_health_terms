#!/usr/bin/env python3
"""Embed every collocate of the autism terms with Qwen3-Embedding and cluster them.

Collocates are the lemmas the collocates page shows (build_collocates_json.lemma, applied to every
word of autism_collocates.csv, the three word kinds together). Each distinct lemma is embedded once
(normalized vectors, sentence-transformers) and clustered with agglomerative clustering, like
cluster_sentences.ipynb.

For each lemma the output also keeps how much it is used: the sum of its frequencies over all variants
and decades (`total_frequency`), the number of variants and decades it appears with, and the first and
last decade.

Output:
    autism_collocate_embeddings.npy   (n_lemmas x dim, row order of autism_collocate_clusters.csv)
    autism_collocate_clusters.csv     lemma, cluster, n_variants, n_decades, first_decade, last_decade,
                                      total_frequency
    autism_collocate_cluster_summary.csv   cluster, size, closest_to_centre (10 lemmas)

Usage: python3 cluster_collocates.py [--model Qwen/Qwen3-Embedding-0.6B] [--clusters 20]

With --distance-threshold T the tree is cut at linkage distance T instead (the number of clusters follows
from T). With neither option the full tree is built (n_clusters=None, distance_threshold=0) and written as
autism_collocate_tree.csv (scipy linkage layout: child_1, child_2, distance, size; node n+i is row i;
leaf numbers refer to autism_collocate_leaves.csv); with --clusters N the tree is cut into N flat
clusters and the two cluster files are written instead.
"""
import argparse
import csv
from pathlib import Path

import numpy as np

from build_collocates_json import lemma

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(HERE / "autism_collocates.csv"))
    ap.add_argument("--model", default="Qwen/Qwen3-Embedding-0.6B")
    ap.add_argument("--clusters", type=int, default=None,
                    help="cut the tree into this many flat clusters; default None = the full tree, no cut")
    ap.add_argument("--distance-threshold", type=float, default=None,
                    help="cut the tree at this linkage distance (n_clusters=None, distance_threshold=T)")
    ap.add_argument("--linkage", default="ward")
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--prefix", default=str(HERE / "autism_collocate"))
    args = ap.parse_args()

    stats = {}                         # lemma -> dict
    with open(args.csv, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            kind = r["pattern"].rsplit("_", 1)[1]
            w = lemma(r["collocate"], kind)
            d = int(r["decade"])
            s = stats.setdefault(w, {"f": 0.0, "variants": set(), "decades": set()})
            s["f"] += float(r["frequency"])
            s["variants"].add((r["term"], r["variant"]))
            s["decades"].add(d)
    words = sorted(stats, key=lambda w: -stats[w]["f"])
    print(f"{len(words)} distinct lemmas")

    import torch
    from sentence_transformers import SentenceTransformer
    from sklearn.cluster import AgglomerativeClustering

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = SentenceTransformer(args.model, device=device)
    model.max_seq_length = 32
    emb = model.encode(words, batch_size=args.batch_size, normalize_embeddings=True, show_progress_bar=True)
    np.save(args.prefix + "_embeddings.npy", emb)
    print("embeddings", emb.shape)

    kw = dict(linkage=args.linkage)
    if args.linkage != "ward":
        kw["metric"] = "cosine"
    if args.clusters is None and args.distance_threshold is None:
        # n_clusters=None with distance_threshold=0 builds the whole tree down to single words.
        model = AgglomerativeClustering(n_clusters=None, distance_threshold=0, compute_distances=True, **kw).fit(emb)
        n = len(words)
        size = np.ones(2 * n - 1, dtype=int)
        for i, (a, b) in enumerate(model.children_):
            size[n + i] = size[a] + size[b]
        with open(args.prefix + "_tree.csv", "w", newline="", encoding="utf-8") as f:
            wr = csv.writer(f)           # scipy linkage layout: node n+i is merge i of the rows below
            wr.writerow(["child_1", "child_2", "distance", "size"])
            for i, (a, b) in enumerate(model.children_):
                wr.writerow([int(a), int(b), f"{model.distances_[i]:.8f}", int(size[n + i])])
        with open(args.prefix + "_leaves.csv", "w", newline="", encoding="utf-8") as f:
            wr = csv.writer(f)
            wr.writerow(["leaf", "lemma"])
            wr.writerows(enumerate(words))
        print(f"wrote {args.prefix}_tree.csv ({n - 1} merges) and {args.prefix}_leaves.csv")
        return
    if args.distance_threshold is not None:
        labels = AgglomerativeClustering(n_clusters=None, distance_threshold=args.distance_threshold, **kw).fit_predict(emb)
    else:
        labels = AgglomerativeClustering(n_clusters=args.clusters, **kw).fit_predict(emb)
    print(f"{len(set(labels))} clusters")

    with open(args.prefix + "_clusters.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["lemma", "cluster", "n_variants", "n_decades", "first_decade", "last_decade", "total_frequency"])
        for w, c in zip(words, labels):
            s = stats[w]
            wr.writerow([w, int(c), len(s["variants"]), len(s["decades"]), min(s["decades"]), max(s["decades"]),
                         f"{s['f']:.6e}"])

    with open(args.prefix + "_cluster_summary.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["cluster", "size", "closest_to_centre"])
        for c in sorted(set(labels)):
            idx = np.where(labels == c)[0]
            centre = emb[idx].mean(0)
            order = idx[np.argsort(-(emb[idx] @ centre))[:10]]
            wr.writerow([int(c), len(idx), "; ".join(words[i] for i in order)])
    print(f"wrote {args.prefix}_clusters.csv and {args.prefix}_cluster_summary.csv")


if __name__ == "__main__":
    main()
