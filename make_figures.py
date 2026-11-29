"""make_figures.py -- графіки і кореляційна таблиця за збереженими результатами."""
import os, sys, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from graphs import generate

plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})
COL = {"CN": "#3182bd", "JC": "#e6550d", "AA": "#31a354", "RA": "#9e9ac8", "PA": "#969696"}
MAIN = ["CN", "JC", "AA"]; ALL = ["CN", "JC", "AA", "RA", "PA"]
MODELS = ["ER", "WS", "BA", "SBM"]
MNAME = {"ER": "ER", "WS": "WS (p=0,1)", "BA": "BA", "SBM": "SBM (p_in/p_out=20)"}
MET = {"auc": "ROC-AUC", "ap": "AP", "pk": "Precision@K (K = число справжніх)", "pk100": "Precision@100"}


def load(s):
    return pd.read_csv(f"summary_{s}.csv"), pd.read_csv(f"results_{s}.csv"), pd.read_csv(f"graphs_{s}.csv")


def bars(ax, S, groups, metric, algos, labels=None):
    w = 0.8 / len(algos)
    for i, a in enumerate(algos):
        d = S[S.algorithm == a].set_index("group").reindex(groups)
        ax.bar(np.arange(len(groups)) + (i - (len(algos) - 1) / 2) * w, d[metric + "_mean"], w,
               yerr=d[metric + "_ci95"], color=COL[a], label=a, capsize=2,
               hatch="//" if a in ("RA", "PA") else None, alpha=0.9 if a in MAIN else 0.55)
    ax.set_xticks(range(len(groups))); ax.set_xticklabels(labels or groups)
    ax.axhline(0.5, color="k", lw=0.6, ls="--")
    ax.set_ylabel(MET[metric])


# ---------------------------------------------------------------- рис. 1: розподіл ступенів
def fig_degdist():
    fig, ax = plt.subplots(figsize=(5, 3.8))
    for m, kw in [("ER", {}), ("WS", dict(p=0.1)), ("BA", {}), ("SBM", dict(ratio=20.0))]:
        A = generate(m, 2000, 10000, **kw)
        deg = np.sort(np.diff(A.indptr))
        ccdf = 1 - np.arange(len(deg)) / len(deg)
        ax.loglog(deg, ccdf, ".-", ms=3, label=MNAME[m])
    ax.set_xlabel("ступінь k"); ax.set_ylabel("P(ступінь ≥ k)"); ax.legend(frameon=False, fontsize=8)
    plt.tight_layout(); plt.savefig("fig/fig1_degree_distribution.png"); plt.close()


# ---------------------------------------------------------------- рис. 2-3: серія S1
def fig_s1():
    S, R, G = load("S1")
    for sc, name in [("A", "fig2_S1_random_negatives"), ("B", "fig3_S1_twohop_negatives")]:
        d = S[S.scenario == sc]
        mets = ["auc", "ap", "pk"] + (["pk100"] if sc == "A" else [])
        fig, axs = plt.subplots(2, 2, figsize=(9, 6.2))
        axs = axs.ravel()
        labels = [g if sc == "A" else f"{g}\nn₊≈{int(d[d.group == g].n_pos_mean.iloc[0])}" for g in MODELS]
        for ax, m in zip(axs, mets):
            bars(ax, d, MODELS, m, ALL, labels)
            ax.set_ylim(0, 1.02)
        for ax in axs[len(mets):]:
            ax.axis("off")
        axs[0].legend(ncol=5, fontsize=7, loc="upper center", bbox_to_anchor=(1.1, 1.17), frameon=False)
        plt.tight_layout(); plt.savefig(f"fig/{name}.png"); plt.close()


# ---------------------------------------------------------------- рис. 4: серія S2
def fig_s2():
    S, R, G = load("S2")
    for sc, name in [("A", "fig4_S2_sweeps_random_negatives"), ("B", "fig5_S2_sweeps_twohop_negatives")]:
        fig, axs = plt.subplots(1, 2, figsize=(10, 3.7))
        for ax, grp, pn, xl, ch, chn in [(axs[0], "WS", "p", "імовірність перепідключення p", "avg_clustering", "C"),
                                         (axs[1], "SBM", "ratio", "відношення p_in/p_out", "modularity", "Q")]:
            d = S[(S.group == grp) & (S.scenario == sc)]
            vals = sorted(d.param_value.unique())
            g = G[(G.group == grp)].groupby("param_value")[ch].mean()
            for a in ALL:
                x = d[d.algorithm == a].set_index("param_value").reindex(vals)
                ax.errorbar(range(len(vals)), x.auc_mean, yerr=x.auc_ci95, marker="o", ms=3, color=COL[a], label=a,
                            ls="-" if a in MAIN else ":", capsize=2)
            ax.set_xticks(range(len(vals)))
            ax.set_xticklabels([f"{v:g}\n{chn}={g.loc[v]:.2f}" for v in vals])
            ax.axhline(0.5, color="k", lw=0.6, ls="--"); ax.set_xlabel(xl); ax.set_ylabel("ROC-AUC"); ax.set_title(grp)
        axs[0].legend(ncol=5, fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(1.05, 1.2))
        plt.tight_layout(); plt.savefig(f"fig/{name}.png"); plt.close()


