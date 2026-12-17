# Reddit terms by month: per million rows, regression weighted by monthly counts, trend test.
# Needs merged_counts.csv (month, type, total_rows, matched_rows, one column per term; rows with type "total").
# Paste into a notebook cell, or run: python3 reddit_monthly_trends.py
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

SMOOTH = 3          # months, centred window for the plotted line (1 = none); counts and rows are pooled
TERMS = None        # None = all terms, or a list such as ["autism", "asperger", "idiot"]
NCOLS = 5           # panels per row
SHARE_Y = False     # True: same y-axis in every panel
YZERO = False       # True: y-axis starts at 0
MIN_MONTHS = 12     # no regression with fewer months that have a hit
HAC_LAGS = 12       # months of autocorrelation allowed for in the p-values
ALPHA = 0.05        # solid line if significant, dashed if not
SIG_ON = "p_fdr"    # "p_fdr" (adjusted across all terms) or "p" (unadjusted)
OUT = "reddit_monthly_trends.jpg"   # the figure is saved here ("" = do not save)
DPI = 150

rd = pd.read_csv("merged_counts.csv")
rd = rd[rd["type"] == "total"].copy()
rd["month"] = pd.to_datetime(rd["month"])
rd = rd.set_index("month").sort_index()
terms = TERMS or [c for c in rd.columns if c not in ("type", "total_rows", "matched_rows")]

full = pd.date_range(rd.index.min(), rd.index.max(), freq="MS")   # a missing month stays a gap
rd = rd.reindex(full)
present = rd["total_rows"].notna()
t_years = rd.index.year + (rd.index.month - 1) / 12

counts_s = rd[terms].rolling(SMOOTH, center=True, min_periods=1).sum()
rows_s = rd["total_rows"].rolling(SMOOTH, center=True, min_periods=1).sum()
smooth_rate = counts_s.div(rows_s, axis=0) * 1e6                  # plotted line
smooth_rate[~present] = np.nan
raw_rate = rd[terms].div(rd["total_rows"], axis=0) * 1e6          # what the regression uses

# --- weighted regression of the monthly rate on time, weights = monthly counts
rows_out, fits, first_month = [], {}, {}
for term in terms:
    hits = rd[term].fillna(0) > 0
    first = hits.idxmax() if hits.any() else None
    first_month[term] = first
    if first is None:
        continue
    d = pd.DataFrame({"y": raw_rate[term], "w": rd[term], "t": t_years}).loc[first:].dropna()
    d = d[d["w"] > 0]
    out = {"term": term, "first_month": first.strftime("%Y-%m"), "months_with_hits": len(d),
           "total_count": int(rd[term].sum()), "slope_per_year": np.nan, "p": np.nan}
    if len(d) >= MIN_MONTHS:
        fit = sm.WLS(d["y"], sm.add_constant(d["t"]), weights=d["w"]).fit(
            cov_type="HAC", cov_kwds={"maxlags": HAC_LAGS})
        out.update(slope_per_year=fit.params["t"], p=fit.pvalues["t"])
        fits[term] = fit
    rows_out.append(out)
trends = pd.DataFrame(rows_out)
ok = trends["p"].notna()
trends["p_fdr"] = np.nan
trends.loc[ok, "p_fdr"] = multipletests(trends.loc[ok, "p"], method="fdr_bh")[1]   # across all terms tested
trends["direction"] = np.where(~ok, "", np.where(trends["slope_per_year"] > 0, "up", "down"))

significant = dict(zip(trends["term"], trends[SIG_ON] < ALPHA))
q = dict(zip(trends["term"], trends["p_fdr"]))

# --- plot
def fmt_p(p):
    return "p<0.001" if p < 0.001 else f"p={p:.3f}"

nrows = -(-len(terms) // NCOLS)
fig, axs = plt.subplots(nrows, NCOLS, figsize=(3.4 * NCOLS, 2.7 * nrows), sharey=SHARE_Y, squeeze=False)
for ax, term in zip(axs.flat, terms):
    first = first_month[term]
    if first is None:
        ax.set_title(term.replace("_", " ") + " (no hits)", fontsize=9)
        continue
    ax.plot(smooth_rate.loc[first:, term], lw=1.3)                 # starts at the first actual hit
    if term in fits:
        f = fits[term]
        x = rd.index[rd.index >= first]
        tt = t_years[rd.index >= first]
        ax.plot(x, f.params["const"] + f.params["t"] * tt, color="C3", lw=1.5,
                ls="-" if significant[term] else "--")
        ax.text(0.02, 0.97, f"{f.params['t']:+.3g}/yr, {fmt_p(f.pvalues['t'])}, q{fmt_p(q[term])[1:]}",
                transform=ax.transAxes, va="top", fontsize=7.5, color="C3")
    ax.set_title(term.replace("_", " "), fontsize=9)
    if YZERO:
        ax.set_ylim(bottom=0)
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(maxticks=5))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.tick_params(labelsize=7)
for ax in axs.flat[len(terms):]:
    ax.axis("off")
fig.supylabel("per million rows" + (f", {SMOOTH}-month window" if SMOOTH > 1 else "")
              + f"; regression weighted by monthly counts, solid = significant ({SIG_ON} < {ALPHA})")
fig.tight_layout()
if OUT:
    fig.savefig(OUT, dpi=DPI)
plt.show()

try:
    display(trends.round(4))                     # in a notebook
except NameError:
    print(trends.round(4).to_string())           # as a script
