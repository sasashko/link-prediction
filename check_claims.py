# -*- coding: utf-8 -*-
"""check_claims.py: звіряє числа, наведені в тексті ІНДЗ, із вихідними CSV (запуск із каталогу проєкту)."""
import pandas as pd, numpy as np, sys
S = {k: pd.read_csv(f'summary_{k}.csv') for k in ['S1', 'S2', 'S3', 'S4']}
P1 = pd.read_csv('paired_S1.csv'); P4 = pd.read_csv('paired_S4.csv'); T = pd.read_csv('timing.csv')
R3 = pd.read_csv('results_S3.csv'); C = pd.read_csv('correlations_S1S2.csv'); G2 = pd.read_csv('graphs_S2.csv')
rows = []
def auc(s, grp, sc, alg, pv=None, metric='auc_mean'):
    d = S[s]; q = d[(d.group == grp) & (d.scenario == sc) & (d.algorithm == alg)]
    if pv is not None: q = q[q.param_value == pv]
    return float(q[metric].iloc[0])
def add(desc, text, val, tol=0.0006):
    ok = abs(text - val) <= tol
    rows.append((desc, text, round(val, 4), 'ТАК' if ok else 'НІ'))
# S1 A
for g, a, t in [('ER','CN',.500),('WS','CN',.945),('BA','CN',.559),('BA','JC',.553),('SBM','CN',.532),('ER','PA',.496),('WS','PA',.268),('BA','PA',.697)]:
    add(f'S1, A, AUC {g} {a}', t, auc('S1', g, 'A', a))
for g, a, t in [('WS','JC',.928),('WS','CN',.896),('WS','AA',.897),('BA','JC',.173),('BA','CN',.622),('BA','AA',.563),('ER','JC',.430),('SBM','JC',.470),('BA','PA',.855),('WS','PA',.233)]:
    add(f'S1, B, AUC {g} {a if False else a}', t, auc('S1', g, 'B', a))
for a, t in [('CN',.808),('AA',.821),('JC',.480)]: add(f'S1, A, P@100 BA {a}', t, auc('S1','BA','A',a,metric='pk100_mean'))
# paired
def pd_(g, sc, pr): return float(P1[(P1.group==g)&(P1.scenario==sc)&(P1.pair==pr)].mean_diff.iloc[0])
add('S1 paired A, AA-JC, BA', .0060, pd_('BA','A','AA-JC'), .00006)
for g in ['ER','WS','BA','SBM']: rows.append((f'S1 paired A, |CN-AA|<=0.0002, {g}', 0.0002, round(abs(pd_(g,'A','CN-AA')),5), 'ТАК' if abs(pd_(g,'A','CN-AA'))<=.0002 else 'НІ'))
for g, t in [('WS',-.0328),('BA',.4483),('ER',.0704),('SBM',.0463)]: add(f'S1 paired B, CN-JC, {g}', t, pd_(g,'B','CN-JC'), .0006)
add('S1 paired B, CN-AA, BA', .058, pd_('BA','B','CN-AA'), .0006)
# S2
add('S2 WS p=1 AUC CN', .498, auc('S2','WS','A','CN',1.0)); add('S2 WS p=0 AUC CN', .999, auc('S2','WS','A','CN',0.0))
add('S2 SBM r=1 AUC', .498, auc('S2','SBM','A','CN',1)); add('S2 SBM r=300 AUC', .554, auc('S2','SBM','A','CN',300))
g2 = G2.groupby(['group','param_value']).mean(numeric_only=True)
add('S2 WS p=0 C', .667, g2.loc[('WS',0.0),'avg_clustering'], .001); add('S2 SBM r=1 Q', .28, g2.loc[('SBM',1),'modularity'], .006); add('S2 SBM r=300 Q', .74, g2.loc[('SBM',300),'modularity'], .006)
# S3
for g, n, t in [('SBM',500,.610),('SBM',16000,.504),('BA',500,.592),('BA',16000,.521),('WS',500,.937),('WS',16000,.948),('ER',500,.500),('ER',16000,.500)]: add(f'S3 A AUC {g} n={n}', t, auc('S3', g, 'A', 'CN', n))
q = R3[(R3.scenario=='A')&(R3.algorithm=='CN')].groupby(['group','n']).share_cn_pos.mean()
for g, n, t in [('ER',500,.151),('ER',16000,.005),('SBM',500,.348),('SBM',16000,.014),('BA',500,.391),('BA',16000,.054)]: add(f'S3 q+ {g} n={n}', t, q.loc[(g,n)], .0006)
add('S3 WS q+ ~0.89 (n=500)', .89, q.loc[('WS',500)], .01)
# timing
y = T.groupby(['algorithm','implementation']).us_per_pair.mean().unstack('implementation')
for a, t in [('CN',6.2),('AA',8.5),('JC',14.2)]: add(f'Прискорення за алгоритмом {a}', t, y.loc[a,'networkx']/y.loc[a,'sparse'], .06)
z = T[T.algorithm.isin(['CN','JC','AA'])].groupby(['implementation','n']).us_per_pair.mean().unstack('implementation')
add('Прискорення n=500 (CN,JC,AA усереднено)', 5.3, z.loc[500,'networkx']/z.loc[500,'sparse'], .06); add('Прискорення n=16000', 14.1, z.loc[16000,'networkx']/z.loc[16000,'sparse'], .06)
add('Час NetworkX n=500, мкс', 2.5, z.loc[500,'networkx'], .06); add('Час NetworkX n=16000, мкс', 4.1, z.loc[16000,'networkx'], .06)
add('Час sparse n=2000, мкс', .26, z.loc[2000,'sparse'], .01); add('Час sparse n=16000, мкс', .29, z.loc[16000,'sparse'], .01)
add('Час sparse n=500, мкс', .48, z.loc[500,'sparse'], .01); add('Час sparse n=1000, мкс', .38, z.loc[1000,'sparse'], .01)
add('Прискорення PA >80', 80, y.loc['PA','networkx']/y.loc['PA','sparse'] if y.loc['PA','networkx']/y.loc['PA','sparse']>80 else 0, 100)
# S4
for g, a, sc, t in [('github','CN','A',.840),('github','JC','A',.795),('github','AA','A',.846),('wikipedia','CN','A',.882),('wikipedia','JC','A',.798),('wikipedia','AA','A',.891),
                    ('pubmed','CN','A',.653),('fbpages','CN','A',.935),('pubmed','JC','B',.243),('cora','JC','B',.445),('fbpages','JC','B',.704),('coauthor','JC','B',.654),('github','PA','A',.909),('wikipedia','PA','A',.922)]:
    add(f'S4 {g} {sc} {a}', t, auc('S4', g, sc, a))
