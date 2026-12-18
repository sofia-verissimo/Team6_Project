"""DATA 422, Team 6. Run with: shiny run --launch-browser app.py"""

from pathlib import Path

import numpy as np
import pandas as pd
from shiny import App, reactive, render, ui
from shinywidgets import output_widget, render_plotly

import charts
from analysis import (MODEL_LABELS, PREDICTION_MODELS, TARGET, cluster_profiles,
                      filter_states, fit_regression, load_data, load_predictions,
                      performance_table, state_predictions)

BASE = Path(__file__).resolve().parent
ALL, MODEL, STABILITY = load_data(BASE / 'data')
OOF, GEOGRAPHIC = load_predictions(BASE / 'data', MODEL)
REGIONS = ['Northeast', 'Midwest', 'South', 'West']
INCOME = {'nominal': 'per_capita_income', 'adjusted': 'purchasing_power_income'}
STATE_CHOICES = {'': 'No highlighted state', **dict(zip(ALL.state_abbr, ALL.state_name))}
DEFAULT_RANGE = (12.0, 21.0)


def panel(title, output, note=None):
    return ui.card(ui.card_header(title), output,
                   ui.card_footer(note) if note else None, full_screen=True)


def section_heading(number, title, text):
    return ui.div(ui.p(number, class_='eyebrow'), ui.h2(title), ui.p(text, class_='lead-copy'),
                   class_='section-heading')


overview = ui.div(
    ui.div(ui.p('DATA 422 / TEAM 6 / 2024 SNAPSHOT', class_='eyebrow'),
           ui.h1('More income, less distress?'),
           ui.p('A look at income, household debt, and mental health across U.S. states.',
                class_='hero-subtitle'),
           ui.p('Sofia Verissimo, Christine Yamamoto, and Ananay Joshi', class_='byline'),
           class_='hero'),
    ui.layout_columns(
        ui.div(ui.h3('48'), ui.p('complete jurisdictions'),
               ui.tags.small('47 states and Washington, D.C.'), class_='stat-tile'),
        ui.div(ui.h3('1.41 pp'), ui.p('original forest prediction error'),
               ui.tags.small('Mean repeated-CV RMSE; not an individual risk score.'), class_='stat-tile'),
        ui.div(ui.h3('2 or 3?'), ui.p('plausible economic groupings'),
               ui.tags.small('Compare separation, stability, and distress averages.'), class_='stat-tile'),
        col_widths=(4, 4, 4),
    ),
    ui.layout_columns(
        ui.card(ui.card_header('What we wanted to find out'),
                ui.p('We expected higher income to go along with less mental distress. '
                     'We also wanted to know whether debt and higher prices complicate that pattern.'),
                ui.p('Income was useful, but adding more predictors did not automatically improve '
                     'predictions. The simple two-input forest stayed ahead of the tuned, expanded version.'),
                ui.input_action_button('start_explore', 'Explore the states', class_='btn-primary'),
                ui.input_action_button('start_models', 'Check the models', class_='btn-outline-secondary')),
        ui.div(ui.h3('A state is not a person.'),
               ui.p('These are state-level associations, not evidence that a particular income '
                    'causes a particular person\'s mental health outcome.'),
               ui.p('The outcome is the percentage of adults reporting at least 14 mentally '
                    'unhealthy days in the last 30 days. It is not a diagnosis or a count of deaths.'),
               class_='important-note'), col_widths=(7, 5),
    ),
    ui.card(ui.card_header('Four sources, one common year'),
            ui.p('All modeled measures refer to 2024. Debt is measured in Q4. We join state '
                 'abbreviations and FIPS codes one-to-one and give each jurisdiction equal weight.'),
            ui.tags.ul(
                ui.tags.li(ui.tags.a('CDC BRFSS: frequent mental distress',
                    href='https://data.cdc.gov/Mental-Health/Behavioral-Risk-Factor-Surveillance-System-BRFSS-M/5eh7-pjx8', target='_blank')),
                ui.tags.li(ui.tags.a('BEA: personal income by state',
                    href='https://www.bea.gov/data/income-saving/personal-income-by-state', target='_blank')),
                ui.tags.li(ui.tags.a('Federal Reserve: household debt-to-income ranges',
                    href='https://www.federalreserve.gov/releases/z1/dataviz/household_debt/state/table/', target='_blank')),
                ui.tags.li(ui.tags.a('BEA: Regional Price Parities (RPP)',
                    href='https://www.bea.gov/data/prices-inflation/regional-price-parities-state-and-metro-area', target='_blank')),
            ),
            ui.p('The source snapshot covers 50 states and D.C. Tennessee has no numeric distress '
                 'estimate, Connecticut has no 2024 Q4 debt row in the original download, and '
                 'Hawaii has an open-ended debt range. These three remain visible in the full data '
                 'table but are excluded from all model fitting.'),
            ui.p('Debt values are finite-range midpoints, not exact ratios. A midpoint of 1.50 '
                 'means approximately 150% debt-to-income. RPP-adjusted income is nominal income '
                 'divided by RPP/100: a spatial purchasing-power comparison, not a time-series inflation adjustment.'),
            ui.p('The app includes local input files and saved Part 2 validation predictions. '
                 'It refits the regression and economic clusters from the included inputs. '
                 'No live source download, API key, or account is needed to open the app.'),
    ),
    class_='page-content',
)

