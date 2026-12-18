"""Plotly figures; every chart accepts data explicitly so it can be tested."""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from analysis import MODEL_LABELS, TARGET, cluster_profiles

GREEN, RUST, BLUE = '#347567', '#BF694F', '#4B78A8'
COLORS = {'C1': RUST, 'C2': BLUE, 'C3': GREEN}
LABELS = {'per_capita_income': 'Nominal income per person ($)',
          'purchasing_power_income': 'RPP-adjusted income per person ($)',
          'mental_distress_pct': 'Frequent mental distress (%)',
          'debt_midpoint': 'Debt-to-income midpoint', 'rpp': 'Price level (U.S. = 100)',
          'cluster_2': 'Two-cluster solution', 'cluster_3': 'Three-cluster solution'}


def style(fig, height=390):
    fig.update_layout(template='plotly_white', height=height,
                      margin=dict(l=45, r=25, t=35, b=55),
                      font=dict(family='Arial, sans-serif', size=12, color='#243b35'),
                      paper_bgcolor='white', plot_bgcolor='white',
                      legend_title_text='', hoverlabel=dict(font_size=12))
    return fig


def empty(message='No states match these filters. Try another region or distress range.'):
    fig = go.Figure()
    fig.add_annotation(text=message, x=.5, y=.5, xref='paper', yref='paper',
                       showarrow=False, font_size=14)
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return style(fig)


def scatter(frame, income='per_capita_income', k=2, labels=False, highlight=''):
    if frame.empty:
        return empty()
    fig = px.scatter(frame, x=income, y=TARGET, color=f'cluster_{k}',
                     color_discrete_map=COLORS, hover_name='state_name',
                     text='state_abbr' if labels else None,
                     custom_data=['state_abbr', 'debt_midpoint', 'rpp'],
                     hover_data={'debt_midpoint': ':.2f', 'rpp': ':.1f'}, labels=LABELS)
    fig.update_traces(marker=dict(size=11, opacity=.85, line=dict(width=.7, color='white')),
                      textposition='top center')
    selected = frame.loc[frame.state_abbr.eq(highlight)]
    if not selected.empty:
        fig.add_trace(go.Scatter(x=selected[income], y=selected[TARGET],
                                 mode='markers' if labels else 'markers+text',
                                 text=None if labels else selected.state_abbr, textposition='bottom center',
                                 marker=dict(size=19, color='rgba(0,0,0,0)',
                                             line=dict(color='#172e28', width=2.5)),
                                 name='Selected state', hoverinfo='skip'))
    fig.update_xaxes(tickprefix='$', tickformat=',.0f')
    return style(fig)


def state_map(all_data, frame, measure=TARGET):
    status = all_data.copy()
    visible = set(frame.state_abbr)
    status['status'] = status.apply(
        lambda r: ('Excluded: '+r.exclusion_reason) if not r.eligible
        else ('Included' if r.state_abbr in visible else 'Outside current filters'), axis=1)
    fig = go.Figure(go.Choropleth(
        locations=status.state_abbr, locationmode='USA-states', z=np.zeros(len(status)),
        colorscale=[[0, '#E3E6E2'], [1, '#E3E6E2']], showscale=False,
        text=status.state_name+'<br>'+status.status, hoverinfo='text',
        marker_line_color='white', marker_line_width=.65,
    ))
    if not frame.empty:
        clustered = measure.startswith('cluster_')
        custom = np.column_stack([frame.state_name, frame[measure].astype(str)])
        if clustered:
            k = int(measure[-1])
            z = frame[measure].str[1:].astype(int)
            palette = [RUST, BLUE, GREEN][:k]
            scale = []
            for i, color in enumerate(palette):
                scale.extend([[i/k, color], [(i+1)/k, color]])
            options = dict(zmin=.5, zmax=k+.5, colorscale=scale,
                           colorbar=dict(title='Cluster', tickvals=list(range(1, k+1)),
                                         ticktext=[f'C{i}' for i in range(1, k+1)]))
            hover = '%{customdata[0]}<br>%{customdata[1]}<extra></extra>'
        else:
            z = frame[measure]
            reference = all_data.loc[all_data.eligible, measure]
            options = dict(zmin=float(reference.min()), zmax=float(reference.max()),
                           colorscale=[[0, '#e5eeea'], [1, GREEN]],
                           colorbar=dict(title='Value', thickness=13))
            fmt = ',.0f' if 'income' in measure else '.2f'
            hover = '%{customdata[0]}<br>'+LABELS[measure]+': %{z:'+fmt+'}<extra></extra>'
        fig.add_trace(go.Choropleth(
            locations=frame.state_abbr, locationmode='USA-states', z=z,
            customdata=custom, hovertemplate=hover,
            marker_line_color='white', marker_line_width=.75, **options))
    fig.update_geos(scope='usa', projection_type='albers usa', showlakes=False,
                    bgcolor='rgba(0,0,0,0)')
    return style(fig, 390).update_layout(margin=dict(l=0, r=10, t=15, b=0))


def ranking(frame, count=12):
    if frame.empty:
        return empty()
    top = frame.nlargest(count, TARGET).sort_values(TARGET)
    fig = px.bar(top, x=TARGET, y='state_name', orientation='h', labels=LABELS,
                 color_discrete_sequence=[GREEN], hover_data={'debt_midpoint': ':.2f'})
    fig.update_xaxes(range=[0, max(21, top[TARGET].max()+1)])
    fig.update_yaxes(title='')
    return style(fig, 440)


