# Modulos/callback.py
# Navegación por URL (un único Output) + router de páginas con tus IDs reales

import mysql.connector
import pandas as pd
from urllib.parse import urlencode, urlparse, parse_qs

from dash import Input, Output, State, ctx
import plotly.express as px
import plotly.graph_objects as go
import plotly.subplots as sp

from Modulos.layout import layout_inicio, layout_for_campaing_analysis, layout_campañas

# ──────────────────────────────────────────────────────────────────────────────
# DB
# ──────────────────────────────────────────────────────────────────────────────
conexion = mysql.connector.connect(
    host="localhost",
    port=3307,
    user="aduser",
    password="adpass",
    database="ad_campaign"
)

def get_data_from_db(con):
    df_events = pd.read_sql("SELECT * FROM ad_events", con)
    df_ads = pd.read_sql("SELECT * FROM ads", con)
    df_campaigns = pd.read_sql("SELECT * FROM campaigns", con)
    df_events_and_ads = pd.merge(df_events, df_ads, on='ad_id')
    return df_events_and_ads, df_campaigns

# ──────────────────────────────────────────────────────────────────────────────
# Helpers de análisis y plots
# ──────────────────────────────────────────────────────────────────────────────
def select_top_k_on_event_type(df, event_type, k):
    filtered = df[df['event_type'] == event_type]
    return filtered['campaign_id'].value_counts().head(int(k))

def plot_top_k_on_event_type(df, event_type, k):
    top_k = select_top_k_on_event_type(df, event_type, k)
    fig = px.bar(
        x=top_k.index.tolist(),
        y=top_k.values.tolist(),
        labels={'x': 'Campaign ID', 'y': 'Number of Events'},
        title=f'Top {int(k)} Campaigns by {event_type} Events'
    )
    return fig

def plot_social_media_info(list_id_campaigns, df_events_and_ads):
    filtered = df_events_and_ads[df_events_and_ads['campaign_id'].isin(list_id_campaigns)]
    platform_counts = filtered['ad_platform'].value_counts()
    type_counts = filtered['ad_type'].value_counts()

    fig1 = px.pie(names=platform_counts.index, values=platform_counts.values, title='Ad Platform Distribution', hole=0.3)
    fig2 = px.pie(names=type_counts.index, values=type_counts.values, title='Ad Type Distribution', hole=0.3)

    sub = sp.make_subplots(rows=1, cols=2, specs=[[{'type':'domain'}, {'type':'domain'}]],
                           subplot_titles=['Ad Platform Distribution', 'Ad Type Distribution'])
    sub.add_trace(fig1.data[0], 1, 1)
    sub.add_trace(fig2.data[0], 1, 2)
    sub.update_layout(title_text="Social Media Info for Selected Campaigns")
    return sub

def show_info_from_campaing(cid, df_campaigns):
    return df_campaigns[df_campaigns['campaign_id'] == cid]

def compare_campaigns(list_ids, df_campaigns):
    if not list_ids:
        return pd.DataFrame(columns=df_campaigns.columns)
    parts = [show_info_from_campaing(cid, df_campaigns) for cid in list_ids]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=df_campaigns.columns)

def plot_campaign_comparison(list_ids, df_campaigns):
    df = compare_campaigns(list_ids, df_campaigns)
    fig = sp.make_subplots(rows=2, cols=2, subplot_titles=(
        'Total Budget Distribution', 'Duration Days Distribution', 'Campaign Duration Timeline', None
    ))
    if df.empty:
        fig.update_layout(title_text="Campaign Comparison (sin datos)")
        return fig

    fig.add_trace(go.Bar(x=df['name'], y=df['total_budget'], name='Total Budget'), row=1, col=1)
    fig.add_trace(go.Bar(x=df['name'], y=df['duration_days'], name='Duration Days',
                         text=df['duration_days'], textposition='auto'), row=1, col=2)

    for idx, row in df.iterrows():
        fig.add_trace(go.Scatter(x=[row['start_date'], row['end_date']], y=[idx+1, idx+1],
                                 mode='lines+markers', name=row['name'],
                                 line=dict(width=4), marker=dict(size=10)),
                      row=2, col=1)

    fig.update_yaxes(tickvals=list(range(1, len(df)+1)), ticktext=df['name'], row=2, col=1)
    fig.update_xaxes(title_text='Campaign Name', row=1, col=1)
    fig.update_yaxes(title_text='Total Budget', row=1, col=1)
    fig.update_xaxes(title_text='Campaign Name', row=1, col=2)
    fig.update_yaxes(title_text='Duration (Days)', row=1, col=2)
    fig.update_xaxes(title_text='Date', row=2, col=1)
    fig.update_yaxes(title_text='Campaign', row=2, col=1)
    fig.update_layout(height=900, width=1200, showlegend=True, title_text="Campaign Comparison")
    return fig

