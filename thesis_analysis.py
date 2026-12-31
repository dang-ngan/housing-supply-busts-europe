# Analysis code for the bachelor's thesis
# "Booms, Busts, and the Real Economy: The Moderating Role of Housing Supply Elasticity in Europe"
# Reads finale.csv (produced by cleaning_code.do) and writes tables and figures to results/

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import statsmodels.api as sm
from statsmodels.formula.api import quantreg
from statsmodels.iolib.summary2 import summary_col
from statsmodels.tsa.api import VAR
from statsmodels.tsa.filters.hp_filter import hpfilter
from linearmodels.panel import PanelOLS
from pathlib import Path

sns.set(style="whitegrid")
output_dir = Path("results")
output_dir.mkdir(exist_ok=True)

# 1. Preparation
df = pd.read_csv("finale.csv")
df["year"] = pd.to_numeric(df["year"], errors="coerce")
df = df.dropna(subset=["geo", "year"])
df = df.set_index(["geo", "year"])

model_vars = ["hpi_growth", "unem_change", "gdp_drop", "long_ir", "output_gap", "elasticity_proxy"]
for col in model_vars:
    df[col] = pd.to_numeric(df[col], errors="coerce")
df.dropna(subset=model_vars, inplace=True)
df["unem_x_elasticity"] = df["unem_change"] * df["elasticity_proxy"]

# 2. Descriptive statistics (Table 1)
desc_stats = df[model_vars].describe().T[["mean", "std", "min", "max"]].round(2)
print(desc_stats)
desc_stats.to_csv(output_dir / "table1_descriptive_statistics.csv")


# 3. Boom and bust episodes (Appendix A)
def calculate_phase_metrics(data, phase_col, hpi_col):
    """Persistence, magnitude and severity of each boom or bust episode."""
    phase_data = data[data[phase_col] == 1].copy()
    output = []
    for country, group in phase_data.groupby("geo"):
        group = group.sort_values("year")
        group["block"] = (group["year"].diff() != 1).cumsum()
        for _, episode in group.groupby("block"):
            persistence = len(episode)
            magnitude = (np.prod(1 + episode[hpi_col] / 100) - 1) * 100
            severity = magnitude * persistence / 2
            output.append([country, f"{episode['year'].min()}-{episode['year'].max()}",
                           persistence, magnitude, severity])
    return pd.DataFrame(output, columns=["Country", "Years", "Persistence",
                                         "Magnitude (%)", "Severity (%)"]).round(2)


boom_summary = calculate_phase_metrics(df.reset_index(), "boom", "hpi_growth")
bust_summary = calculate_phase_metrics(df.reset_index(), "bust", "hpi_growth")
boom_summary.to_csv(output_dir / "appendix_boom_phases.csv", index=False)
bust_summary.to_csv(output_dir / "appendix_bust_phases.csv", index=False)

# Figure: house price cycle by country, with boom (green) and bust (red) years shaded
df["hpi_cycle"] = df.groupby(level="geo")["hpi_growth"].transform(lambda x: hpfilter(x, lamb=100)[1])
countries = df.index.get_level_values("geo").unique()
n_cols = 5
n_rows = int(np.ceil(len(countries) / n_cols))
fig, axes = plt.subplots(n_rows, n_cols, figsize=(16, 3 * n_rows), sharex=True, sharey=True)
axes = axes.flatten()
for i, country in enumerate(countries):
    c = df.loc[country]
    ax = axes[i]
    ax.plot(c.index, c["hpi_cycle"], color="black", lw=1.5)
    ax.axhline(0, color="grey", linestyle="--", lw=1)
    ax.fill_between(c.index, c["hpi_cycle"], 0, where=c["boom"] == 1, color="green", alpha=0.3, interpolate=True)
    ax.fill_between(c.index, c["hpi_cycle"], 0, where=c["bust"] == 1, color="red", alpha=0.3, interpolate=True)
    ax.set_title(country)
for i in range(len(countries), len(axes)):
    fig.delaxes(axes[i])
plt.tight_layout()
plt.savefig(output_dir / "figure_hpi_cycles_by_country.png", dpi=300)
plt.close()

# 4. Panel fixed-effects model (Table 2)
exog_vars = ["unem_change", "gdp_drop", "long_ir", "output_gap", "elasticity_proxy", "unem_x_elasticity"]
fe_results = PanelOLS(df["hpi_growth"], sm.add_constant(df[exog_vars]), entity_effects=True).fit(
    cov_type="clustered", cluster_entity=True)
print(fe_results)
(output_dir / "table2_fixed_effects.txt").write_text(str(fe_results))

# 5. Panel quantile regression on country-demeaned data (Table 3)
demeaned = df.copy()
for col in ["hpi_growth"] + exog_vars:
    demeaned[col] = demeaned[col] - demeaned.groupby(level="geo")[col].transform("mean")

formula = "hpi_growth ~ " + " + ".join(exog_vars)
quantiles = [0.10, 0.25, 0.50, 0.75, 0.90]
quantile_models = [quantreg(formula, demeaned).fit(q=q) for q in quantiles]
summary = summary_col(quantile_models, stars=True, float_format="%0.3f",
                      model_names=[f"Quantile {q}" for q in quantiles])
print(summary)
(output_dir / "table3_quantile_regression.txt").write_text(str(summary))

# Figure 3: interaction coefficient across quantiles
coefs = np.array([m.params["unem_x_elasticity"] for m in quantile_models])
cis = np.array([m.conf_int().loc["unem_x_elasticity"] for m in quantile_models])
plt.figure(figsize=(10, 6))
plt.errorbar(quantiles, coefs, yerr=[coefs - cis[:, 0], cis[:, 1] - coefs], fmt="-o", capsize=5,
             label="Interaction effect (unemployment change x elasticity proxy)")
plt.axhline(0, color="red", linestyle="--")
plt.xlabel("Quantile of house price growth")
plt.ylabel("Coefficient of interaction term")
plt.xticks(quantiles)
plt.legend()
plt.savefig(output_dir / "figure3_quantile_coefficients.png", dpi=300)
plt.close()

# 6. Exploratory pooled VAR (not reported in the thesis)
var_data = df[["output_gap", "gdp_drop", "unem_change", "long_ir", "hpi_growth"]].dropna()
var_results = VAR(var_data.reset_index(drop=True)).fit(maxlags=4, ic="aic")
irf = var_results.irf(periods=10)
fig = irf.plot(orth=False, impulse="unem_change", response="hpi_growth")
plt.tight_layout()
plt.savefig(output_dir / "figure_var_irf_unem_to_hpi.png", dpi=300)
plt.close()
