#!/usr/bin/env python3
"""Copy autism_collocate_clusters.csv without the clusters that carry no meaning of their own.

The cluster numbers are those of the cut at Ward distance 2 (python3 cluster_collocates.py
--distance-threshold 2); the original file is left untouched. Writes
autism_collocate_clusters_filtered.csv (same columns) and
autism_collocate_cluster_summary_filtered.csv (the summary rows of the kept clusters).
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent

REMOVE = {
    0: "numbers",
    21: "years",
    25: "list numbering and letters (3., c., d.)",
    39: "function words and word fragments (on, and, of, ion, ment)",
    15: "word fragments and function words (owe, ry, vere, von, be)",
    5: "word fragments and function words (portion, de, der, tional)",
    7: "function words and word fragments (in, into, cent, par, ly)",
    4: "pronouns (her, whose, he, him, his, she)",
    12: "function verbs and nouns (for, formation, method, act, do, use)",
    34: "function verbs and prepositions (keeping, through, provide, shall, want, set)",
    17: "qualifying adverbs and adjectives (special, general, especially, often)",
    3: "time and position words (around, period, come, during, before, next)",
    6: "quantity and level words (up, rank, increase, rise, high, value)",
    14: "abstract classification words (concept, category, type, class)",
    19: "abstract relation words (against, condition, cause, outcome, case)",
    26: "perception and appearance words (see, visible, appear, manifest)",
    32: "abstract qualifiers (pure, affect, actual, true, justice)",
}


def main():
    with open(HERE / "autism_collocate_clusters.csv", newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames
        rows = list(rd)
    kept = [r for r in rows if int(r["cluster"]) not in REMOVE]
    with open(HERE / "autism_collocate_clusters_filtered.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=fields)
        wr.writeheader()
        wr.writerows(kept)
    with open(HERE / "autism_collocate_cluster_summary.csv", newline="", encoding="utf-8") as f:
        summ = [r for r in csv.DictReader(f) if int(r["cluster"]) not in REMOVE]
    with open(HERE / "autism_collocate_cluster_summary_filtered.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=["cluster", "size", "closest_to_centre"])
        wr.writeheader()
        wr.writerows(summ)
    sizes = {c: sum(1 for r in rows if int(r["cluster"]) == c) for c in REMOVE}
    for c, why in sorted(REMOVE.items()):
        print(f"removed cluster {c:>2} ({sizes[c]:>3} words): {why}")
    print(f"{len(rows)} words in {len({r['cluster'] for r in rows})} clusters -> "
          f"{len(kept)} words in {len(summ)} clusters")


if __name__ == "__main__":
    main()