# (si usas topic stats, añade aquí las funciones; omito por brevedad)

# ──────────────────────────────────────────────────────────────────────────────
# Registro de callbacks
# ──────────────────────────────────────────────────────────────────────────────
def register_callbacks(app):
    """
    Un único callback para navegación (escribe en `url.href`) usando TUS IDs reales,
    y un router que pinta el layout según la URL.
    """

    # NAV: Inicio -> /campaigns  |  Campañas -> /results
    @app.callback(
        Output('url', 'href'),
        Input('go-to-analysis-button', 'n_clicks'),   # paso 1 -> 2
        Input('run-analysis-button', 'n_clicks'),     # paso 2 -> 3
        State('event-type-dropdown', 'value'),
        State('input-number', 'value'),
        State('campaing-dropdown', 'value'),          # ⚠️ ID con typo tal como está en tu layout
        State('url', 'search'),
        prevent_initial_call=True
    )
    def navigation(n_to_campaigns, n_to_results, event_type, k, selected_ids, search):
        trigger = ctx.triggered_id

        if trigger == 'go-to-analysis-button':
            # /campaigns?event=...&k=...
            event_type = event_type or 'Purchase'
            k = int(k or 10)
            q = urlencode({'event': event_type, 'k': k})
            return f"/campaigns?{q}"

        if trigger == 'run-analysis-button':
            # /results?event=...&k=...&ids=1,2,3
            parsed = parse_qs((search or '').lstrip('?'))
            event_type_from_url = (parsed.get('event') or ['Purchase'])[0]
            k_from_url = int((parsed.get('k') or ['10'])[0])
            ids = selected_ids or []
            q = urlencode({'event': event_type_from_url, 'k': k_from_url, 'ids': ','.join(map(str, ids))})
            return f"/results?{q}"

        return "/"

    # ROUTER: render según URL
    @app.callback(
        Output('page-content', 'children'),
        Input('url', 'href')
    )
    def router(href):
        if not href:
            return layout_inicio()

        parsed = urlparse(href)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == '/' or path == '':
            return layout_inicio()

        df_events_and_ads, df_campaigns = get_data_from_db(conexion)

        if path == '/campaigns':
            event_type = (qs.get('event') or ['Purchase'])[0]
            k = int((qs.get('k') or ['10'])[0])
            fig_topk = plot_top_k_on_event_type(df_events_and_ads, event_type, k)
            top_ids = select_top_k_on_event_type(df_events_and_ads, event_type, k).index.tolist()
            return layout_campañas(fig_topk, top_ids)

        if path == '/results':
            event_type = (qs.get('event') or ['Purchase'])[0]
            k = int((qs.get('k') or ['10'])[0])
            ids_str = (qs.get('ids') or [''])[0]
            selected_ids = [int(x) for x in ids_str.split(',') if x.strip().isdigit()]

            if not selected_ids:
                # si no hay ids, volvemos a campañas con el top-k
                fig_topk = plot_top_k_on_event_type(df_events_and_ads, event_type, k)
                top_ids = select_top_k_on_event_type(df_events_and_ads, event_type, k).index.tolist()
                return layout_campañas(fig_topk, top_ids)

            # Figura 1: social media info (ejemplo)
            fig1 = plot_social_media_info(selected_ids, df_events_and_ads)
            # Figura 2: comparación de campañas
            fig2 = plot_campaign_comparison(selected_ids, df_campaigns)
            return layout_for_campaing_analysis(fig1, fig2)

        return layout_inicio()