# ---------------------------------------------------------------- кореляції
def correlations():
    """Кореляція Спірмена між AUC та характеристиками на рівні НАЛАШТУВАНЬ (n=16 різних мереж-налаштувань:
    4 моделі S1 + 12 значень параметра S2). 20 повторів одного налаштування не є незалежними спостереженнями
    щодо будови мережі, тому вони усереднюються, інакше p-значення були б завищені."""
    _, R1, G1 = load("S1"); _, R2, G2 = load("S2")
    R = pd.concat([R1, R2]); G = pd.concat([G1, G2])
    A = R[(R.scenario == "A")]
    chars = ["avg_clustering", "transitivity", "gini_deg", "assortativity", "modularity", "avg_path_lcc"]
    gm = G.groupby(["series", "group", "param_value"])[chars].mean().reset_index()
    rows = []
    for algo in MAIN:
        a = A[A.algorithm == algo].groupby(["series", "group", "param_value"]).agg(
            auc=("auc", "mean"), share_cn_pos=("share_cn_pos", "mean")).reset_index().merge(gm, on=["series", "group", "param_value"])
        for ch in chars + ["share_cn_pos"]:
            d = a[[ch, "auc"]].dropna()
            if d[ch].nunique() > 1:
                rho, p = stats.spearmanr(d[ch], d["auc"])
                rows.append(dict(algorithm=algo, characteristic=ch, n_settings=len(d), spearman=rho, p_value=p))
    C = pd.DataFrame(rows)
    C.to_csv("correlations_S1S2.csv", index=False)
    return C, R[R.scenario == "A"], G


def fig_corr():
    C, A, G = correlations()
    chs = ["avg_clustering", "transitivity", "share_cn_pos", "gini_deg", "assortativity", "modularity", "avg_path_lcc"]
    nm = {"avg_clustering": "кластеризація", "transitivity": "транзитивність", "share_cn_pos": "частка справжніх\nзі спільними сусідами",
          "gini_deg": "нерівність ступенів\n(Gini)", "assortativity": "асортативність", "modularity": "модульність", "avg_path_lcc": "серед. довжина\nшляху"}
    M = np.full((3, len(chs)), np.nan)
    for i, a in enumerate(MAIN):
        for j, ch in enumerate(chs):
            r = C[(C.algorithm == a) & (C.characteristic == ch)]
            if len(r): M[i, j] = r.spearman.iloc[0]
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.8), gridspec_kw={"width_ratios": [1.6, 1]})
    im = axs[0].imshow(M, cmap="RdBu_r", vmin=-1, vmax=1)
    axs[0].set_xticks(range(len(chs))); axs[0].set_xticklabels([nm[c] for c in chs], rotation=30, ha="right", fontsize=7)
    axs[0].set_yticks(range(3)); axs[0].set_yticklabels(MAIN)
    for i in range(3):
        for j in range(len(chs)):
            if not np.isnan(M[i, j]):
                axs[0].text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=8)
    plt.colorbar(im, ax=axs[0], fraction=0.03); axs[0].set_title("Кореляція Спірмена з AUC (сценарій A)")
    d = A[A.algorithm == "CN"]
    axs[1].scatter(d.share_cn_pos, d.auc, s=6, alpha=0.5, color=COL["CN"])
    axs[1].set_xlabel("частка прихованих ребер зі спільним сусідом"); axs[1].set_ylabel("ROC-AUC методу CN")
    plt.tight_layout(); plt.savefig("fig/fig6_correlations.png"); plt.close()


# ---------------------------------------------------------------- рис. 7-9: серія S3
def fig_s3():
    S, R, G = load("S3")
    for sc, name in [("A", "fig7_S3_size_random_negatives"), ("B", "fig8_S3_size_twohop_negatives")]:
        fig, axs = plt.subplots(1, 4, figsize=(14, 3.4), sharey=True)
        for ax, m in zip(axs, MODELS):
            d = S[(S.group == m) & (S.scenario == sc)]
            for a in MAIN:
                x = d[d.algorithm == a].sort_values("n")
                ax.errorbar(x.n, x.auc_mean, yerr=x.auc_ci95, marker="o", ms=3, color=COL[a], label=a, capsize=2)
            ax.set_xscale("log"); ax.set_title(MNAME[m]); ax.set_xlabel("кількість вершин n"); ax.axhline(0.5, color="k", lw=0.6, ls="--")
        axs[0].set_ylabel("ROC-AUC"); axs[0].legend(frameon=False, fontsize=8)
        plt.tight_layout(); plt.savefig(f"fig/{name}.png"); plt.close()


