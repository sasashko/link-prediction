"""
run_experiments.py -- серії експериментів. Запуск:  python run_experiments.py S1 [повторів]

 S1  чотири моделі, n = 2000, однакові n і m (середній ступінь 10)
 S2  зміна ОДНОГО параметра: WS (імовірність перепідключення p), SBM (відношення p_in/p_out)
 S3  вплив розміру: n = 500 ... 16000, чотири моделі, середній ступінь 10
 S4  реальні мережі (додаткова серія)
Seed-и (повтор r = 0..19):  граф 10000+r;  поділ ребер 20000+r;  розв'язання нічиїх 30000+r.
Результат кожного повтору зберігається в results_<серія>.csv (довгий формат), а характеристики
графів -- у graphs_<серія>.csv.
"""
import sys, os, time
import numpy as np
import pandas as pd
from graphs import generate, characterize
from evaluate import evaluate_graph
from real_graphs import load_real, INFO

REPS = 20
HEAVY_REPEATS = 5     # Louvain і довжина шляху -- лише для перших 5 повторів кожного налаштування
SEED_G, SEED_S, SEED_T = 10000, 20000, 30000


def run_setting(series, group, param_name, param_value, n, make_graph, reps, out_res, out_gr, fixed_graph=None):
    t0 = time.time()
    res_rows, gr_rows = [], []
    A_fixed = fixed_graph
    for r in range(reps):
        A = A_fixed if A_fixed is not None else make_graph(SEED_G + r)
        ch = characterize(A, seed=SEED_G + r, heavy=(r < HEAVY_REPEATS or A_fixed is not None and r == 0))
        gr_rows.append(dict(series=series, group=group, param_name=param_name, param_value=param_value,
                            repeat=r, seed_graph=SEED_G + r, **ch))
        rows, share = evaluate_graph(A, SEED_S + r, SEED_T + r)
        for row in rows:
            res_rows.append(dict(series=series, group=group, param_name=param_name, param_value=param_value, n=A.shape[0],
                                 repeat=r, seed_graph=SEED_G + r, seed_split=SEED_S + r, seed_tie=SEED_T + r,
                                 share_cn_pos=share, **row))
    pd.DataFrame(res_rows).to_csv(out_res, mode="a", header=not os.path.exists(out_res), index=False)
    pd.DataFrame(gr_rows).to_csv(out_gr, mode="a", header=not os.path.exists(out_gr), index=False)
    print(f"{series} {group} {param_name}={param_value} n={n}: {time.time() - t0:.0f} c", flush=True)


def main():
    series = sys.argv[1]
    reps = int(sys.argv[2]) if len(sys.argv) > 2 else REPS
    out_res, out_gr = f"results_{series}.csv", f"graphs_{series}.csv"
    for f in (out_res, out_gr):
        if os.path.exists(f):
            os.remove(f)
    if series == "S1":
        for model in ["ER", "WS", "BA", "SBM"]:
            kw = {"WS": dict(p=0.1), "SBM": dict(ratio=20.0)}.get(model, {})
            run_setting("S1", model, "-", 0, 2000, lambda s, m=model, k=kw: generate(m, 2000, s, **k), reps, out_res, out_gr)
    elif series == "S2":
        for p in [0.0, 0.01, 0.03, 0.1, 0.3, 1.0]:
            run_setting("S2", "WS", "p", p, 2000, lambda s, p=p: generate("WS", 2000, s, p=p), reps, out_res, out_gr)
        for ratio in [1, 3, 10, 30, 100, 300]:
            run_setting("S2", "SBM", "ratio", ratio, 2000, lambda s, q=ratio: generate("SBM", 2000, s, ratio=float(q)), reps, out_res, out_gr)
    elif series == "S3":
        for n in [500, 1000, 2000, 4000, 8000, 16000]:
            for model in ["ER", "WS", "BA", "SBM"]:
                kw = {"WS": dict(p=0.1), "SBM": dict(ratio=20.0)}.get(model, {})
                run_setting("S3", model, "n", n, n, lambda s, m=model, k=kw, nn=n: generate(m, nn, s, **k), reps, out_res, out_gr)
    elif series == "S4":
        for name in sys.argv[3:] or list(INFO):
            A = load_real(name)
            run_setting("S4", name, "-", 0, A.shape[0], None, reps, out_res, out_gr, fixed_graph=A)
    else:
        raise SystemExit("невідома серія")


if __name__ == "__main__":
    main()
