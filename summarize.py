"""summarize.py -- зведені таблиці: середнє, стандартне відхилення, 95% ДІ, парні різниці, кореляції."""
import sys, numpy as np, pandas as pd
from scipy import stats

METRICS = ["auc", "ap", "pk", "pk100", "time_s"]
KEYS = ["series", "group", "param_name", "param_value", "n", "scenario", "algorithm"]


def ci95(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if len(x) < 2:
        return np.nan
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def summary(res):
    g = res.groupby(KEYS)
    out = g[["n_pos"]].mean().rename(columns={"n_pos": "n_pos_mean"})
    out["repeats"] = g["repeat"].nunique()
    for m in METRICS:
        out[m + "_mean"] = g[m].mean()
        out[m + "_std"] = g[m].std(ddof=1)
        out[m + "_ci95"] = g[m].apply(ci95)
    return out.reset_index()


PAIRS = [("CN", "JC"), ("CN", "AA"), ("AA", "JC")]


def paired(res, metric="auc"):
    rows = []
    for key, d in res.groupby(["series", "group", "param_name", "param_value", "n", "scenario"]):
        w = d.pivot_table(index="repeat", columns="algorithm", values=metric)
        for a, b in PAIRS:
            if a in w and b in w:
                diff = (w[a] - w[b]).dropna()
                if len(diff) < 2:
                    continue
                sd = diff.std(ddof=1)
                p = stats.ttest_rel(w[a].loc[diff.index], w[b].loc[diff.index]).pvalue if sd > 0 else np.nan
                rows.append(dict(zip(["series", "group", "param_name", "param_value", "n", "scenario"], key),
                                 metric=metric, pair=f"{a}-{b}", mean_diff=diff.mean(), ci95=ci95(diff), p_value=p, repeats=len(diff)))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    for s in sys.argv[1:]:
        res = pd.read_csv(f"results_{s}.csv")
        summary(res).to_csv(f"summary_{s}.csv", index=False)
        paired(res).to_csv(f"paired_{s}.csv", index=False)
        print(s, "summary/paired saved:", len(res), "рядків результатів")
