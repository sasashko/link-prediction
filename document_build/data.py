# -*- coding: utf-8 -*-
"""Будує data.json: усі таблиці розділів 3-5 і додатків із фактичних CSV (нічого не вигадується)."""
import json, numpy as np, pandas as pd
import sys; sys.path.insert(0, '..')
Z = '../'
def f(x, d=3):
    if x is None or (isinstance(x, float) and np.isnan(x)): return '—'
    return f'{x:.{d}f}'.replace('.', ',').replace('-', '−')
def pm(m, c, d=3): return f'{f(m,d)} ± {f(c,d)}'
ALG5 = ['CN', 'JC', 'AA', 'RA', 'PA']
D = {}

# ---- G (граф характеристики)
g1 = pd.read_csv(Z+'graphs_S1.csv').groupby('group').mean(numeric_only=True)
D['s1_graph'] = [[m, '2000', f"{g1.loc[m,'m']:.0f}".replace('.',','), f(g1.loc[m,'avg_deg'],2), f(g1.loc[m,'max_deg'],1), f(g1.loc[m,'gini_deg']),
                  f(g1.loc[m,'avg_clustering']), f(g1.loc[m,'transitivity']), f(g1.loc[m,'assortativity']), f(g1.loc[m,'modularity']), f(g1.loc[m,'avg_path_lcc'],2)]
                 for m in ['ER', 'WS', 'BA', 'SBM']]
g4 = pd.read_csv(Z+'graphs_S4.csv').groupby('group').mean(numeric_only=True)
order4 = ['twitch', 'github', 'fbpages', 'coauthor', 'cora', 'citeseer', 'pubmed', 'wikipedia']
rows = []
for k in order4:
    r = g4.loc[k]; est = r['clustering_exact'] < 0.5
    rows.append([k, f"{r['n']:.0f}", f"{r['m']:.0f}", f(r['avg_deg'],1), f"{r['max_deg']:.0f}", f(r['gini_deg']),
                 f(r['avg_clustering']) + ('†' if est else ''), '—' if est else f(r['transitivity']), f(r['assortativity']), f(r['modularity'])])
D['s4_graph'] = rows

# ---- toy
import scipy.sparse as sp, predictors as P
E = [(1,2),(1,3),(1,4),(2,3),(2,5),(3,4),(3,5),(4,6),(5,6),(5,7),(6,8),(7,8)]
A = sp.lil_matrix((8,8))
for u,v in E: A[u-1,v-1]=1; A[v-1,u-1]=1
A = A.tocsr()
tp = [(1,5),(1,6),(2,7),(4,5)]; arr = np.array([(u-1,v-1) for u,v in tp])
D['toy'] = [[f'({u}, {v})'] + [f(float(P.score(a, A, arr)[i]), 0 if a in ('CN','PA') else 3) for a in ['CN','JC','AA','RA','PA']] for i,(u,v) in enumerate(tp)]

# ---- summaries
S = {s: pd.read_csv(Z+f'summary_{s}.csv') for s in ['S1','S2','S3','S4']}
def cell(df, grp, sc, alg, metric='auc', d=3, pv=None):
    q = df[(df.group==grp)&(df.scenario==sc)&(df.algorithm==alg)]
    if pv is not None: q = q[q.param_value==pv]
    r = q.iloc[0]
    if np.isnan(r[metric+'_mean']): return '—'
    return pm(r[metric+'_mean'], r[metric+'_ci95'], d)
def npos(df, grp, sc, pv=None):
    q = df[(df.group==grp)&(df.scenario==sc)]
    if pv is not None: q = q[q.param_value==pv]
    return f"{q.n_pos_mean.iloc[0]:.0f}".replace('.',',')
M4 = ['ER','WS','BA','SBM']
for sc in 'AB':
    D[f's1{sc}_auc'] = [[m, npos(S['S1'], m, sc)] + [cell(S['S1'], m, sc, a) for a in ALG5] for m in M4]