explore = ui.layout_sidebar(
    ui.sidebar(
        ui.h4('Choose your view'),
        ui.input_checkbox_group('regions', 'Census regions', choices=REGIONS, selected=REGIONS),
        ui.input_slider('distress_range', 'Distress range (%)', min=12, max=21,
                        value=DEFAULT_RANGE, step=.1),
        ui.input_radio_buttons('income_mode', 'Income basis',
                                choices={'nominal': 'Nominal income', 'adjusted': 'Adjusted for state prices'},
                                selected='nominal'),
        ui.input_select('map_measure', 'Map shading', choices={
            'mental_distress_pct': 'Mental distress', 'income': 'Selected income basis',
            'debt_midpoint': 'Debt-to-income midpoint', 'rpp': 'State price level',
            'clusters': 'Economic clusters'}, selected='mental_distress_pct'),
        ui.input_radio_buttons('clusters_k', 'Economic groups', choices={'2': '2 clusters', '3': '3 clusters'},
                                selected='2', inline=True),
        ui.input_selectize('highlight', 'Highlight a state', choices=STATE_CHOICES, selected=''),
        ui.input_checkbox('state_labels', 'Label scatterplot points', value=False),
        ui.input_slider('rank_n', 'States in the ranking', min=5, max=25, value=12, step=1),
        ui.input_action_button('reset_filters', 'Reset this view', class_='btn-outline-secondary'),
        ui.p('Filters change this tab and the filtered data table. Model validation always uses '
             'the fixed 48-jurisdiction project sample.', class_='small-note'),
        width=285,
    ),
    ui.div(
        section_heading('01 / EXPLORE', 'The overall pattern, and the exceptions',
                        'Switch the income basis, select regions, or highlight a state. Hover over charts for exact values.'),
        ui.output_ui('selection_summary'),
        ui.layout_columns(
            panel('Income and mental distress', output_widget('income_scatter'),
                  'Each point is one jurisdiction. Colors show economic clusters, fitted without mental distress.'),
            panel('State-level view', output_widget('explore_map'),
                  'Gray areas are excluded or outside the current filters. Map colors use the full-sample scale.'),
            col_widths=(6, 6),
        ),
        ui.output_ui('state_detail'),
        ui.layout_columns(
            panel('Where distress is highest in this selection', output_widget('state_ranking'),
                  'Unweighted state percentages; bars start at zero.'),
            panel('Two groups or three? A side-by-side check', output_widget('cluster_plot'),
                  'Clusters use nominal income, debt, and price levels only. Filters change displayed averages, not group assignments.'),
            col_widths=(6, 6),
        ),
        ui.card(ui.card_header('Compare the economic profiles'),
                ui.output_data_frame('cluster_table'),
                ui.p('C1, C2, and C3 are numbered by increasing average nominal income within each solution. '
                     'A C2 label in one solution is not necessarily the same collection of states as C2 in the other.'),
                ui.p('On the complete sample, k=2 has silhouette 0.373 and median subsample ARI 0.686; '
                     'k=3 has silhouette 0.369 and median ARI 0.854. Two groups separate slightly better; '
                     'three are more stable under the Part 2 subsampling check. Neither is a uniquely correct answer.')),
        class_='page-content',
    ),
)

