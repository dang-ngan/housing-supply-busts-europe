# Robustness check: re-runs the thesis models with different versions of the elasticity proxy
import numpy as np, pandas as pd, statsmodels.api as sm
from statsmodels.formula.api import quantreg
from linearmodels.panel import PanelOLS

raw = pd.read_csv("finale.csv")
raw = raw.dropna(subset=['geo', 'year'])

def prep(df, proxy):
    d = df.copy()
    d['proxy'] = d[proxy]
    mv = ['hpi_growth', 'unem_change', 'gdp_drop', 'long_ir', 'output_gap', 'proxy']
    d = d.dropna(subset=mv)
    d['unem_x'] = d['unem_change'] * d['proxy']
    return d.set_index(['geo', 'year'])

def run(df, label):
    exog = ['unem_change', 'gdp_drop', 'long_ir', 'output_gap', 'proxy', 'unem_x']
    fe = PanelOLS(df['hpi_growth'], sm.add_constant(df[exog]), entity_effects=True).fit(
        cov_type='clustered', cluster_entity=True)
    dm = df.copy()
    for c in ['hpi_growth'] + exog:
        dm[c] = dm[c] - dm.groupby(level='geo')[c].transform('mean')
    f = 'hpi_growth ~ ' + ' + '.join(exog)
    print(f'\n=== {label}  (n={len(df)})')
    print(f"FE   unem_x {fe.params['unem_x']:.3f} p={fe.pvalues['unem_x']:.3f}")
    for q in [0.1, 0.25, 0.5, 0.75, 0.9]:
        m = quantreg(f, dm).fit(q=q)
        print(f"Q{q:<4} unem_x {m.params['unem_x']:.3f} p={m.pvalues['unem_x']:.3f}")

# 1. replicate thesis: proxy = invest_pc / (|hpi_growth|+1)
run(prep(raw, 'elasticity_proxy'), 'thesis proxy (as coded)')

# 2. proxy as described in thesis text: residential investment per capita
#    standardised within country because investment is in national currency
r = raw.copy()
r['inv_z'] = r.groupby('geo')['invest_pc'].transform(lambda x: (x - x.mean()) / x.std())
run(prep(r, 'inv_z'), 'investment per capita, standardised within country')

# 3. lagged investment per capita (standardised), avoids same-year feedback
r = r.sort_values(['geo', 'year'])
r['inv_z_l1'] = r.groupby('geo')['inv_z'].shift(1)
run(prep(r, 'inv_z_l1'), 'lagged investment per capita, standardised')

# correlation between thesis proxy and |hpi_growth|
d = raw.dropna(subset=['elasticity_proxy', 'hpi_growth'])
print('\ncorr(log proxy, |hpi_growth|) =',
      round(np.corrcoef(np.log(d['elasticity_proxy']), d['hpi_growth'].abs())[0, 1], 2))