D['s1A_other'] = [[m] + [cell(S['S1'], m, 'A', a, 'ap') for a in ['CN','JC','AA']] + [cell(S['S1'], m, 'A', a, 'pk100') for a in ['CN','JC','AA']] for m in M4]
D['s1B_other'] = [[m] + [cell(S['S1'], m, 'B', a, 'ap') for a in ['CN','JC','AA','PA']] + [cell(S['S1'], m, 'B', a, 'pk') for a in ['CN','JC','AA','PA']] for m in M4]

# ---- S2
g2 = pd.read_csv(Z+'graphs_S2.csv').groupby(['group','param_value']).mean(numeric_only=True)
def s2rows(model, vals, ch):
    out = []
    for v in vals:
        c = g2.loc[(model, v), 'avg_clustering'] if ch == 'C' else g2.loc[(model, v), 'modularity']
        vv = v
        out.append([f(v, 2) if model=='WS' else f"{v:g}".replace('.',','), f(c, 2)] +
                   [f(S['S2'][(S['S2'].group==model)&(S['S2'].scenario=='A')&(S['S2'].algorithm==a)&(S['S2'].param_value==v)].auc_mean.iloc[0]) for a in ['CN','JC','AA','PA']] +
                   [f"{S['S2'][(S['S2'].group==model)&(S['S2'].scenario=='B')&(S['S2'].param_value==v)].n_pos_mean.iloc[0]:.0f}"] +
                   [f(S['S2'][(S['S2'].group==model)&(S['S2'].scenario=='B')&(S['S2'].algorithm==a)&(S['S2'].param_value==v)].auc_mean.iloc[0]) for a in ['CN','JC','AA','PA']])
    return out
D['s2ws'] = s2rows('WS', [0.0,0.01,0.03,0.1,0.3,1.0], 'C')
D['s2sbm'] = s2rows('SBM', [1,3,10,30,100,300], 'Q')

# ---- S3
sizes = [500,1000,2000,4000,8000,16000]
def s3tab(sc, alg):
    return [[f'{n:,}'.replace(',', ' ')] + [f(S['S3'][(S['S3'].group==m)&(S['S3'].scenario==sc)&(S['S3'].algorithm==alg)&(S['S3'].param_value==n)].auc_mean.iloc[0]) for m in M4] for n in sizes]
D['s3A_cn'] = s3tab('A','CN'); D['s3B_cn'] = s3tab('B','CN'); D['s3B_jc'] = s3tab('B','JC'); D['s3A_jc'] = s3tab('A','JC')
R3 = pd.read_csv(Z+'results_S3.csv'); a3 = R3[(R3.scenario=='A')&(R3.algorithm=='CN')]
q3 = a3.groupby(['group','n']).share_cn_pos.mean().unstack('n')
D['s3q'] = [[f'{n:,}'.replace(',', ' ')] + [f(q3.loc[m, n]) for m in M4] for n in sizes]

# ---- timing
T = pd.read_csv(Z+'timing.csv')
tn = T[T.algorithm.isin(['CN','JC','AA'])].groupby(['implementation','n']).us_per_pair.mean().unstack('implementation')
D['time_n'] = [[f'{n:,}'.replace(',', ' '), f(tn.loc[n,'sparse'],2), f(tn.loc[n,'networkx'],2), f(tn.loc[n,'networkx']/tn.loc[n,'sparse'],1)] for n in sizes]
ta = T.groupby(['algorithm','implementation']).us_per_pair.mean().unstack('implementation')
D['time_alg'] = [[a, f(ta.loc[a,'sparse'],3), f(ta.loc[a,'networkx'],2), f(ta.loc[a,'networkx']/ta.loc[a,'sparse'],1)] for a in ALG5]
tm = T[T.algorithm.isin(['CN','JC','AA'])].groupby(['model','implementation']).us_per_pair.mean().unstack()
D['time_model'] = [[m, f(tm.loc[m,'sparse'],3), f(tm.loc[m,'networkx'],2)] for m in M4]

