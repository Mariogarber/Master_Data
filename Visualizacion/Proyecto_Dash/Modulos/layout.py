from dash import dcc, html

def layout_inicio():
    return html.Div([
        html.H1("Ad Campaign Dashboard — Inicio"),
        html.P("Selecciona el tipo de evento y K para calcular el Top-K de campañas."),
        html.Label("Tipo de evento"),
        dcc.Dropdown(
            id='event-type-dropdown',
            options=[
                {'label': 'Purchase', 'value': 'Purchase'},
                {'label': 'Like', 'value': 'Like'},
                {'label': 'Impression', 'value': 'Impression'},
                {'label': 'Share', 'value': 'Share'},
            ],
            value='Purchase',
            multi=False
        ),
        html.Br(),
        html.Label("K (número de campañas Top-K)"),
        dcc.Input(id='input-number', type='number', value=10, min=1, step=1),
        html.Br(), html.Br(),
        html.Button('Calcular Top-K →', id='to-campaigns-btn', n_clicks=0),
        html.Div(id='inicio-error', style={'color': 'crimson', 'marginTop': '10px'})
    ])

def layout_campañas(fig_topk, top_campaign_ids):
    return html.Div([
        html.H1("Análisis de Campañas — Paso 2"),
        html.P("Selecciona campañas del Top-K y continúa a resultados."),
        dcc.Graph(figure=fig_topk, id='topk-graph'),
        html.Label("Campañas Top-K"),
        dcc.Dropdown(
            id='campaigns-dropdown',
            options=[{'label': str(i), 'value': i} for i in top_campaign_ids],
            value=top_campaign_ids,   # por defecto: todas
            multi=True
        ),
        html.Br(),
        html.Button('Ver resultados →', id='to-final-btn', n_clicks=0),
        html.Div(id='campanias-error', style={'color': 'crimson', 'marginTop': '10px'})
    ])

def layout_resultados(fig_topic_stats, fig_campaign_comp):
    return html.Div([
        html.H1("Resultados — Paso 3"),
        html.Div([
            html.H3("Topic Stats"),
            dcc.Graph(figure=fig_topic_stats, id='topic-stats-fig'),
        ]),
        html.Div([
            html.H3("Comparativa de Campañas"),
            dcc.Graph(figure=fig_campaign_comp, id='campaign-comp-fig'),
        ]),
        html.Br(),
        dcc.Link("← Volver al inicio", href="/")
    ])
