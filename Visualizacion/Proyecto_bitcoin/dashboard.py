import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import plotly.graph_objects as go
import numpy as np
import pandas as pd
import numpy as np
import folium

dataset = pd.read_csv('./dataset.csv/dataset.csv')

dataset['timestamp'] = pd.to_datetime(dataset['timestamp'], unit='ms')

column_rename_dict = {
    "height": "block_height",              # Número del bloque en la blockchain
    # "timestamp": "block_timestamp",        # Marca temporal de creación del bloque
    "size": "block_size_bytes",            # Tamaño del bloque en bytes
    "tx_count": "transaction_count",       # Número de transacciones en el bloque
    "difficulty": "mining_difficulty",     # Dificultad de minado en ese momento
    "median_fee_rate": "median_fee_rate",  # Mediana de las comisiones (sats/byte)
    "avg_fee_rate": "avg_fee_rate",        # Promedio de comisiones (sats/byte)
    "total_fees": "total_fees_btc",       # Total de comisiones en BTC
    "fee_range_min": "min_fee_rate",       # Comisión mínima observada (sats/byte)
    "fee_range_max": "max_fee_rate",       # Comisión máxima observada (sats/byte)
    "input_count": "transaction_inputs",   # Número total de inputs
    "output_count": "transaction_outputs", # Número total de outputs
    "output_amount": "total_output_btc"   # Cantidad total de BTC movida (en BTC)
}

dataset = dataset.rename(columns=column_rename_dict)

# Convertir de satoshis a BTC
dataset["total_fees_btc"] = dataset["total_fees_btc"] / 1e8
dataset["total_output_btc"] = dataset["total_output_btc"] / 1e8

app = dash.Dash(__name__)
server = app.server
server.config['PROPAGATE_EXCEPTIONS'] = True

colorscale = [
    [0.0, "#ECF7FC"],  # pastel blue
    [0.25, "#FFB347"], # pastel orange
    [0.5, "#77DD77"],  # pastel green
    [0.75, "#FFB6C1"], # pastel pink
    [1.0, "#CBAACB"]   # pastel purple
]

app.layout = html.Div([
    html.Div([
        dcc.DatePickerRange(
            id='date-picker-range-start',
            min_date_allowed=dataset['timestamp'].min().date(),
            max_date_allowed=dataset['timestamp'].max().date(),
            start_date=dataset['timestamp'].min().date(),
            end_date=dataset['timestamp'].min().date() + pd.Timedelta(days=7),
            display_format='YYYY-MM-DD'
        ),
        html.Div(id="heartbeat", style={"marginTop":"6px", "fontFamily":"monospace"})
    ], style={"display":"flex","gap":"12px","alignItems":"center"}),
    dcc.Graph(id='temporal-graph'),
    # Do a year selector
    dcc.Dropdown(
        id='year-selector',
        options=[
            {'label': str(year), 'value': year}
            for year in dataset['timestamp'].dt.year.unique()
        ],
        multi=True,
        value=[dataset['timestamp'].dt.year.min()]
    ),
    dcc.Graph(id='heatmap-graph'),
    html.Iframe(id='interactive-map', style={'width': '100%', 'height': '600px'}),
    dcc.Interval(id="pulse", interval=1000, n_intervals=0)
])

@app.callback(Output("heartbeat","children"), Input("pulse","n_intervals"))
def beat(n):
    return f"heartbeat: {n} @ {pd.Timestamp.now().strftime('%H:%M:%S')}"

