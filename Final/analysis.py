"""Small, reproducible calculations used by the Team 6 Shiny app."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, silhouette_score
from sklearn.preprocessing import StandardScaler

SEED = 422
FEATURES = ['per_capita_income', 'debt_midpoint', 'rpp']
TARGET = 'mental_distress_pct'
MODEL_LABELS = {
    'Part 1 forest': 'Original forest',
    'Updated forest': 'Tuned forest + prices',
    'Part 1 linear': 'Additive regression',
    'Interaction + RPP': 'Interaction + prices',
    'Interaction linear': 'Interaction regression',
    'Mean baseline': 'Mean-only baseline',
}
PREDICTION_MODELS = {k: MODEL_LABELS[k] for k in [
    'Part 1 forest', 'Updated forest', 'Part 1 linear', 'Interaction + RPP'
]}


def load_data(folder: Path):
    data = pd.read_csv(folder / 'state_inputs_2024.csv', dtype={'state_fips': str})
    data['state_fips'] = data.state_fips.str.zfill(2)
    data['exclusion_reason'] = data.exclusion_reason.fillna('')
    data['eligible'] = data[FEATURES + [TARGET]].notna().all(axis=1)
    data['purchasing_power_income'] = data.per_capita_income / (data.rpp / 100)
    assert len(data) == 51 and data.state_abbr.is_unique
    model = data.loc[data.eligible].copy().reset_index(drop=True)
    assert len(model) == 48
    assert set(data.loc[~data.eligible, 'state_abbr']) == {'CT', 'HI', 'TN'}

    scaled = StandardScaler().fit_transform(model[FEATURES])
    diagnostics = []
    for k in (2, 3):
        fit = KMeans(n_clusters=k, n_init=50, random_state=SEED).fit(scaled)
        ordered = model.assign(raw=fit.labels_).groupby('raw').per_capita_income.mean().sort_values()
        names = {raw: f'C{i+1}' for i, raw in enumerate(ordered.index)}
        model[f'cluster_{k}'] = [names[label] for label in fit.labels_]
        diagnostics.append({'k': k, 'Silhouette': silhouette_score(scaled, fit.labels_)})
    cluster_cols = model[['state_abbr', 'cluster_2', 'cluster_3']]
    data = data.merge(cluster_cols, on='state_abbr', how='left', validate='one_to_one')
    for col in ['cluster_2', 'cluster_3']:
        data[col] = data[col].fillna('Excluded')
    stability = pd.read_csv(folder / 'cluster_diagnostics.csv')
    for row in diagnostics:
        saved = stability.loc[stability.k.eq(row['k']), 'Silhouette'].iloc[0]
        assert np.isclose(row['Silhouette'], saved, atol=1e-8)
    return data, model, stability


def load_predictions(folder: Path, model: pd.DataFrame):
    keys = model.reset_index(names='row')[['row', 'state_abbr', 'state_name', 'census_region']]
    oof = pd.read_csv(folder / 'heldout_predictions.csv').rename(columns={'model': 'Model'})
    geographic = pd.read_csv(folder / 'region_holdout_predictions.csv')
    for frame in [oof, geographic]:
        assert frame.row.between(0, len(model)-1).all()
        assert np.allclose(frame.observed, model.iloc[frame.row][TARGET])
    oof = oof.merge(keys, on='row', validate='many_to_one')
    geographic = geographic.merge(keys, on='row', validate='many_to_one')
    assert len(oof) == 1440 and len(geographic) == 192
    assert oof.groupby(['Model', 'repeat']).size().eq(48).all()
    return oof, geographic


def performance_table(oof, geographic, scheme='repeated'):
    rows = []
    if scheme == 'repeated':
        for name, group in oof.groupby('Model'):
            scores = []
            for _, repeat in group.groupby('repeat'):
                scores.append([
                    np.sqrt(mean_squared_error(repeat.observed, repeat.predicted)),
                    mean_absolute_error(repeat.observed, repeat.predicted),
                    r2_score(repeat.observed, repeat.predicted),
                ])
            values = np.array(scores)
            rows.append({'Model': name, 'RMSE': values[:, 0].mean(),
                         'RMSE SD': values[:, 0].std(ddof=1),
                         'MAE': values[:, 1].mean(), 'R2': values[:, 2].mean()})
    else:
        for name, group in geographic.groupby('Model'):
            rows.append({'Model': name,
                         'RMSE': np.sqrt(mean_squared_error(group.observed, group.predicted)),
                         'MAE': mean_absolute_error(group.observed, group.predicted),
                         'R2': r2_score(group.observed, group.predicted)})
    return pd.DataFrame(rows).sort_values('RMSE').reset_index(drop=True)


def state_predictions(oof, geographic, name, scheme='repeated'):
    source = oof if scheme == 'repeated' else geographic
    group = source.loc[source.Model.eq(name)]
    result = group.groupby(['state_abbr', 'state_name', 'census_region'], as_index=False).agg(
        observed=('observed', 'first'), predicted=('predicted', 'mean'),
        predictions=('predicted', 'size'),
    )
    result['residual'] = result.observed - result.predicted
    assert len(result) == 48
    return result


@dataclass
class Regression:
    frame: pd.DataFrame
    design: np.ndarray
    beta: np.ndarray
    covariance: np.ndarray
    pvalue: np.ndarray
    r2: float
    adjusted_r2: float
    leverage: np.ndarray
    cook: np.ndarray
    mean: pd.Series
    scale: pd.Series

    @property
    def df(self):
        return len(self.frame) - self.design.shape[1]

    def coefficients(self, level=.95):
        se = np.sqrt(np.diag(self.covariance))
        critical = stats.t.ppf((1+level)/2, self.df)
        return pd.DataFrame({
            'Term': ['Intercept', 'Income', 'Debt', 'Income x debt', 'Price level'],
            'Estimate': self.beta, 'HC3 SE': se,
            'Lower': self.beta-critical*se, 'Upper': self.beta+critical*se,
            'HC3 p': self.pvalue,
        })

    def vif(self):
        rows = []
        for index, term in enumerate(['Income', 'Debt', 'Income x debt', 'Price level'], 1):
            response = self.design[:, index]
            other = np.delete(self.design, index, axis=1)
            fitted = other @ np.linalg.lstsq(other, response, rcond=None)[0]
            auxiliary_r2 = 1 - np.sum((response-fitted)**2)/np.sum((response-response.mean())**2)
            rows.append({'Predictor': term, 'VIF': 1/(1-auxiliary_r2)})
        return pd.DataFrame(rows)

    def curves(self, level=.95):
        # Pointwise uncertainty for the fitted conditional mean, not prediction intervals.
        incomes = np.linspace(*self.frame.per_capita_income.quantile([.05, .95]), 100)
        income_z = (incomes-self.mean.per_capita_income)/self.scale.per_capita_income
        rows = []
        for percentile in (25, 50, 75):
            debt = np.percentile(self.frame.debt_midpoint, percentile)
            debt_z = (debt-self.mean.debt_midpoint)/self.scale.debt_midpoint
            design = np.column_stack([
                np.ones(len(incomes)), income_z, np.repeat(debt_z, len(incomes)),
                income_z*debt_z, np.zeros(len(incomes)),
            ])
            fitted = design @ self.beta
            se = np.sqrt(np.maximum(np.einsum('ij,jk,ik->i', design, self.covariance, design), 0))
            half = stats.t.ppf((1+level)/2, self.df)*se
            rows.append(pd.DataFrame({'Income': incomes, 'Predicted': fitted,
                                     'Lower': fitted-half, 'Upper': fitted+half,
                                     'Debt percentile': f'P{percentile} ({debt:.2f})'}))
        return pd.concat(rows, ignore_index=True)


def fit_regression(model, include_dc=True):
    # Keep the Part 2 scaling reference fixed for a like-for-like D.C. sensitivity check.
    mean, scale = model[FEATURES].mean(), model[FEATURES].std(ddof=0)
    frame = model.copy() if include_dc else model.loc[model.state_abbr.ne('DC')].copy()
    z = (frame[FEATURES]-mean)/scale
    design = np.column_stack([np.ones(len(z)), z.iloc[:, 0], z.iloc[:, 1],
                              z.iloc[:, 0]*z.iloc[:, 1], z.iloc[:, 2]])
    response = frame[TARGET].to_numpy()
    bread = np.linalg.inv(design.T @ design)
    beta = bread @ design.T @ response
    residual = response-design @ beta
    leverage = np.einsum('ij,jk,ik->i', design, bread, design)
    weight = (residual/(1-leverage))**2
    covariance = bread @ (design.T @ (design*weight[:, None])) @ bread
    df = len(frame)-design.shape[1]
    se = np.sqrt(np.diag(covariance))
    pvalue = 2*stats.t.sf(np.abs(beta/se), df)
    sse = residual @ residual
    r2 = float(1-sse/np.sum((response-response.mean())**2))
    adjusted = 1-(1-r2)*(len(frame)-1)/df
    cook = residual**2/(design.shape[1]*(sse/df))*leverage/(1-leverage)**2
    return Regression(frame, design, beta, covariance, pvalue, r2, adjusted,
                      leverage, cook, mean, scale)


def filter_states(model, regions, distress_range):
    return model.loc[model.census_region.isin(regions) &
                     model[TARGET].between(*distress_range)].copy()


def cluster_profiles(frame):
    rows = []
    for k in (2, 3):
        profile = frame.groupby(f'cluster_{k}').agg(
            n=('state_abbr', 'size'), income=('per_capita_income', 'mean'),
            adjusted_income=('purchasing_power_income', 'mean'),
            debt=('debt_midpoint', 'mean'), price_level=('rpp', 'mean'),
            distress=(TARGET, 'mean'),
        ).reset_index(names='Cluster')
        profile.insert(0, 'Solution', f'{k} clusters')
        rows.append(profile)
    return pd.concat(rows, ignore_index=True)