# ---- S4
for sc in 'AB':
    D[f's4{sc}'] = [[k, npos(S['S4'], k, sc)] + [cell(S['S4'], k, sc, a) for a in ALG5] for k in order4]

# ---- paired
P1 = pd.read_csv(Z+'paired_S1.csv')
def pv(p): return '< 0,0001' if p < 1e-4 else f(p, 4)
rows = []
for m in M4:
    for sc in 'AB':
        r = [m, sc]
        for pr in ['CN-JC','CN-AA','AA-JC']:
            q = P1[(P1.group==m)&(P1.scenario==sc)&(P1.pair==pr)].iloc[0]
            r += [f(q.mean_diff, 4), pv(q.p_value) + ('‡' if q.p_value < 0.05/24 else '')]
        rows.append(r)
D['paired_s1'] = rows
P4 = pd.read_csv(Z+'paired_S4.csv'); P4 = P4[P4.metric=='auc']
rows = []
for k in order4:
    r = [k]
    for sc in 'AB':
        for pr in ['CN-JC','CN-AA','AA-JC']:
            q = P4[(P4.group==k)&(P4.scenario==sc)&(P4.pair==pr)].iloc[0]
            r.append(f(q.mean_diff, 4))
    rows.append(r)
D['paired_s4'] = rows

# ---- correlations
C = pd.read_csv(Z+'correlations_S1S2.csv')
names = {'avg_clustering':'середня кластеризація *C*','transitivity':'транзитивність *T*','gini_deg':'коефіцієнт Джині ступенів','assortativity':'асортативність *r*',
         'modularity':'модульність *Q*','avg_path_lcc':'довжина шляху','share_cn_pos':'частка позитивів зі спільним сусідом *q*_{+}'}
rows = []
for ch, nm in names.items():
    r = [nm]
    for a in ['CN','JC','AA']:
        q = C[(C.algorithm==a)&(C.characteristic==ch)].iloc[0]
        r.append(f(q.spearman, 2) + ('' if q.p_value < 0.05 else ' (н/з)'))
    r.append(str(int(C[(C.characteristic==ch)].n_settings.iloc[0])))
    rows.append(r)
D['corr'] = rows

# ---- identity
DC = pd.read_csv(Z+'decomp_check.csv'); cn = DC[DC.algorithm=='CN']
def nm(r):
    if r.series=='S1': return f'S1: {r.group}'
    return f"S2: WS, *p* = {f(r.param,2)}" if r.group=='WS' else f"S2: SBM, *r* = {r.param:g}"
gg = cn.groupby(['series','group','param'], sort=False).mean(numeric_only=True).reset_index()
D['decomp'] = [[nm(r), f(r.q_pos), f(r.q_neg), f(r.a), f(r.auc,4), f(r.auc_formula,4)] for r in gg.itertuples()]
D['decomp_stats'] = dict(n=int(len(DC)), maxerr=float(DC.abs_err.max()))

# ---- degrees
DG = pd.read_csv(Z+'deg_check.csv').groupby('group').mean(numeric_only=True)
D['deg'] = [[m, f(DG.loc[m,'kG_pos'],2), f(DG.loc[m,'kH_posA'],2), f(DG.loc[m,'kH_negA'],2), f(DG.loc[m,'kH_posB'],2), f(DG.loc[m,'kH_negB'],2)] for m in M4]
D['deg_pa'] = [[m, f(DG.loc[m,'pa_posA'],1), f(DG.loc[m,'pa_negA'],1), f(DG.loc[m,'pa_posB'],1), f(DG.loc[m,'pa_negB'],1)] for m in M4]
json.dump(D, open('data.json','w',encoding='utf8'), ensure_ascii=False, indent=1)
print({k:(len(v) if isinstance(v,list) else v) for k,v in D.items()})
print(D['toy']); print(D['s1_graph']); print(D['s4_graph'])