models = ui.div(
    section_heading('02 / MODELS', 'A useful model should work on held-out states',
                    'Compare the original models with the expanded versions. All scores below come from the saved Part 2 validation runs.'),
    ui.layout_columns(
        ui.input_select('prediction_model', 'Prediction model', choices=PREDICTION_MODELS, selected='Part 1 forest'),
        ui.input_select('validation', 'Validation task', choices={
            'repeated': 'Repeated 5-fold CV (5 repeats)', 'geographic': 'Hold out an entire Census region'},
            selected='repeated'),
        ui.input_checkbox('prediction_labels', 'Label actual-versus-predicted points', False),
        col_widths=(5, 5, 2),
    ),
    ui.output_ui('prediction_summary'),
    ui.layout_columns(
        panel('Prediction error across models', output_widget('performance_plot'),
              'Lower RMSE is better. The green bar marks the selected model, not necessarily the best model.'),
        ui.card(ui.card_header('Model comparison'), ui.output_data_frame('performance_grid'),
                ui.p('RMSE and MAE are percentage points. R-squared can be negative on held-out data.'),
                class_='comparison-card'), col_widths=(6, 6),
    ),
    ui.layout_columns(
        panel('Actual versus predicted', output_widget('prediction_plot'),
              'The dashed line is perfect agreement. These are held-out predictions, not training-set fitted values.'),
        panel('Where predictions miss', output_widget('prediction_map'),
              'Error = observed minus predicted. Rust means the model underestimated distress; blue means it overestimated it.'),
        col_widths=(6, 6),
    ),
    ui.output_ui('validation_note'),
    ui.hr(),
    section_heading('REGRESSION CHECK', 'How uncertain is the income-debt interaction?',
                    'This separate diagnostic refits the expanded regression, even when a forest is selected above.'),
    ui.layout_columns(
        ui.input_select('confidence', 'Pointwise confidence level',
                         choices={'0.90': '90%', '0.95': '95%', '0.99': '99%'}, selected='0.95'),
        ui.input_checkbox('include_dc', 'Include D.C. in the regression sensitivity check', True),
        col_widths=(5, 7),
    ),
    ui.output_ui('regression_summary'),
    panel('Income slopes with HC3 uncertainty', output_widget('interaction_plot'),
          'Shading is a pointwise interval for the fitted mean, not an individual prediction interval or a simultaneous band. '
          'Income spans the sample 5th-95th percentiles; price level is held at the original full-sample mean.'),
    ui.layout_columns(
        ui.card(ui.card_header('Expanded regression coefficients'), ui.output_data_frame('coefficient_grid'),
                ui.p('Standardized income and debt, their interaction, and standardized RPP. '
                     'Slopes are percentage points. HC3 uses a t reference with residual degrees of freedom.')),
        ui.card(ui.card_header('Multicollinearity check: VIF'), ui.output_data_frame('vif_grid'),
                ui.p('Each VIF compares one design column with the other columns, including the interaction. '
                     'Larger values indicate more collinearity; a cutoff such as 5 is a guide, not an automatic deletion rule.')),
        col_widths=(8, 4),
    ),
    ui.p('The D.C. switch affects only this regression check. It does not silently change the saved '
         'validation sample or any forest scores. HC3 does not correct spatial dependence, survey '
         'measurement error, or omitted variables. Debt midpoints remain approximate.', class_='small-note'),
    class_='page-content',
)

