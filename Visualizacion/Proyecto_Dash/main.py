# main.py
import dash
from dash import html, dcc
import plotly.graph_objects as go

from Modulos.layout import layout_inicio, layout_campañas, layout_resultados
from Modulos.callback import register_callbacks

def empty_fig():
    return go.Figure()

app = dash.Dash(__name__, suppress_callback_exceptions=True)

app.layout = html.Div([
    dcc.Location(id='url'),
    dcc.Store(id='tmp-store'),
    html.Div(id='page-content', children=layout_inicio()),
])

# 🔧 IMPORTANTE: validation_layout con TODOS los componentes que pueden llegar a existir
app.validation_layout = html.Div([
    dcc.Location(id='url'),
    dcc.Store(id='tmp-store'),
    html.Div(id='page-content'),
    # Pantalla 1
    layout_inicio(),
    # Pantalla 2 (usa to-final-btn y campaigns-dropdown)
    layout_campañas(empty_fig(), []),
    # Pantalla 3 (dos figuras)
    layout_resultados(empty_fig(), empty_fig()),
])

register_callbacks(app)

if __name__ == '__main__':
    app.run_server(host="0.0.0.0", port=8050, debug=True)
