#!/usr/bin/env python3
"""Merge a folder of monthly count files into one CSV, and add the submissions + comments sum per month.

Each input file is a CSV like
    month,type,total_rows,matched_rows,autism,autistic,...
    2012-10,submissions,2776156,8476,588,503,...
(one row per file, or several; the file name does not matter, "month" and "type" are read from the columns).

    python3 merge_monthly_counts.py /path/to/folder                 # -> merged_counts.csv
    python3 merge_monthly_counts.py /path/to/folder --out all.csv
    python3 merge_monthly_counts.py /path/to/folder --sum-only      # only the summed rows

Output: one row per month and type, in month order:
    submissions, comments, ...   the counts of that type, exactly as in the files
    total                        the sum of all types of that month (submissions + comments)
Every column except "month" and "type" is a count and is summed (total_rows, matched_rows and each term).
Files may have different term columns: the output has all of them, and a term missing from a file counts as 0.
Folders are searched recursively; standard library only.

Warnings (stderr): a month and type found in more than one file (the rows are summed, so check that it
is not a duplicate file), a month that has some types but not others (its total is then incomplete),
and months missing between the first and the last one.
"""
import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

KEY = ("month", "type")
TOTAL = "total"


def months_between(first, last):
    y, m = map(int, first.split("-"))
    y1, m1 = map(int, last.split("-"))
    while (y, m) <= (y1, m1):
        yield f"{y:04d}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def to_int(value, path, col):
    value = (value or "").strip()
    if value == "":
        return 0
    try:
        return int(value)
    except ValueError:
        try:
            f = float(value)
        except ValueError:
            sys.exit(f"{path}: column {col!r} has {value!r}, which is not a number")
        if f != int(f):
            sys.exit(f"{path}: column {col!r} has {value!r}, which is not a whole number")
        return int(f)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--out", default="merged_counts.csv")
    ap.add_argument("--glob", default="*.csv", help="which files to read (default: *.csv)")
    ap.add_argument("--sum-only", action="store_true", help="write only the summed (total) rows")
    args = ap.parse_args()

    out = Path(args.out).resolve()
    files = sorted(p for p in Path(args.folder).rglob(args.glob) if p.is_file() and p.resolve() != out)
    if not files:
        sys.exit(f"no {args.glob} files in {args.folder}")

    columns = []                                   # count columns, in the order first seen
    data = defaultdict(lambda: defaultdict(int))   # (month, type) -> column -> sum
    sources = defaultdict(list)                    # (month, type) -> files
    for path in files:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            header = [h.strip() for h in (reader.fieldnames or [])]
            missing = [k for k in KEY if k not in header]
            if missing:
                sys.exit(f"{path}: column(s) {missing} not found. The columns are: {header}")
            for c in header:
                if c not in KEY and c not in columns:
                    columns.append(c)
            n = 0
            for row in reader:
                row = {(k or "").strip(): v for k, v in row.items()}
                month, typ = row["month"].strip(), row["type"].strip()
                if not month and not typ and not any((v or "").strip() for v in row.values()):
                    continue                       # blank line
                for c in header:
                    if c not in KEY:
                        data[(month, typ)][c] += to_int(row.get(c), path, c)
                if path not in sources[(month, typ)]:
                    sources[(month, typ)].append(path)
                n += 1
            if n == 0:
                print(f"warning: {path} has no rows", file=sys.stderr)

    # ---- checks
    for (month, typ), paths in sorted(sources.items()):
        if len(paths) > 1:
            print(f"warning: {month} {typ} is in {len(paths)} files, summed: {', '.join(p.name for p in paths)}",
                  file=sys.stderr)
    types = sorted({t for _, t in data})
    by_month = defaultdict(set)
    for m, t in data:
        by_month[m].add(t)
    for m in sorted(by_month):
        if by_month[m] != set(types):
            print(f"warning: {m} has only {sorted(by_month[m])} (all types seen: {types}); its total is incomplete",
                  file=sys.stderr)
    months = sorted(by_month)
    gaps = [m for m in months_between(months[0], months[-1]) if m not in by_month] if months else []
    if gaps:
        print(f"warning: no files for {len(gaps)} month(s) between {months[0]} and {months[-1]}: "
              f"{', '.join(gaps[:12])}{' ...' if len(gaps) > 12 else ''}", file=sys.stderr)

    # ---- write: per month the types, then the total
    rows = []
    for m in months:
        total = defaultdict(int)
        for t in sorted(by_month[m]):
            for c in columns:
                total[c] += data[(m, t)].get(c, 0)
            if not args.sum_only:
                rows.append([m, t] + [data[(m, t)].get(c, 0) for c in columns])
        rows.append([m, TOTAL] + [total[c] for c in columns])
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["month", "type"] + columns)
        w.writerows(rows)
    print(f"{len(files)} files, {len(months)} months ({months[0]} to {months[-1]}), "
          f"types {types}, {len(columns)} count columns -> {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