DATA_COLUMNS = {
    'per_capita_income': 'Nominal income ($)', 'purchasing_power_income': 'Adjusted income ($)',
    'mental_distress_pct': 'Distress (%)', 'debt_midpoint': 'Debt midpoint', 'rpp': 'RPP',
    'cluster_2': 'Cluster (k=2)', 'cluster_3': 'Cluster (k=3)',
    'mental_ci_low': 'BRFSS CI lower', 'mental_ci_high': 'BRFSS CI upper',
    'exclusion_reason': 'Exclusion reason',
}
data_panel = ui.div(
    section_heading('03 / DATA', 'The observations behind the charts',
                    'Sort column headers, use the table filters, or search for a state. The source files are included with the app.'),
    ui.layout_columns(
        ui.input_radio_buttons('table_scope', 'Rows to show', choices={
            'filtered': 'Current Explore selection', 'all': 'All 51, including excluded jurisdictions'},
            selected='filtered'),
        ui.input_text('state_search', 'Find a state', placeholder='For example: Washington or WA'),
        ui.download_button('download_data', 'Download these rows'),
        col_widths=(5, 5, 2),
    ),
    ui.input_checkbox_group('table_columns', 'Additional columns', choices=DATA_COLUMNS,
                            selected=['per_capita_income', 'purchasing_power_income', TARGET,
                                      'debt_midpoint', 'rpp', 'exclusion_reason'], inline=True),
    ui.output_text('table_count'),
    ui.card(ui.output_data_frame('data_grid')),
    ui.p('State names, abbreviations, and regions always remain visible. Choosing all 51 rows '
         'overrides the Explore filters so missing and excluded observations can be inspected. '
         'The downloaded CSV follows the scope, state search, and column controls above; '
         'temporary filters entered inside the grid do not change the download.'),
    ui.card(ui.card_header('Read the units before comparing values'),
            ui.tags.ul(
                ui.tags.li('Income: annual personal income per person, not household wages or disposable income.'),
                ui.tags.li('Distress: percentage of adults reporting 14 or more mentally unhealthy days; BRFSS CI columns are survey intervals.'),
                ui.tags.li('Debt: a midpoint of a published range. Missing or open-ended ranges are not filled in.'),
                ui.tags.li('RPP: national price level = 100. Adjusted income = nominal income / (RPP / 100).'),
                ui.tags.li('Clusters: economic descriptions, not categories of individual mental illness.'),
            )),
    class_='page-content',
)

# Local map geometry is cached before Plotly loads, so maps need no CDN request.
map_geometry = (BASE / 'www/usa_110m.json').read_text()
app_ui = ui.page_navbar(
    ui.head_content(
        ui.include_css(BASE / 'www/styles.css'),
        ui.tags.script(ui.HTML('window.PlotlyGeoAssets={topojson:{usa_110m:'+map_geometry+'}};')),
    ),
    ui.nav_panel('Overview', overview, value='overview'),
    ui.nav_panel('Explore states', explore, value='explore'),
    ui.nav_panel('Compare models', models, value='models'),
    ui.nav_panel('Data table', data_panel, value='data'),
    title=ui.tags.span('Income & Mental Health', class_='brand'),
    id='section', selected='overview',
    footer=ui.div('Team 6 / DATA 422 / State-level patterns, not individual predictions.', class_='site-footer'),
    window_title='Team 6 | Income & Mental Health',
)


