"""Two additional figures for the paper, from the same out-of-fold predictions.

Reuses the exact headline configuration in run_full_analysis.py — perceptual
deduplication, site-grouped folds, colour features — so anything drawn here is
the same model the headline AUROC describes, not a refit.

    python3 scripts/make_extra_figures.py

Writes results/fig9_operating_point.png and results/fig10_pred_vs_actual.png.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from pallor_hb.dataset import WHO_ANEMIA_HB_THRESHOLD, load_cp_anemic
from pallor_hb.experiment import (FEATURE_SETS, classifier_oof_scores,
                                  out_of_fold_predictions)
from pallor_hb import plots

HEADLINE_FEATURES = "colour"
HEADLINE_SPLIT = "dedup_site"


def operating_point_figure(y_true, score, path):
    """Sensitivity and specificity against every achievable decision threshold.

    Plots sensitivity and specificity against every achievable decision threshold,, and marks the two operating points quoted in the
    text — the WHO cutoff, and the threshold tuned to 90 % sensitivity.
    """
    plt = plots._style()
    order = np.argsort(score)
    thresholds = np.unique(score[order])

    sens, spec = [], []
    for t in thresholds:
        pred = score >= t
        tp = np.sum(pred & y_true)
        fn = np.sum(~pred & y_true)
        tn = np.sum(~pred & ~y_true)
        fp = np.sum(pred & ~y_true)
        sens.append(tp / (tp + fn) if (tp + fn) else np.nan)
        spec.append(tn / (tn + fp) if (tn + fp) else np.nan)
    sens, spec = np.asarray(sens), np.asarray(spec)

    fig, ax = plt.subplots(figsize=(7.0, 4.2))
    ax.plot(thresholds, sens, color=plots.BLUE, lw=2.0, label="Sensitivity")
    ax.plot(thresholds, spec, color=plots.VERMILLION, lw=2.0, label="Specificity")

    # the operating point actually used in the paper: score >= 0 is the WHO cutoff
    # because score is the negated Hb prediction relative to the threshold
    idx_who = int(np.argmin(np.abs(thresholds)))
    ax.axvline(thresholds[idx_who], color="0.45", ls="--", lw=1.0)
    ax.annotate(f"WHO cutoff\nsens {sens[idx_who]:.2f} / spec {spec[idx_who]:.2f}",
                xy=(thresholds[idx_who], 0.12), xytext=(6, 0),
                textcoords="offset points", fontsize=8, color="0.30")

    # the 90 %-sensitivity point quoted in the text
    ok = np.where(sens >= 0.90)[0]
    if len(ok):
        i90 = ok[-1]
        ax.plot([thresholds[i90]], [spec[i90]], "o", color=plots.VERMILLION, ms=7,
                zorder=5)
        ax.annotate(f"at 90 % sensitivity,\nspecificity is only {spec[i90]:.2f}",
                    xy=(thresholds[i90], spec[i90]),
                    xytext=(-118, -46), textcoords="offset points",
                    fontsize=8.5, color=plots.VERMILLION, zorder=6,
                    arrowprops=dict(arrowstyle="->", color=plots.VERMILLION, lw=1.0))

    ax.set_xlabel("Decision threshold on the screening score")
    ax.set_ylabel("Rate")
    ax.set_ylim(0, 1.02)
    ax.legend(frameon=False, loc="center right", fontsize=9)
    plots._titles(ax, "What a screening programme actually trades",
                  "Raising sensitivity costs specificity far faster than AUROC suggests")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return sens, spec


def pred_vs_actual_figure(y_true, y_pred, path):
    """Predicted against measured haemoglobin, with the identity line.

    Bland-Altman shows the same shrinkage as a bias term; this shows it
    directly. Points collapsing toward the horizontal is the model regressing
    to the population mean, which is what makes it unusable as a meter.
    """
    plt = plots._style()
    fig, ax = plt.subplots(figsize=(5.6, 5.2))

    anemic = y_true < WHO_ANEMIA_HB_THRESHOLD
    ax.scatter(y_true[~anemic], y_pred[~anemic], s=16, alpha=0.55,
               color=plots.BLUE, edgecolor="none", label="Not anaemic")
    ax.scatter(y_true[anemic], y_pred[anemic], s=16, alpha=0.55,
               color=plots.VERMILLION, edgecolor="none", label="Anaemic")

    lo = float(min(y_true.min(), y_pred.min())) - 0.4
    hi = float(max(y_true.max(), y_pred.max())) + 0.4
    ax.plot([lo, hi], [lo, hi], color="0.35", ls="--", lw=1.0, label="Perfect agreement")

    slope, intercept = np.polyfit(y_true, y_pred, 1)
    xs = np.array([lo, hi])
    ax.plot(xs, slope * xs + intercept, color=plots.GREEN, lw=1.8,
            label=f"Fit (slope {slope:.2f})")

    ax.axvline(WHO_ANEMIA_HB_THRESHOLD, color="0.75", lw=0.8)
    ax.axhline(WHO_ANEMIA_HB_THRESHOLD, color="0.75", lw=0.8)
    ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("Laboratory haemoglobin (g/dL)")
    ax.set_ylabel("Predicted haemoglobin (g/dL)")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    plots._titles(ax, "The model shrinks toward the population mean",
                  "A fitted slope well below 1 is why this is a screen, not a meter")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return slope


def decision_curve_figure(y_true, prob, path):
    """Net benefit against threshold probability (Vickers & Elkin, 2006).

    Compares the model against the two clinical defaults, referring every child and
    referring none.

        NB(p_t) = TP/N - (FP/N) * p_t/(1 - p_t)

    p_t is the probability at which a clinician would consider referral
    worthwhile; the odds term is how many false referrals one missed case is
    worth. A model is useful only where its curve sits above BOTH comparators.
    """
    plt = plots._style()
    pts = np.linspace(0.01, 0.75, 300)
    n = len(y_true)
    prev = y_true.mean()

    nb_model, nb_all = [], []
    for pt in pts:
        pred = prob >= pt
        tp = np.sum(pred & y_true)
        fp = np.sum(pred & ~y_true)
        w = pt / (1.0 - pt)
        nb_model.append(tp / n - (fp / n) * w)
        nb_all.append(prev - (1.0 - prev) * w)
    nb_model, nb_all = np.asarray(nb_model), np.asarray(nb_all)

    fig, ax = plt.subplots(figsize=(7.0, 4.3))
    ax.plot(pts, nb_model, color=plots.BLUE, lw=2.2, label="Colour model", zorder=4)
    ax.plot(pts, nb_all, color=plots.VERMILLION, lw=1.6, ls="--", label="Refer every child")
    ax.axhline(0.0, color="0.45", lw=1.2, ls=":", label="Refer none")

    # The region that matters is the CONTIGUOUS run in which the model beats both
    # comparators, taken from the right-hand end. Reporting min-to-max of a
    # non-contiguous mask would claim benefit at low p_t where "refer everyone"
    # is in fact the better strategy.
    better = nb_model > np.maximum(nb_all, 0.0)
    cross = None
    for i in range(len(pts) - 1, 0, -1):
        if not better[i - 1] and better[i]:
            cross = pts[i]
            break
    if cross is not None:
        ax.axvspan(cross, pts[-1], color=plots.BLUE, alpha=0.08, zorder=0)
        ax.axvline(cross, color=plots.BLUE, lw=1.0, ls=":")
        ax.annotate(f"below $p_t \\approx {cross:.2f}$,\nrefer everyone",
                    xy=(cross, 0.0), xytext=(-6, 26),
                    textcoords="offset points", ha="right", va="bottom",
                    fontsize=8.5, color="0.30")
        ax.annotate("model adds net benefit here",
                    xy=((cross + pts[-1]) / 2, ax.get_ylim()[1] * 0.72),
                    ha="center", fontsize=8.5, color=plots.BLUE)

    ax.set_xlabel("Threshold probability $p_t$")
    ax.set_ylabel("Net benefit")
    ax.set_xlim(0, 0.75)
    ax.set_ylim(min(-0.05, nb_model.min()), max(nb_model.max(), prev) * 1.15)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    plots._titles(ax, "Is acting on the model better than the alternatives?",
                  "Net benefit versus referring everyone or no one")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return pts, nb_model, nb_all


def feature_correlation_figure(X, names, path):
    """Pairwise correlation between the twelve colour features.

    The importance section argues that a low permutation score means "redundant
    given the others" rather than "uninformative". This figure shows the correlation structure that claim depends on.
    """
    plt = plots._style()
    C = np.corrcoef(np.asarray(X, dtype=float).T)
    k = len(names)

    fig, ax = plt.subplots(figsize=(6.6, 5.6))
    im = ax.imshow(C, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(k)); ax.set_yticks(range(k))
    ax.set_xticklabels(names, rotation=55, ha="right", fontsize=7.5)
    ax.set_yticklabels(names, fontsize=7.5)
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)

    for i in range(k):
        for j in range(k):
            if abs(C[i, j]) >= 0.75 and i != j:
                ax.text(j, i, f"{C[i, j]:.2f}", ha="center", va="center",
                        fontsize=6.0, color="white" if abs(C[i, j]) > 0.88 else "0.15")

    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cb.set_label("Pearson correlation", fontsize=8.5)
    cb.outline.set_visible(False)
    plots._titles(ax, "The colour features are highly collinear",
                  "Values shown where |r| >= 0.75; importance is shared, not absent")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)

    off = C[~np.eye(k, dtype=bool)]
    return float(np.abs(off).mean()), float(np.abs(off).max())


def main() -> int:
    root = pathlib.Path("data/cp-anemic")
    out = pathlib.Path("results"); out.mkdir(exist_ok=True)

    ds = load_cp_anemic(root, dedup="perceptual", verbose=False)
    oof = out_of_fold_predictions(ds, FEATURE_SETS[HEADLINE_FEATURES], HEADLINE_SPLIT)

    y_true = np.asarray(ds.y, dtype=float)
    y_pred = np.asarray(oof, dtype=float)
    anemic = np.asarray(ds.anemic, dtype=bool)
    score = -y_pred + WHO_ANEMIA_HB_THRESHOLD   # higher score = more likely anaemic

    print(f"n = {len(y_true)}  prevalence = {anemic.mean():.3f}")

    sens, spec = operating_point_figure(anemic, score, out / "fig9_operating_point.png")
    slope = pred_vs_actual_figure(y_true, y_pred, out / "fig10_pred_vs_actual.png")

    names = list(FEATURE_SETS[HEADLINE_FEATURES])
    pretty = [n.replace("_", " ") for n in names]
    mean_r, max_r = feature_correlation_figure(ds.X[names].values if hasattr(ds.X, "columns")
                                               else ds.X, pretty,
                                               out / "fig12_feature_correlation.png")
    print(f"feature collinearity: mean |r| = {mean_r:.2f}, max |r| = {max_r:.2f}")

    prob = np.asarray(classifier_oof_scores(ds, HEADLINE_FEATURES, HEADLINE_SPLIT), dtype=float)
    pts, nb_m, nb_a = decision_curve_figure(anemic, prob, out / "fig11_decision_curve.png")
    better = nb_m > np.maximum(nb_a, 0.0)
    cross = next((pts[i] for i in range(len(pts) - 1, 0, -1)
                  if not better[i - 1] and better[i]), None)
    print(f"DCA: model beats both comparators above p_t = {cross:.3f}"
          if cross is not None else "DCA: model never beats both comparators")

    at_who = score >= 0
    tp = np.sum(at_who & anemic); fn = np.sum(~at_who & anemic)
    tn = np.sum(~at_who & ~anemic); fp = np.sum(at_who & ~anemic)
    print(f"WHO cutoff: sensitivity {tp/(tp+fn):.3f}  specificity {tn/(tn+fp):.3f}")
    print(f"pred-vs-actual fitted slope: {slope:.3f}")
    shifted_duplicate_figure(root, out / "fig13_shifted_pair.png")
    dedup_venn_figure(out, out / "fig14_dedup_sets.png")

    print("wrote fig9, fig10, fig11, fig12, fig13, fig14")
    return 0



def shifted_duplicate_figure(root, out_path):
    """fig13: a shifted/re-cropped duplicate pair, and their aligned residual.

    Panels: the two source images, and the per-pixel absolute residual inside the
    joint mask after the best integer shift. The pair carries two filenames, two
    site labels and two Hb values.
    """
    import numpy as np
    from PIL import Image
    import matplotlib.pyplot as plt

    paths = {p.name: p for p in root.rglob("Image_*.png")}
    a_name, b_name = "Image_143.png", "Image_165.png"

    def load(name):
        arr = np.asarray(Image.open(paths[name]).convert("RGBA"), dtype=float)
        return arr[..., :3], arr[..., 3] >= 128

    A, ma = load(a_name)
    B, mb = load(b_name)

    # best integer shift over the joint mask (the pass-3 criterion)
    best = (np.inf, 0, 0)
    for dy in range(-30, 31):
        for dx in range(-30, 31):
            ay0, by0 = max(0, dy), max(0, -dy)
            ax0, bx0 = max(0, dx), max(0, -dx)
            h = min(A.shape[0] - ay0, B.shape[0] - by0)
            w = min(A.shape[1] - ax0, B.shape[1] - bx0)
            if h < 20 or w < 20:
                continue
            mm = ma[ay0:ay0 + h, ax0:ax0 + w] & mb[by0:by0 + h, bx0:bx0 + w]
            if mm.sum() < 0.6 * min(ma.sum(), mb.sum()):
                continue
            d = np.abs(A[ay0:ay0 + h, ax0:ax0 + w][mm] - B[by0:by0 + h, bx0:bx0 + w][mm]).mean()
            if d < best[0]:
                best = (d, dy, dx)
    diff, dy, dx = best

    ay0, by0 = max(0, dy), max(0, -dy)
    ax0, bx0 = max(0, dx), max(0, -dx)
    h = min(A.shape[0] - ay0, B.shape[0] - by0)
    w = min(A.shape[1] - ax0, B.shape[1] - bx0)
    mm = ma[ay0:ay0 + h, ax0:ax0 + w] & mb[by0:by0 + h, bx0:bx0 + w]
    resid = np.abs(A[ay0:ay0 + h, ax0:ax0 + w] - B[by0:by0 + h, bx0:bx0 + w]).mean(axis=2)
    resid[~mm] = np.nan
    exact = float((resid[mm] == 0).mean())

    def show(ax, rgb, mask, title, sub):
        img = np.where(mask[..., None], rgb, 255.0).astype("uint8")
        ax.imshow(img)
        ax.set_title(title, fontsize=10, pad=3)
        ax.set_xlabel(sub, fontsize=8.5, color="#5F6A72", labelpad=4)
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color("#C7CDD3")

    fig, axes = plt.subplots(1, 3, figsize=(11.4, 3.0))
    show(axes[0], A, ma, a_name.replace("_", r"\_") if False else a_name,
         "Ahmadiyya Muslim Hosp.  ·  Hb 12.5 g/dL")
    show(axes[1], B, mb, b_name,
         "Nkawie-Toase Gov. Hosp.  ·  Hb 12.8 g/dL")

    im = axes[2].imshow(resid, cmap="magma", vmin=0, vmax=12)
    axes[2].set_title(f"residual after {abs(dy)}-px shift", fontsize=10, pad=3)
    axes[2].set_xlabel(f"mean |difference| = {diff:.2f} of 255  ·  {exact:.0%} of pixels exact",
                       fontsize=8.5, color="#5F6A72", labelpad=4)
    axes[2].set_xticks([]); axes[2].set_yticks([])
    for sp in axes[2].spines.values():
        sp.set_color("#C7CDD3")
    cb = fig.colorbar(im, ax=axes[2], fraction=0.035, pad=0.02)
    cb.ax.tick_params(labelsize=7.5)

    fig.suptitle("One photograph, two identifiers, two hospitals, two haemoglobin values",
                 fontsize=11.5, y=1.01)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"  shifted-duplicate pair: shift {dy},{dx}  mean|diff| {diff:.3f}  exact {exact:.1%}")


def dedup_venn_figure(results_dir, out_path):
    """fig14: what each deduplication pass removes, and what the repeats do to a split.

    Left is a funnel, not a Venn: the passes are nested, each one a refinement of
    the last, so the honest picture is how much each removes. Right is a true
    two-set Venn over the repeat groups the alignment pass merges; circle areas
    and their intersection are solved to be proportional to the counts.
    """
    import csv
    import json
    import math
    import pathlib

    from matplotlib.patches import Circle, FancyArrow, Rectangle

    from pallor_hb.plots import _style, INK, GREY, BLUE, VERMILLION, GREEN
    plt = _style()

    MUTED = "#5F6A72"
    results_dir = pathlib.Path(results_dir)
    ds = json.loads((results_dir / "cp_anemic_summary.json").read_text())["dataset"]

    n0 = ds["metadata_rows"]
    n1, n2, n3 = ds["distinct_by_sha"], ds["distinct_thumbnail"], ds["distinct_perceptual"]

    steps = [
        (n0, "image files as distributed", GREY, None, None),
        (n1, "remain", BLUE,
         f"−{n0 - n1}", "exact copies — the same file saved twice"),
        (n2, "remain", BLUE,
         f"−{n1 - n2}", "re-saved copies — the same picture, compressed again"),
        (n3, "distinct photographs", GREEN,
         f"−{n2 - n3}", "shifted copies — the same photo, nudged a few pixels"),
    ]

    # ---- repeat groups the alignment pass merges, from the verified pair list ----
    rows = list(csv.DictReader(open(results_dir / "pass3_pairs.csv")))
    merged = [r for r in rows if float(r["aligned_diff"]) < 3.0]
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    sites, hbs = {}, {}
    for r in merged:
        union(r["group_a"], r["group_b"])
        for s in ("a", "b"):
            g = r[f"group_{s}"]
            sites.setdefault(g, set()).add(r[f"site_{s}"])
            hbs.setdefault(g, set()).add(float(r[f"hb_{s}"]))
    cs, ch = {}, {}
    for g in sites:
        c = find(g)
        cs.setdefault(c, set()).update(sites[g])
        ch.setdefault(c, set()).update(hbs[g])
    cross = {c for c in cs if len(cs[c]) > 1}
    conflict = {c for c in ch if len(ch[c]) > 1}
    n_total, n_cross, n_conf = len(cs), len(cross), len(conflict)
    n_both = len(cross & conflict)
    n_cross_only, n_conf_only = n_cross - n_both, n_conf - n_both
    n_neither = n_total - len(cross | conflict)

    fig = plt.figure(figsize=(12.2, 5.3))
    axL = fig.add_axes([0.045, 0.10, 0.44, 0.74])
    axR = fig.add_axes([0.565, 0.10, 0.40, 0.74])

    # ------------------------------------------------------- left panel: funnel
    BAR_H, GAP = 0.52, 1.0
    COL_NUM, COL_TXT = n0 * 1.17, n0 * 1.20   # fixed label columns, no collisions
    for i, (n, kept_label, colour, removed, why) in enumerate(steps):
        y = -i * GAP
        axL.add_patch(Rectangle((0, y - BAR_H / 2), n0, BAR_H, facecolor="#F0F2F4",
                                edgecolor="none", zorder=1))
        axL.add_patch(Rectangle((0, y - BAR_H / 2), n, BAR_H, facecolor=colour,
                                alpha=0.80 if colour is not GREEN else 0.92,
                                edgecolor="none", zorder=2))
        axL.text(COL_NUM, y, f"{n}", fontsize=13, fontweight="bold", color=INK,
                 va="center", ha="right", zorder=5)
        axL.text(COL_TXT, y, kept_label, fontsize=9.4, color=MUTED,
                 va="center", ha="left", zorder=5)
        if removed is not None:
            ymid = y + GAP / 2
            axL.add_patch(FancyArrow(n0 * 0.030, ymid + 0.20, 0, -0.30,
                                     width=0.5, head_width=12, head_length=0.12,
                                     length_includes_head=True,
                                     facecolor=VERMILLION, edgecolor="none", zorder=6))
            axL.text(n0 * 0.175, ymid + 0.045, removed, fontsize=11,
                     fontweight="bold", color=VERMILLION, va="center", ha="right", zorder=6)
            axL.text(n0 * 0.195, ymid + 0.045, why, fontsize=9.0,
                     color=MUTED, va="center", ha="left", zorder=6)

    axL.set_xlim(-12, n0 * 1.80)
    axL.set_ylim(-3 * GAP - 0.85, 0.60)
    axL.axis("off")
    axL.text(0, 0.52, f"Every pass removes repeats. Bar length is the number of files left.",
             fontsize=9.0, color=MUTED, ha="left", va="bottom")
    axL.text(0, -3 * GAP - 0.80,
             f"{n0 - n3} of the {n0} files ({(n0 - n3) / n0:.0%}) are repeats of a photograph "
             f"already in the set.",
             fontsize=9.2, color=INK, ha="left", va="bottom")

    # --------------------------------------------------------- right panel: Venn
    def lens(r1, r2, d):
        if d >= r1 + r2:
            return 0.0
        if d <= abs(r1 - r2):
            return math.pi * min(r1, r2) ** 2
        a = r1 ** 2 * math.acos((d * d + r1 * r1 - r2 * r2) / (2 * d * r1))
        b = r2 ** 2 * math.acos((d * d + r2 * r2 - r1 * r1) / (2 * d * r2))
        c = 0.5 * math.sqrt((-d + r1 + r2) * (d + r1 - r2) *
                            (d - r1 + r2) * (d + r1 + r2))
        return a + b - c

    r1, r2 = math.sqrt(n_cross / math.pi), math.sqrt(n_conf / math.pi)
    lo, hi = abs(r1 - r2) + 1e-9, r1 + r2
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if lens(r1, r2, mid) > n_both else (lo, mid)
    d = 0.5 * (lo + hi)
    cx1, cx2 = -d / 2, d / 2

    axR.add_patch(Circle((cx1, 0), r1, facecolor=BLUE, alpha=0.30, edgecolor=BLUE, lw=1.7))
    axR.add_patch(Circle((cx2, 0), r2, facecolor=VERMILLION, alpha=0.30,
                         edgecolor=VERMILLION, lw=1.7))

    top = max(r1, r2)
    axR.text(cx1 - r1 * 0.62, top + 0.26, "found under\nmore than one hospital",
             fontsize=9.6, color=BLUE, ha="center", va="bottom", linespacing=1.35)
    axR.text(cx2 + r2 * 0.62, top + 0.26, "carrying more than one\nhaemoglobin value",
             fontsize=9.6, color=VERMILLION, ha="center", va="bottom", linespacing=1.35)

    axR.text(0, 0.30, f"{n_both}", fontsize=22, fontweight="bold", color=INK,
             ha="center", va="center")
    axR.text(0, -0.42, "both", fontsize=9.6, color=INK, ha="center", va="center")

    # the two crescents are too thin for text: label them outside with leaders
    for count, gloss, xtip, xlab, colour in (
        (n_cross_only, "two hospitals,\none Hb value", cx1 - r1 + 0.22, cx1 - r1 - 1.45, BLUE),
        (n_conf_only, "one hospital,\ntwo Hb values", cx2 + r2 - 0.16, cx2 + r2 + 1.45, VERMILLION),
    ):
        axR.plot([xtip, xlab + (0.42 if xlab < 0 else -0.42)], [0, -0.05],
                 color=GREY, lw=0.8, zorder=9)
        axR.text(xlab, 0.16, f"{count}", fontsize=13, fontweight="bold", color=colour,
                 ha="center", va="center", zorder=10)
        axR.text(xlab, -0.52, gloss, fontsize=8.6, color=MUTED, ha="center",
                 va="center", linespacing=1.35, zorder=10)

    axR.plot([cx1 - r1 * 0.30], [-top - 0.62], marker="o", ms=6, color="#C7CDD3", zorder=9)
    axR.plot([cx1 - r1 * 0.30 + 0.30], [-top - 0.62], marker="o", ms=6,
             color="#C7CDD3", zorder=9)
    axR.text(cx1 - r1 * 0.30 + 0.58, -top - 0.62,
             f"{n_neither} groups sit outside both: one hospital, one Hb value",
             fontsize=8.8, color=MUTED, ha="left", va="center")

    axR.text(0, top + 1.62, f"All {n_total} groups of repeated photographs",
             fontsize=10.6, color=INK, ha="center", va="center", fontweight="semibold")

    span = max(r1, r2) + d / 2
    axR.set_xlim(-span - 2.35, span + 2.35)
    axR.set_ylim(-top - 1.15, top + 1.95)
    axR.set_aspect("equal")
    axR.axis("off")

    for ax, title in ((axL, "How 710 files become 383 photographs"),
                      (axR, "Why splitting the data by hospital does not fix it")):
        fig.text(ax.get_position().x0, 0.955, title,
                 fontsize=12, color=INK, ha="left", va="top", fontweight="semibold")

    counts = dict(n_clusters=n_total, n_cross_site=n_cross, n_conflicting=n_conf,
                  n_both=n_both, n_neither=n_neither)
    (results_dir / "dedup_sets.json").write_text(json.dumps(counts, indent=2) + "\n")

    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"  dedup figure: {n0} files -> {n3} photographs; {n_total} repeat groups, "
          f"{n_cross} cross-site, {n_conf} conflicting, {n_both} both, {n_neither} neither")
    return counts

if __name__ == "__main__":
    raise SystemExit(main())
