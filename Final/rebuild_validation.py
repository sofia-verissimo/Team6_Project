"""Optional regeneration of Part 2 caches. Never runs during app startup.

Default output is ./rebuilt, preserving the submitted snapshot. Use
python rebuild_validation.py --quick-check for a single-fold reproducibility check.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.model_selection import GridSearchCV, KFold, RepeatedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from analysis import FEATURES, SEED, TARGET, load_data

BASE = Path(__file__).resolve().parent


def add_interaction(values):
    return np.column_stack([values[:, 0], values[:, 1], values[:, 0]*values[:, 1], values[:, 2:]])


def linear(interaction=False):
    steps = [('scale', StandardScaler())]
    if interaction:
        steps.append(('interaction', FunctionTransformer(add_interaction, validate=False)))
    return Pipeline(steps+[('regression', LinearRegression())])


def forest():
    return RandomForestRegressor(n_estimators=400, max_depth=3, min_samples_leaf=3,
                                  random_state=SEED, n_jobs=1)


def tuned(seed):
    return GridSearchCV(RandomForestRegressor(n_estimators=200, random_state=SEED, n_jobs=1),
                        {'max_depth': [2, 3, None], 'min_samples_leaf': [3, 5]},
                        cv=KFold(3, shuffle=True, random_state=seed),
                        scoring='neg_root_mean_squared_error', n_jobs=1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, default=BASE/'rebuilt')
    parser.add_argument('--quick-check', action='store_true')
    args = parser.parse_args()
    _, model, _ = load_data(BASE/'data')
    x, y = model[FEATURES], model[TARGET].to_numpy()
    splits = list(RepeatedKFold(n_splits=5, n_repeats=5, random_state=SEED).split(x))
    if args.quick_check:
        train, test = splits[0]
        predicted = forest().fit(x.iloc[train, :2], y[train]).predict(x.iloc[test, :2])
        saved = pd.read_csv(BASE/'data/heldout_predictions.csv')
        saved = saved.loc[saved.model.eq('Part 1 forest') & saved.repeat.eq(0) & saved.fold.eq(0)]
        np.testing.assert_array_equal(saved.row, test)
        np.testing.assert_allclose(saved.predicted, predicted, atol=1e-10)
        print('Original-forest first-fold predictions match the submitted cache.')
        return
    args.output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for split, (train, test) in enumerate(splits):
        candidates = [('Mean baseline', DummyRegressor(), FEATURES),
                      ('Part 1 linear', linear(), FEATURES[:2]),
                      ('Interaction linear', linear(True), FEATURES[:2]),
                      ('Interaction + RPP', linear(True), FEATURES),
                      ('Part 1 forest', forest(), FEATURES[:2]),
                      ('Updated forest', tuned(SEED+split), FEATURES)]
        for name, estimator, cols in candidates:
            estimator.fit(x.iloc[train][cols], y[train])
            prediction = estimator.predict(x.iloc[test][cols])
            rows.extend(dict(model=name, repeat=split//5, fold=split%5, row=int(index),
                             observed=float(y[index]), predicted=float(value))
                        for index, value in zip(test, prediction))
        print(f'Finished outer split {split+1}/25', flush=True)
    pd.DataFrame(rows).to_csv(args.output_dir/'heldout_predictions.csv', index=False)
    rows = []
    for region in sorted(model.census_region.unique()):
        train = np.flatnonzero(model.census_region.ne(region))
        test = np.flatnonzero(model.census_region.eq(region))
        for name, estimator, cols in [('Part 1 linear', linear(), FEATURES[:2]),
                                      ('Interaction + RPP', linear(True), FEATURES),
                                      ('Part 1 forest', forest(), FEATURES[:2]),
                                      ('Updated forest', tuned(SEED), FEATURES)]:
            estimator.fit(x.iloc[train][cols], y[train])
            rows.extend(dict(Model=name, region=region, row=int(index), observed=float(y[index]), predicted=float(value))
                        for index, value in zip(test, estimator.predict(x.iloc[test][cols])))
    pd.DataFrame(rows).to_csv(args.output_dir/'region_holdout_predictions.csv', index=False)
    scaled = StandardScaler().fit_transform(x)
    rows = []
    for k in range(2, 7):
        fit = KMeans(n_clusters=k, n_init=50, random_state=SEED).fit(scaled)
        stability = []
        for sample in range(100):
            indices = np.random.default_rng(SEED+sample).choice(len(x), size=int(.8*len(x)), replace=False)
            scaler = StandardScaler().fit(x.iloc[indices])
            trial = KMeans(n_clusters=k, n_init=20, random_state=SEED+sample).fit(scaler.transform(x.iloc[indices]))
            stability.append(adjusted_rand_score(fit.labels_, trial.predict(scaler.transform(x))))
        rows.append({'k': k, 'Silhouette': silhouette_score(scaled, fit.labels_),
                     'Median ARI': np.median(stability), 'ARI 10th': np.percentile(stability, 10),
                     'ARI 90th': np.percentile(stability, 90)})
    pd.DataFrame(rows).to_csv(args.output_dir/'cluster_diagnostics.csv', index=False)
    print('Saved rebuilt results to', args.output_dir)


if __name__ == '__main__':
    main()