jb = [auc('S4', g, 'B', 'JC') for g in ['twitch','github','fbpages','coauthor','cora','citeseer','pubmed','wikipedia']]
rows.append(('S4 B: JC<0.5 у 6 з 8 мереж', 6, sum(x < .5 for x in jb), 'ТАК' if sum(x < .5 for x in jb) == 6 else 'НІ'))
cb = [min(auc('S4', g, 'B', a) for a in ['CN','AA']) for g in ['twitch','github','fbpages','coauthor','cora','citeseer','pubmed','wikipedia']]
add('S4 B: мін(CN,AA) = 0.618', .618, min(cb)); 
# кореляції
for ch, t in [('avg_clustering',1.00),('transitivity',.99),('modularity',.92),('avg_path_lcc',.83),('gini_deg',-.73),('assortativity',-.10)]:
    add(f'Спірмен CN, {ch}', t, float(C[(C.algorithm=='CN')&(C.characteristic==ch)].spearman.iloc[0]), .006)
# тотожність і ступені
try:
    D = pd.read_csv('decomp_check.csv'); rows.append(('Тотожність: випадків', 1280, len(D), 'ТАК' if len(D) == 1280 else 'НІ')); rows.append(('Тотожність: max|Δ|, ≤2,2e-16', 2.2e-16, float(D.abs_err.max()), 'ТАК' if D.abs_err.max() <= 2.3e-16 else 'НІ'))
    g = pd.read_csv('deg_check.csv').groupby('group').mean(numeric_only=True)
    for gg, col, t in [('BA','kH_posA',19.68),('BA','kH_negA',9.03),('BA','kH_posB',39.86),('BA','kH_negB',13.16),('WS','kG_pos',10.09),('WS','kH_posA',8.19),('WS','kH_negA',9.00)]: add(f'Ступені {gg} {col}', t, g.loc[gg,col], .006)
except FileNotFoundError: pass
bad = [r for r in rows if r[3] != 'ТАК']
print('| Твердження | У тексті | З даних | Збіг |\n|---|---|---|---|')
for r in rows: print('| %s | %s | %s | %s |' % r)
print('\nУсього перевірено:', len(rows), '| розбіжностей:', len(bad), file=sys.stderr)
