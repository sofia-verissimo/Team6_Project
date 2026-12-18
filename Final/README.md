# Team 6 Final: Income and Mental Health

Sofia Verissimo, Christine Yamamoto, and Ananay Joshi  
DATA 422, Team Assignment 6

This is a **Python Shiny application**, not a static HTML report. It asks whether
higher-income states report less frequent mental distress and whether household
debt and state price levels complicate that pattern.

## Run the app

Use **Python 3.12**, which was used for testing; install it first if needed.
Download or clone the repository, then open
a terminal **inside the `Final` folder**. Installing into a virtual environment
keeps these packages separate from other projects.

macOS or Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m shiny run --launch-browser app.py
```

Windows PowerShell (activation is not necessary):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m shiny run --launch-browser app.py
```

The terminal prints the local address, normally `http://127.0.0.1:8000`.
Open that address if the browser does not open automatically. Keep the terminal
running; press Ctrl+C to stop the server. If port 8000 is occupied, append
`--port 8001` and use the address printed in the terminal.

The assignment-named entry point works too:

```bash
python -m shiny run --launch-browser Team6_Verissimo_Yamamoto_Joshi_Final.py
```

No source API key or source-data download is needed **after installing the
packages**. The app has no separate login, but GitHub still requires authentication
for a private Codespaces preview. The 51-row snapshot, held-out predictions,
and map geometry are local.
Do not upload only the main Python file: it needs `analysis.py`, `charts.py`,
`requirements.txt`, `data/`, and `www/` beside it.

## Run in GitHub Codespaces

Select the repository's **master** branch, then choose **Code > Codespaces >
Create codespace on master**. In a terminal at the repository root, run:

```bash
cd Final
sudo apt-get update
sudo apt-get install -y python3.12-venv
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python verify_app.py
SHINY_WEBSOCKET_ALLOWED_ORIGINS='http://localhost:8000' python -m shiny run --host 0.0.0.0 --port 8000 app.py
```

The `apt-get` commands above are for the Ubuntu Codespaces image, not for macOS
or Windows. Use Python 3.12 rather than a newer default interpreter.

Open the forwarded **8000** link from **Ports**. Keep **Change Port Protocol**
set to **HTTP** and **Port Visibility** set to **Private**. The browser-facing
link still uses HTTPS. Sign in to GitHub if prompted. A private preview is
accessible only to the owner of that Codespace; the instructor should run a
download locally or create their own Codespace from this repository.

**Why the extra launch setting?** In our tested Codespace, the proxy rewrote the
WebSocket origin to `http://localhost:8000`. Shiny's origin check returned
HTTP 403, so the overview loaded but the charts and table stayed on loading
spinners. Allowing that exact origin resolved the connection problem. The
setting applies only to the launched process, keeps origin validation enabled,
and does not make the preview public. If you use another port, update both
`localhost:8000` and `--port 8000`. Do not disable origin checking or allow
wildcard origins.