def server(input, output, session):
    @reactive.effect
    @reactive.event(input.start_explore)
    def go_explore():
        ui.update_navset('section', selected='explore')

    @reactive.effect
    @reactive.event(input.start_models)
    def go_models():
        ui.update_navset('section', selected='models')

    @reactive.effect
    @reactive.event(input.reset_filters)
    def reset_view():
        ui.update_checkbox_group('regions', selected=REGIONS)
        ui.update_slider('distress_range', value=DEFAULT_RANGE)
        ui.update_radio_buttons('income_mode', selected='nominal')
        ui.update_select('map_measure', selected=TARGET)
        ui.update_radio_buttons('clusters_k', selected='2')
        ui.update_selectize('highlight', selected='')
        ui.update_checkbox('state_labels', value=False)
        ui.update_slider('rank_n', value=12)

    @reactive.calc
    def selected_data():
        return filter_states(MODEL, input.regions() or [], input.distress_range())

    @reactive.calc
    def scores():
        return performance_table(OOF, GEOGRAPHIC, input.validation())

    @reactive.calc
    def predictions():
        return state_predictions(OOF, GEOGRAPHIC, input.prediction_model(), input.validation())

    @reactive.calc
    def regression():
        return fit_regression(MODEL, input.include_dc())

    @render.ui
    def selection_summary():
        frame = selected_data()
        if frame.empty:
            return ui.div('No states match. Reset the view or widen the filters.', class_='status-strip')
        return ui.div(ui.strong(f'{len(frame)} jurisdictions shown'),
                      f' / Mean distress {frame[TARGET].mean():.2f}% / '
                      f'Income shown as {"nominal" if input.income_mode()=="nominal" else "RPP-adjusted"}. '
                      'Each state counts equally.', class_='status-strip')

    @render_plotly
    def income_scatter():
        return charts.scatter(selected_data(), INCOME[input.income_mode()], int(input.clusters_k()),
                              input.state_labels(), input.highlight())

    @render_plotly
    def explore_map():
        measure = input.map_measure()
        if measure == 'income':
            measure = INCOME[input.income_mode()]
        elif measure == 'clusters':
            measure = 'cluster_'+input.clusters_k()
        return charts.state_map(ALL, selected_data(), measure)

    @render_plotly
    def state_ranking():
        return charts.ranking(selected_data(), int(input.rank_n()))

    @render_plotly
    def cluster_plot():
        return charts.cluster_comparison(selected_data())

    @render.data_frame
    def cluster_table():
        frame = cluster_profiles(selected_data()).rename(columns={
            'income': 'Nominal income ($)', 'adjusted_income': 'Adjusted income ($)',
            'debt': 'Debt midpoint', 'price_level': 'RPP', 'distress': 'Distress (%)'})
        return render.DataGrid(frame.round(2), width='100%', height=250, filters=True)

    @render.ui
    def state_detail():
        abbreviation = input.highlight()
        if not abbreviation:
            return ui.div('Try highlighting Oregon: a higher-income state with relatively high distress.', class_='small-note')
        row = ALL.loc[ALL.state_abbr.eq(abbreviation)].iloc[0]
        if not row.eligible:
            return ui.div(ui.strong(row.state_name+': '), row.exclusion_reason, class_='status-strip')
        outside = ' Outside current filters.' if abbreviation not in set(selected_data().state_abbr) else ''
        return ui.div(ui.strong(row.state_name+': '),
                      f'{row[TARGET]:.1f}% distress; nominal income ${row.per_capita_income:,.0f}; '
                      f'adjusted income ${row.purchasing_power_income:,.0f}; debt midpoint {row.debt_midpoint:.2f}.'+outside,
                      class_='status-strip')

    @render.ui
    def prediction_summary():
        name = input.prediction_model()
        row = scores().loc[lambda f: f.Model.eq(name)].iloc[0]
        descriptions = {
            'Part 1 forest': '400 trees, maximum depth 3, minimum leaf size 3; income and debt.',
            'Updated forest': '200 trees; income, debt, and RPP; depth and leaf size selected inside training folds.',
            'Part 1 linear': 'Additive multiple regression using income and debt.',
            'Interaction + RPP': 'Regression with income, debt, their interaction, and RPP.',
        }
        return ui.div(ui.strong(MODEL_LABELS[name]+f': RMSE {row.RMSE:.3f} pp. '),
                      descriptions[name]+' Evaluation includes 48 jurisdictions. '
                      'The original forest remains the lowest-error model in both saved validation tasks.',
                      class_='status-strip')

    @render_plotly
    def performance_plot():
        return charts.performance(scores(), input.prediction_model())

    @render.data_frame
    def performance_grid():
        table = scores().copy()
        table['Model'] = table.Model.map(MODEL_LABELS)
        return render.DataGrid(table.round(3), width='100%', height=300)

    @render_plotly
    def prediction_plot():
        return charts.actual_predicted(predictions(), input.prediction_labels())

    @render_plotly
    def prediction_map():
        return charts.residual_map(ALL, predictions())

    @render.ui
    def validation_note():
        if input.validation() == 'repeated':
            text = ('Every state has one held-out prediction in each of five repeats. The two state-level plots '
                    'average those five predictions, giving one point or error per state. The score table instead '
                    'calculates metrics within each full repeat and averages them; RMSE SD describes the five '
                    'repeat-level errors, not a confidence interval. Tuning of the expanded forest is nested '
                    'inside each outer training fold. These are not independent-year tests.')
        else:
            text = ('Each state is predicted when its entire Census region is held out. Tuning uses only the '
                    'remaining regions. Scores pool the 48 held-out predictions. This is a geographic transfer '
                    'stress test, not a test of an independent year or a formal spatial-dependence analysis.')
        return ui.div(text, class_='method-note')

    @render.ui
    def regression_summary():
        fit = regression()
        return ui.div(ui.strong(f'Expanded OLS: n={len(fit.frame)}, R²={fit.r2:.3f}, adjusted R²={fit.adjusted_r2:.3f}. '),
                      f'Income-debt interaction = {fit.beta[3]:.3f}; HC3 p={fit.pvalue[3]:.3f}. '
                      'The interaction remains uncertain. Confidence shading widens when uncertainty is shown.',
                      class_='status-strip')

    @render_plotly
    def interaction_plot():
        return charts.interaction(regression(), float(input.confidence()))

    @render.data_frame
    def coefficient_grid():
        table = regression().coefficients(float(input.confidence())).round(4)
        table['HC3 p'] = regression().pvalue
        table['HC3 p'] = table['HC3 p'].map(lambda value: '<0.001' if value < .001 else f'{value:.3f}')
        return render.DataGrid(table, width='100%', height=255)

    @render.data_frame
    def vif_grid():
        return render.DataGrid(regression().vif().round(3), width='100%', height=255)

    @reactive.calc
    def table_rows():
        frame = ALL.copy() if input.table_scope() == 'all' else selected_data().copy()
        search = input.state_search().strip()
        if search:
            frame = frame.loc[frame.state_name.str.contains(search, case=False, regex=False) |
                              frame.state_abbr.str.contains(search, case=False, regex=False)]
        columns = ['state_name', 'state_abbr', 'census_region'] + list(input.table_columns() or [])
        return frame[columns].rename(columns={'state_name': 'State', 'state_abbr': 'Abbreviation',
                                              'census_region': 'Region', **DATA_COLUMNS})

    @render.data_frame
    def data_grid():
        return render.DataGrid(table_rows().round(2), filters=True, selection_mode='row',
                               width='100%', height=520, summary=True)

    @render.text
    def table_count():
        return f'{len(table_rows())} rows before any filters entered inside the table.'

    @render.download(filename='Team6_state_data_2024.csv')
    def download_data():
        yield table_rows().to_csv(index=False)


app = App(app_ui, server, static_assets={'/assets': BASE / 'www'})
