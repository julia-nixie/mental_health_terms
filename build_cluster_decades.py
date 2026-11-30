#!/usr/bin/env python3
"""Distribution of the collocates over the kept clusters, per decade.

Every collocate in autism_collocates.csv is lemmatized (build_collocates_json.lemma) and assigned the
cluster its lemma has in autism_collocate_clusters_filtered.csv; lemmas without a kept cluster
(function words, numbers, ...) are left out. Phrases that are in several of the any / noun / adjective
lists of the same position (e.g. "children with autism" in "*_NOUN with V" and in "* with V") are
counted once, with the larger frequency. A cluster's mass in a decade is the summed frequency of its
collocates, per year (the 2010-22 decade has 13 years, the others 10). The share of a cluster is its mass
divided by the total mass of all kept clusters in that decade.

Outputs:
    autism_cluster_by_decade.csv   group, decade, cluster, label, mass_per_year, share
                                   (group = "All terms" or one term of autism_terms.csv)
    docs/autism/clusters.json      the same for the clusters page, with each cell's top lemmas

Usage: python3 build_cluster_decades.py
"""
import csv
import json
from pathlib import Path

from build_collocates_json import lemma

HERE = Path(__file__).resolve().parent
ALL = "All terms"
TOP = 5                                      # lemmas kept per cell for the tooltip


def years(decade):
    return 13 if decade == 2010 else 10


def main():
    cluster_of = {}
    with open(HERE / "autism_collocate_clusters_filtered.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            cluster_of[r["lemma"]] = int(r["cluster"])
    labels = {}
    with open(HERE / "autism_collocate_cluster_summary_filtered.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            words = r["closest_to_centre"].split("; ")
            labels[int(r["cluster"])] = {"size": int(r["size"]), "words": words}

    # deduplicate phrases that several kind-lists contain
    best = {}
    with open(HERE / "autism_collocates.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            kind = r["pattern"].rsplit("_", 1)[1]
            position = r["pattern"].rsplit("_", 1)[0]
            key = (r["term"], r["variant"], int(r["decade"]), position, r["collocate"])
            fr = float(r["frequency"])
            if key not in best or fr > best[key][0]:
                best[key] = (fr, lemma(r["collocate"], kind))

    mass = {}                                # (group, decade, cluster) -> {lemma: mass}
    terms, decades = [], set()
    for (term, _, d, _, _), (fr, lem) in best.items():
        c = cluster_of.get(lem)
        decades.add(d)
        if term not in terms:
            terms.append(term)
        if c is None:
            continue
        for g in (ALL, term):
            cell = mass.setdefault((g, d, c), {})
            cell[lem] = cell.get(lem, 0.0) + fr / years(d)
    decades = sorted(decades)
    groups = [ALL] + [t for t in sorted(terms)]

    # fixed row order: by centre of mass (decade) of the "All terms" shares, earliest first
    tot_all = {d: sum(sum(v.values()) for (g, dd, c), v in mass.items() if g == ALL and dd == d) for d in decades}
    centre = {}
    for c in labels:
        w = [(d, sum(mass.get((ALL, d, c), {}).values()) / tot_all[d]) for d in decades if tot_all[d]]
        s = sum(x for _, x in w)
        centre[c] = sum((d + (4.5 if d < 2010 else 6)) * x for d, x in w) / s if s else 9999
    order = sorted(labels, key=lambda c: centre[c])

    rows, out_groups = [], []
    for g in groups:
        total = [sum(sum(mass.get((g, d, c), {}).values()) for c in labels) for d in decades]
        cells = {}
        for c in order:
            m = [sum(mass.get((g, d, c), {}).values()) for d in decades]
            top = {}
            for i, d in enumerate(decades):
                lems = mass.get((g, d, c))
                if lems:
                    top[str(d)] = [[w, round(x / total[i], 6)] for w, x in
                                   sorted(lems.items(), key=lambda x: -x[1])[:TOP]]
            cells[str(c)] = {"mass": [float(f"{x:.7g}") for x in m], "top": top}
            for i, d in enumerate(decades):
                if m[i]:
                    rows.append([g, d, c, ", ".join(labels[c]["words"][:3]), f"{m[i]:.6e}",
                                 f"{m[i] / total[i]:.6f}"])
        out_groups.append({"name": g, "total": [float(f"{x:.7g}") for x in total], "cells": cells})

    with open(HERE / "autism_cluster_by_decade.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["group", "decade", "cluster", "label", "mass_per_year", "share"])
        wr.writerows(rows)
    out = {"decades": decades,
           "clusters": [{"id": c, "size": labels[c]["size"], "words": labels[c]["words"]} for c in order],
           "groups": out_groups}
    p = HERE / "docs" / "autism" / "clusters.json"
    p.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"{len(rows)} rows; {len(groups)} groups, {len(order)} clusters, {len(decades)} decades; {p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
