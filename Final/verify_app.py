"""Fast checks. Run from Final with: python verify_app.py"""

import hashlib
import json
from pathlib import Path
import unittest

import numpy as np

import charts
from analysis import (TARGET, cluster_profiles, filter_states, fit_regression,
                      load_data, load_predictions, performance_table, state_predictions)

BASE = Path(__file__).resolve().parent
ALL, MODEL, STABILITY = load_data(BASE / 'data')
OOF, REGIONAL = load_predictions(BASE / 'data', MODEL)


class ProjectChecks(unittest.TestCase):
    def test_sample_and_income(self):
        self.assertEqual((len(ALL), len(MODEL)), (51, 48))
        self.assertEqual(set(ALL.loc[~ALL.eligible, 'state_abbr']), {'CT', 'HI', 'TN'})
        np.testing.assert_allclose(ALL.purchasing_power_income, ALL.per_capita_income/(ALL.rpp/100))

    def test_original_regression_is_reproduced(self):
        fit = fit_regression(MODEL)
        np.testing.assert_allclose(fit.beta, [15.84110604, -.91382382, .02423211, .11997213, -.01161494], atol=1e-7)
        self.assertAlmostEqual(fit.pvalue[3], .8517295403, places=8)
        self.assertAlmostEqual(fit.r2, .2940020797, places=8)

    def test_dc_sensitivity(self):
        fit = fit_regression(MODEL, False)
        self.assertEqual(len(fit.frame), 47)
        self.assertAlmostEqual(fit.beta[3], .7353964422, places=8)

    def test_vif_and_confidence_intervals(self):
        fit = fit_regression(MODEL)
        vif = fit.vif().set_index('Predictor').VIF
        self.assertAlmostEqual(vif['Income'], 3.555, places=2)
        self.assertAlmostEqual(vif['Price level'], 3.271, places=2)
        narrower, wider = fit.curves(.90), fit.curves(.99)
        np.testing.assert_allclose(narrower.Predicted, wider.Predicted)
        self.assertTrue((wider.Lower < narrower.Lower).all())
        self.assertTrue((wider.Upper > narrower.Upper).all())

    def test_validation_scores(self):
        repeated = performance_table(OOF, REGIONAL).set_index('Model')
        geographic = performance_table(OOF, REGIONAL, 'geographic').set_index('Model')
        self.assertAlmostEqual(repeated.loc['Part 1 forest', 'RMSE'], 1.4071285187, places=8)
        self.assertAlmostEqual(repeated.loc['Updated forest', 'RMSE'], 1.4822388944, places=8)
        self.assertAlmostEqual(geographic.loc['Part 1 forest', 'RMSE'], 1.6199232359, places=8)
        for scheme in ('repeated', 'geographic'):
            states = state_predictions(OOF, REGIONAL, 'Part 1 forest', scheme)
            self.assertEqual(len(states), 48)
            np.testing.assert_allclose(states.residual, states.observed-states.predicted)
            self.assertTrue(states.predictions.eq(5 if scheme == 'repeated' else 1).all())

    def test_clusters_and_filtering(self):
        self.assertEqual(MODEL.cluster_2.value_counts().sort_index().tolist(), [30, 18])
        self.assertEqual(MODEL.cluster_3.value_counts().sort_index().tolist(), [25, 16, 7])
        profiles = cluster_profiles(MODEL)
        self.assertTrue(profiles.groupby('Solution').n.sum().eq(48).all())
        self.assertEqual(len(filter_states(MODEL, ['West'], (12, 21))), 12)
        self.assertTrue(filter_states(MODEL, [], (12, 21)).empty)

    def test_every_chart_including_empty_selections(self):
        scores = performance_table(OOF, REGIONAL)
        predictions = state_predictions(OOF, REGIONAL, 'Part 1 forest')
        figures = [charts.scatter(MODEL), charts.state_map(ALL, MODEL),
                   charts.ranking(MODEL), charts.cluster_comparison(MODEL),
                   charts.performance(scores, 'Part 1 forest'), charts.actual_predicted(predictions),
                   charts.residual_map(ALL, predictions), charts.interaction(fit_regression(MODEL)),
                   charts.scatter(MODEL.iloc[:0]), charts.state_map(ALL, MODEL.iloc[:0]),
                   charts.ranking(MODEL.iloc[:0]), charts.cluster_comparison(MODEL.iloc[:0])]
        for figure in figures:
            self.assertTrue(figure.to_json())
        for measure in [TARGET, 'per_capita_income', 'purchasing_power_income',
                        'debt_midpoint', 'rpp', 'cluster_2', 'cluster_3']:
            self.assertTrue(charts.state_map(ALL, MODEL, measure).to_json())

    def test_bundled_file_hashes(self):
        records = json.loads((BASE / 'data/file_checksums.json').read_text())
        for name, expected in records.items():
            self.assertEqual(hashlib.sha256((BASE/name).read_bytes()).hexdigest(), expected, name)


if __name__ == '__main__':
    unittest.main(verbosity=2)
