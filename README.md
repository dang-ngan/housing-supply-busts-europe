# Booms, Busts, and the Real Economy: The Moderating Role of Housing Supply Elasticity in Europe

This is my bachelor's thesis in economics at Aalto University (2025), supervised by Prof. Miri Stryjan with Dr. Mitri Kitti as advisor. It asks whether countries where housing supply responds more easily to demand are better protected when house prices fall, using a panel of 25 EU countries from 2005 to 2023.

The full thesis is in `thesis.pdf`.

## Data

The data are annual and come from two sources. House price indices are from Eurostat, and the macroeconomic variables are from the European Commission's AMECO database. These include real GDP, unemployment, long-term interest rates, the output gap, population and investment in dwellings. After merging and cleaning, the panel has 408 country-year observations.

The cleaned dataset is included as `finale.csv`.

## Method

The thesis uses residential investment per person as a proxy for how elastic housing supply is, since countries that build more in response to demand are likely to have a more flexible supply. The main question is whether this proxy weakens the effect of rising unemployment on house prices, which is tested with an interaction between the change in unemployment and the proxy.

The analysis has four steps.

1. Boom and bust years are identified for each country and summarised by their length and size.
2. A panel fixed-effects model estimates the average moderating effect, with standard errors clustered by country.
3. A panel quantile regression on country-demeaned data checks whether the effect differs between severe busts (the 10th percentile of house price growth), normal years and strong booms.
4. A dynamic panel model adds lags to see how the effects carry over into the following year.

## Results

The control variables behave as expected. A one percentage point rise in unemployment is linked to about 1.8 percentage points lower real house price growth, higher long-term interest rates are linked to lower growth, and a stronger economy is linked to higher growth.

On average, the fixed-effects model finds no significant moderating effect of supply elasticity (p = 0.24). The quantile regression finds a positive and significant interaction only at the 10th percentile (0.136, p = 0.013), which the thesis interprets as supply elasticity cushioning house prices during the most severe busts. The dynamic model shows that house price growth has strong momentum, and that the immediate negative effect of an unemployment shock is followed by a partial rebound in the next year.

![Interaction effect across quantiles of house price growth](figure3_quantile_coefficients.png)

## Notes after submission

When preparing this repository, I went back through the code and found some differences between the code and the description in the thesis. I have kept the original code and results as submitted, and list the differences here.

- **The elasticity proxy.** The thesis describes the proxy as residential investment per person. In the code, it is residential investment per person divided by one plus the absolute value of house price growth. Since house price growth is also the outcome variable, the proxy is mechanically smaller in years with large price changes, and this can affect the interaction term, especially in the tails of the distribution.
- **Re-running with the proxy as described.** `robustness_check.py` repeats the fixed-effects and quantile models using residential investment per person alone, standardised within each country because investment is measured in national currencies. With this proxy, the interaction is not significant at the 10th percentile or on average. The main result of the thesis therefore depends on how the proxy is built, and should be read with caution.
- **Boom and bust years.** The thesis describes booms and busts as years where the HP-filtered cycle is more than 5% above or below trend. In the code, they are the top and bottom 20% of each country's yearly house price growth.
- **The dynamic model.** The code for the dynamic panel model reported in the thesis is not included here. `thesis_analysis.py` also contains an exploratory VAR that is not reported in the thesis.

A better test would use a direct measure of supply constraints, such as building permits or land-use regulation, or a proxy that is measured before the house price changes it is meant to explain.

## Files

| File | Description |
| :--- | :--- |
| `thesis.pdf` | The full thesis |
| `cleaning_code.do` | Stata code that merges the Eurostat and AMECO data and builds all variables |
| `finale.csv` | The cleaned panel dataset |
| `thesis_analysis.py` | Python code for the descriptive statistics, boom-bust tables, fixed-effects model and quantile regression |
| `robustness_check.py` | Re-runs the main models with alternative versions of the elasticity proxy |

To run the Python code, install the following packages and run the scripts from the folder that contains `finale.csv`.

```bash
pip install pandas numpy matplotlib seaborn statsmodels linearmodels
```