See [Posit's reverse-proxy guidance](https://docs.posit.co/announcements/posts/PSA-2026-0006.html)
and [GitHub's port-forwarding instructions](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace).

Keep the server running while testing. When finished, press Ctrl+C and stop the
Codespace from the GitHub Codespaces dashboard. Closing its browser tab alone
does not immediately stop the Codespace. The preview link is temporary; submit
the GitHub `Final` folder link to Canvas, not the preview address.

## What is in the app?

The first tab is **Overview**, followed by **Explore states**, **Compare models**,
and **Data table**. We use four tabs because the assignment's examples separate
the project overview, visualizations, models, and tabulations.

| Requirement | Where to find it |
| --- | --- |
| At least five reactive widgets | Region selection, distress-range slider, nominal/adjusted income, map measure, cluster count, state highlight, point labels, ranking size, model choice, validation choice, confidence level, D.C. switch, table scope, state search, and table columns. |
| Overview first and at least three tabs | Four navigation tabs; Overview opens first. |
| At least four graphics | Income-distress scatterplot, state map, distress ranking, two-versus-three cluster comparison, model-error bars, actual-versus-predicted plot, held-out residual map, and regression interaction plot. |
| At least one model and an appropriate summary | The expanded OLS model is refitted from the included inputs; the app reports its formula, sample size, R-squared, adjusted R-squared, HC3 coefficients, intervals, p-values, and VIF. |
| Interactive data table | The Data table tab supports sorting and built-in column filters, plus reactive scope, state search, and column controls. CSV download follows the controls above the grid. |

## How the professor's feedback was used

- **VIF:** Calculate each non-intercept design column's VIF using auxiliary
  regressions with an intercept. In the complete sample, income has VIF 3.555
  and RPP has VIF 3.271. The shared information matters, but neither exceeds the
  commonly used warning value of 5. VIF is not a rule for automatically deleting
  a predictor.
- **Confidence shading:** The interaction plot now includes selectable 90%,
  95%, or 99% **pointwise intervals for the fitted conditional mean**, using the
  HC3 coefficient covariance and a t reference. These are not prediction
  intervals for individuals or simultaneous confidence bands.
- **Prediction checks:** Compare actual versus held-out predictions and map
  observed-minus-predicted errors. Positive errors mean distress was
  underestimated. Regional holdout is available as a separate stress test.
- **Both cluster solutions:** Present k=2 and k=3 profiles and distress averages
  side by side. The cluster-count control changes scatterplot colors and cluster
  map shading. Distress never enters cluster fitting or k selection.
- **Nominal versus adjusted income:** Adjusted income equals nominal income
  divided by RPP/100. This changes the descriptive income view; it does not
  secretly refit the saved prediction models or redefine the economic clusters.

## Data and methods

All observations describe **2024**; debt is 2024 Q4. There are 50 states and D.C.
in the source snapshot, and 48 complete modeling jurisdictions. Tennessee lacks
a numeric distress estimate, Connecticut has no debt row for 2024 Q4 in the
original download, and Hawaii's debt range is open-ended. No values are invented
for these cases. Each jurisdiction receives equal weight.

| Variable | Meaning |
| --- | --- |
| `mental_distress_pct` | Percentage of adults reporting at least 14 mentally unhealthy days in the previous 30 days. |
| `per_capita_income` | Annual nominal personal income per person in current dollars, not household wages. |
| `debt_midpoint` | Midpoint of a finite debt-to-income range; 1.50 means approximately 150%. |
| `rpp` | State all-items price level, with the national level equal to 100. |
| `purchasing_power_income` | Nominal income / (RPP/100), a spatial purchasing-power proxy. |
| `mental_ci_low`, `mental_ci_high` | BRFSS survey confidence limits; these are not model confidence intervals. |
| `state_abbr`, `state_fips` | Geographic identifiers used for one-to-one joins. |

Source links:

- [CDC BRFSS Mental Health Indicators](https://data.cdc.gov/Mental-Health/Behavioral-Risk-Factor-Surveillance-System-BRFSS-M/5eh7-pjx8)
- [BEA personal income by state](https://www.bea.gov/data/income-saving/personal-income-by-state)
- [Federal Reserve state household debt](https://www.federalreserve.gov/releases/z1/dataviz/household_debt/state/table/)
- [BEA Regional Price Parities](https://www.bea.gov/data/prices-inflation/regional-price-parities-state-and-metro-area)

`data/source_manifest.json` documents the original source vintages. The large
original raw downloads are not needed by this app and are not included here;
the app uses the frozen, joined Part 2 snapshot. `data/file_checksums.json`
records hashes of the bundled inputs. `www/usa_110m.json` is Plotly's USA map
geometry, downloaded from `https://cdn.plot.ly/un/usa_110m.json`.

The expanded regression is
`distress ~ income_z + debt_z + income_z*debt_z + rpp_z`. Centering and scaling
use the original 48-jurisdiction sample. The D.C. switch refits that same
specification without D.C. while keeping the scaling reference fixed, matching
the Part 2 sensitivity check. Its results do not replace the saved validation
scores. HC3 uses residual degrees of freedom for approximate t intervals.

K-means uses standardized nominal income, debt midpoint, and RPP, seed 422, and
50 initializations. Labels are ordered by average nominal income **within each
solution**. Filters change the displayed members and averages, not the fitted
groups. Silhouette scores are recalculated on startup. Subsample ARI results
come from the Part 2 check (100 samples of 80% of jurisdictions), preserved in
`cluster_diagnostics.csv`.

Validation predictions are saved **held-out** results from Part 2, not training
predictions. For repeated five-fold CV, each state has one held-out prediction
in each of five repeats. Score tables calculate metrics over all 48 predictions
within each repeat and then average the five scores. State plots instead show
the mean prediction across repeats, so their displayed points are not the
objects used to calculate the repeat-averaged RMSE. The geographic task holds
out each complete Census region and pools the 48 resulting predictions.

The original forest uses 400 trees, depth 3, and minimum leaf size 3. The expanded
forest adds RPP and tunes 200-tree forests over depth {2, 3, unrestricted} and
leaf size {3, 5}, inside a three-fold search within each outer training set.
The original forest remains the benchmark: repeated-CV RMSE 1.407 versus 1.482
for the expanded forest. Model complexity was not treated as an improvement
unless held-out performance improved.

## Limits

These data cannot describe an individual person's mental health or establish
causation. They cover one year and a small number of aggregate observations.
BRFSS survey uncertainty is not propagated through the models. Income covers all
residents while distress covers adults. Debt ranges are approximate, RPP is not
a household-specific budget, and HC3 does not resolve spatial correlation.
Random folds can mix similar states. Regional holdout is a stress test, not
independent-year validation. The app is not a medical or financial advice tool.

## Checks and optional rebuild

```bash
python verify_app.py
```

This checks inputs, exclusions, joins to held-out predictions, the regression,
VIF, interval widths, both cluster solutions, and the Part 2 benchmark scores.
`rebuild_validation.py` can regenerate the model-validation and cluster-stability
files from the included inputs; it is intentionally **not** run on app startup
because nested validation can take several minutes.

Implementation documentation:
[Shiny for Python](https://shiny.posit.co/py/docs/get-started.html),
[reactive Plotly widgets](https://shiny.posit.co/py/docs/jupyter-widgets.html),
[interactive DataGrid](https://shiny.posit.co/py/api/core/render.DataGrid.html),
[VIF definition](https://www.statsmodels.org/stable/generated/statsmodels.stats.outliers_influence.variance_inflation_factor.html).

## GitHub and Canvas

Upload the **whole `Final` folder**, with this structure intact, to the Team 6
course repository's **master** branch. The assignment-named source file is
`Team6_Verissimo_Yamamoto_Joshi_Final.py`; `app.py` is its standard launcher.
Do not upload only the ZIP to GitHub. Paste the GitHub link to the `Final` folder
into Canvas. No PDF, Word file, or notebook upload to Canvas is required for this
assignment. GitHub displays the source; it does not run the Python app by itself.
The instructor can download the folder and run the commands above. Ensure
`bismiWSU` can access the repository.