@app.callback(
    Output('temporal-graph', 'figure'),
    [Input('date-picker-range-start', 'start_date'),
     Input('date-picker-range-start', 'end_date')]
)
def update_graph_timestamp(start_date, end_date, dataset=dataset):
    filtered_data = dataset[(dataset['timestamp'] >= start_date) & (dataset['timestamp'] <= end_date)]
    filtered_data['date'] = filtered_data['timestamp'].dt.date
    filtered_data = filtered_data[['date', 'timestamp', 'total_output_btc', 'transaction_count']]
    filtered_data_by_date = filtered_data.groupby('date').agg({
        'timestamp': 'first',
        'total_output_btc': 'sum',
        'transaction_count': 'sum'
    }).reset_index()
    timestamp = filtered_data_by_date['timestamp']
    btc_value = filtered_data_by_date['total_output_btc']
    transaction_count = filtered_data_by_date['transaction_count']
    size = [20 if btc > 0 else 1 for btc in btc_value]
    
    fig = go.Figure()

    custom_labels = [
        f"Date: {date}<br>BTC Output: {btc:.2f}<br>Transactions: {tx}"
        for date, btc, tx in zip(filtered_data_by_date['date'], btc_value, transaction_count)
    ]

    fig.add_trace(go.Scatter(
        x=timestamp,
        y=btc_value,
        mode='lines+markers',
        name='BTC Value',
        line=dict(color='blue'),
        marker=dict(size=size, color=transaction_count, colorscale=colorscale, showscale=True),
        text=custom_labels,
        hoverinfo='text',
    ))

    fig.update_layout(
        title='BTC Value Over Time with Transaction Count',
        xaxis_title='Timestamp',
        yaxis_title='Total BTC Value',
        coloraxis_colorbar=dict(title='Transaction Count'),
        plot_bgcolor='#F5F5F5',
        paper_bgcolor='#E6E6FA'
    )

    return fig

@app.callback(
    Output('heatmap-graph', 'figure'),
    [Input('year-selector', 'value')]
)
def update_graph_heatmap(selected_years, dataset=dataset):
    if not selected_years:
        selected_years = [dataset['timestamp'].dt.year.min()]

    list_heatmap_data = []
    for year in selected_years:
        data_year = dataset[dataset['timestamp'].dt.year == year]
        data_year['month'] = data_year['timestamp'].dt.month
        data_year['day'] = data_year['timestamp'].dt.day
        heatmap_data_year = data_year.pivot_table(index='day', columns='month', values='total_output_btc', aggfunc='sum', fill_value=0)
        heatmap_data_year = heatmap_data_year.reindex(index=range(1, 32), fill_value=0)
        heatmap_data_year = heatmap_data_year.rename(columns={i: f'{i}/{year}' for i in range(1, 13)})
        list_heatmap_data.append(heatmap_data_year)

    heatmap_data = pd.concat(list_heatmap_data, axis=1)

    # sort columns by month and year
    heatmap_data = heatmap_data.reindex(sorted(heatmap_data.columns, key=lambda x: pd.Timestamp(f"{x.split('/')[1]}-{x.split('/')[0]}-01")), axis=1)

    custom_labels = [
        f"Day: {day}, Month: {month}<br>Total BTC Output: {heatmap_data.at[day, month]:.2f} BTC"
        for day in heatmap_data.index for month in heatmap_data.columns
    ]

    fig = go.Figure(data=go.Heatmap(
        z=heatmap_data.values,
        x=[f'Month {m}' for m in heatmap_data.columns],
        y=[f'Day {d}' for d in heatmap_data.index],
        colorscale=colorscale,
        colorbar=dict(title='Total BTC Output'),
        text=np.array(custom_labels).reshape(heatmap_data.shape),
        hoverinfo='text'
    ))

    fig.update_layout(title='Total BTC Output Heatmap by Day and Month',
                      xaxis_title='Month',
                      yaxis_title='Day',
                      yaxis_autorange='reversed',
                      plot_bgcolor='#F5F5F5',
                      paper_bgcolor='#E6E6FA')

    return fig

@app.callback(
    Output('interactive-map', 'srcDoc'),
    [Input('year-selector', 'value')]
)
def update_interactive_map(selected_years, dataset=dataset):
    map_center = [20, 0]  # Center of the map (latitude, longitude)
    map_zoom = 2         # Initial zoom level
    mapa = folium.Map(location=map_center, zoom_start=map_zoom)
    return mapa.get_root().render()

if __name__ == '__main__':
    app.run(debug=True, port=8051)