def fig_time():
    """Час за даними timing.csv (окремий «тихий» запуск; час у S3 вимірювався під паралельним навантаженням)."""
    T = pd.read_csv("timing.csv")
    S, _, _ = load("S3")
    fig, axs = plt.subplots(1, 3, figsize=(14, 3.9))
    for ax, impl, ttl in [(axs[0], "networkx", "NetworkX (еталонна реалізація)"), (axs[1], "sparse", "Розріджені матриці (власна реалізація)")]:
        for a in ALL:
            d = T[(T.implementation == impl) & (T.algorithm == a)].groupby("n").us_per_pair
            ax.errorbar(d.mean().index, d.mean().values, yerr=d.std().values, marker="o", ms=3, capsize=2, color=COL[a],
                        label=a, ls="-" if a in MAIN else ":")
        ax.set_xscale("log"); ax.set_xlabel("кількість вершин n"); ax.set_ylabel("мкс на одну пару"); ax.set_title(ttl)
        ax.set_ylim(bottom=0)
    axs[0].legend(frameon=False, fontsize=8)
    # компроміс якість-час: n=16000, NetworkX
    big = T[(T.implementation == "networkx") & (T.n == T.n.max())].groupby(["model", "algorithm"]).us_per_pair.mean()
    q = S[(S.scenario == "A") & (S.n == S.n.max())].set_index(["group", "algorithm"]).auc_mean
    mk = {"ER": "o", "WS": "s", "BA": "^", "SBM": "D"}
    for a in MAIN:
        for m in MODELS:
            axs[2].scatter(big.loc[(m, a)], q.loc[(m, a)], color=COL[a], marker=mk[m], s=42, label=None)
    for m in MODELS:
        axs[2].scatter([], [], color="gray", marker=mk[m], label=m)
    axs[2].set_xlabel("мкс на пару (NetworkX, n=16000)"); axs[2].set_ylabel("ROC-AUC (сценарій A, n=16000)")
    axs[2].set_title("Якість проти витрат"); axs[2].legend(frameon=False, fontsize=8)
    plt.tight_layout(); plt.savefig("fig/fig9_time_and_tradeoff.png"); plt.close()
    rows = []
    for m in MODELS:
        for a in ALL:
            rows.append(dict(model=m, algorithm=a, n=int(S.n.max()),
                             auc_A=q.loc[(m, a)], auc_B=S[(S.scenario == "B") & (S.n == S.n.max()) & (S.group == m) & (S.algorithm == a)].auc_mean.iloc[0],
                             us_per_pair_networkx=big.loc[(m, a)],
                             us_per_pair_sparse=T[(T.implementation == "sparse") & (T.n == T.n.max()) & (T.model == m) & (T.algorithm == a)].us_per_pair.mean()))
    pd.DataFrame(rows).to_csv("tradeoff_n16000.csv", index=False)


# ---------------------------------------------------------------- рис. 10-11: реальні мережі
def fig_s4():
    from real_graphs import INFO
    S, R, G = load("S4")
    for sc, name in [("A", "fig10_S4_real_random_negatives"), ("B", "fig11_S4_real_twohop_negatives")]:
        d = S[S.scenario == sc]
        social = [g for g in INFO if INFO[g][0] == "соціальна" and g in d.group.values]
        other = [g for g in INFO if INFO[g][0] != "соціальна" and g in d.group.values]
        fig, axs = plt.subplots(1, 2, figsize=(11, 3.8), gridspec_kw={"width_ratios": [len(social), len(other)]})
        for ax, grp, ttl in [(axs[0], social, "Соціальні мережі"), (axs[1], other, "Мережі іншої природи")]:
            if grp:
                bars(ax, d, grp, "auc", ALL); ax.set_title(ttl); ax.set_ylim(0, 1.02)
        axs[0].legend(ncol=5, fontsize=7, loc="upper center", bbox_to_anchor=(1.0, 1.17), frameon=False)
        plt.tight_layout(); plt.savefig(f"fig/{name}.png"); plt.close()


if __name__ == "__main__":
    which = sys.argv[1:] or ["deg", "s1", "s2", "corr", "s3", "time", "s4"]
    if "deg" in which: fig_degdist()
    if "s1" in which: fig_s1()
    if "s2" in which: fig_s2()
    if "corr" in which: fig_corr()
    if "s3" in which: fig_s3()
    if "time" in which: fig_time()
    if "s4" in which: fig_s4()
    print("готово:", sorted(os.listdir("fig")))