def cluster_comparison(frame):
    if frame.empty:
        return empty()
    profiles = cluster_profiles(frame)
    fig = make_subplots(rows=1, cols=2, subplot_titles=['Two clusters', 'Three clusters'],
                        shared_yaxes=True, horizontal_spacing=.14)
    for col, k in enumerate((2, 3), 1):
        group = profiles.loc[profiles.Solution.eq(f'{k} clusters')]
        fig.add_trace(go.Bar(
            x=group.Cluster, y=group.distress,
            marker_color=[COLORS[c] for c in group.Cluster],
            text=[f'{x:.1f}%' for x in group.distress], textposition='outside',
            customdata=np.column_stack([group.n, group.income, group.debt]),
            hovertemplate='%{x}<br>Distress: %{y:.2f}%<br>Jurisdictions: %{customdata[0]}'
                          '<br>Nominal income: $%{customdata[1]:,.0f}'
                          '<br>Debt midpoint: %{customdata[2]:.2f}<extra></extra>',
            showlegend=False), row=1, col=col)
    fig.update_yaxes(range=[0, 22], title_text='Mean distress (%)', row=1, col=1)
    return style(fig, 350)


def performance(scores, selected):
    data = scores.sort_values('RMSE', ascending=False)
    fig = go.Figure(go.Bar(
        x=data.RMSE, y=data.Model.map(MODEL_LABELS), orientation='h',
        marker_color=[GREEN if m == selected else '#ADB9B4' for m in data.Model],
        text=[f'{v:.3f}' for v in data.RMSE], textposition='outside',
        hovertemplate='%{y}<br>Held-out RMSE: %{x:.3f} pp<extra></extra>'))
    fig.update_xaxes(title='Held-out RMSE (percentage points; lower is better)',
                     range=[0, float(scores.RMSE.max())*1.22])
    return style(fig, 360)


def actual_predicted(frame, labels=False):
    fig = px.scatter(frame, x='predicted', y='observed', hover_name='state_name',
                     color_discrete_sequence=[GREEN], text='state_abbr' if labels else None,
                     labels={'predicted': 'Held-out prediction (%)', 'observed': 'Observed distress (%)'})
    limits = [min(frame.predicted.min(), frame.observed.min())-.6,
              max(frame.predicted.max(), frame.observed.max())+.6]
    fig.add_trace(go.Scatter(x=limits, y=limits, mode='lines', line=dict(color='#8A9295', dash='dash'),
                             hoverinfo='skip', showlegend=False))
    fig.update_traces(textposition='top center', selector=dict(mode='markers+text'))
    fig.update_xaxes(range=limits); fig.update_yaxes(range=limits)
    return style(fig, 390)


def residual_map(all_data, predictions):
    fig = go.Figure(go.Choropleth(
        locations=all_data.state_abbr, locationmode='USA-states', z=np.zeros(len(all_data)),
        colorscale=[[0, '#E3E6E2'], [1, '#E3E6E2']], showscale=False,
        text=all_data.state_name+'<br>No held-out prediction', hoverinfo='text',
        marker_line_color='white', marker_line_width=.7))
    limit = max(float(predictions.residual.abs().max()), .1)
    custom = np.column_stack([predictions.state_name, predictions.observed, predictions.predicted])
    fig.add_trace(go.Choropleth(
        locations=predictions.state_abbr, locationmode='USA-states', z=predictions.residual,
        zmin=-limit, zmid=0, zmax=limit,
        colorscale=[[0, BLUE], [.5, '#F5F4EF'], [1, RUST]], customdata=custom,
        colorbar=dict(title='Error (pp)', thickness=13), marker_line_color='white',
        hovertemplate='%{customdata[0]}<br>Observed: %{customdata[1]:.2f}%'
                      '<br>Predicted: %{customdata[2]:.2f}%<br>Observed - predicted: %{z:.2f} pp<extra></extra>'))
    fig.update_geos(scope='usa', projection_type='albers usa', showlakes=False,
                    bgcolor='rgba(0,0,0,0)')
    return style(fig, 390).update_layout(margin=dict(l=0, r=10, t=15, b=0))


def interaction(fit, level=.95):
    curves = fit.curves(level)
    fig = go.Figure()
    for (name, group), color in zip(curves.groupby('Debt percentile', sort=False), [BLUE, GREEN, RUST]):
        rgb = ','.join(str(int(color[i:i+2], 16)) for i in (1, 3, 5))
        fig.add_trace(go.Scatter(x=group.Income, y=group.Lower, mode='lines',
                                 line=dict(width=0), showlegend=False, hoverinfo='skip', legendgroup=name))
        fig.add_trace(go.Scatter(x=group.Income, y=group.Upper, mode='lines',
                                 line=dict(width=0), fill='tonexty', fillcolor=f'rgba({rgb},.10)',
                                 showlegend=False, hoverinfo='skip', legendgroup=name))
        fig.add_trace(go.Scatter(x=group.Income, y=group.Predicted, name='Debt '+name,
                                 legendgroup=name, line=dict(color=color, width=2.3),
                                 customdata=np.column_stack([group.Lower, group.Upper]),
                                 hovertemplate='Income: $%{x:,.0f}<br>Fitted mean: %{y:.2f}%'
                                               '<br>Pointwise interval: [%{customdata[0]:.2f}, %{customdata[1]:.2f}]<extra></extra>'))
    fig.update_xaxes(title='Nominal income per person ($)', tickprefix='$', tickformat=',.0f')
    fig.update_yaxes(title='Fitted mean distress (%)')
    return style(fig, 420).update_layout(legend=dict(orientation='h', y=-.25, x=0),
                                        margin=dict(l=45, r=25, t=20, b=100))
