import dash
from dash import dcc, html, Input, Output, State, dash_table
import dash_bootstrap_components as dbc
import plotly.express as px
import pandas as pd
from datetime import datetime, timedelta
import base64
import io
import os
from processor import FinanceProcessor
from config import DB_PATH, COLOR_SCHEME

# Initialize app with Bootstrap
app = dash.Dash(__name__, 
                external_stylesheets=[dbc.themes.BOOTSTRAP],
                meta_tags=[{'name': 'viewport',
                          'content': 'width=device-width, initial-scale=1.0'}])
app.title = "FinDash - Personal Finance Dashboard"
server = app.server

# Initialize processor
try:
    processor = FinanceProcessor()
except Exception as e:
    print(f"Initialization error: {e}")
    raise

# App layout
app.layout = dbc.Container([
    # Header
    dbc.Row([
        dbc.Col(html.H1("FinDash", className="text-center my-4"), width=12)
    ]),
    
    # Controls Row
    dbc.Row([
        # File Upload
        dbc.Col([
            dcc.Upload(
                id='upload-data',
                children=dbc.Button(
                    'Upload Bank Statement',
                    color="primary",
                    className="w-100"
                ),
                multiple=False
            ),
            html.Div(id='upload-status', className="mt-2 text-center")
        ], md=4),
        
        # Date Range Picker
        dbc.Col([
            html.Label("Date Range:", className="mb-1"),
            dcc.DatePickerRange(
                id='date-range',
                min_date_allowed=datetime.now() - timedelta(days=365*2),
                max_date_allowed=datetime.now(),
                start_date=datetime.now() - timedelta(days=30),
                end_date=datetime.now(),
                className="w-100"
            )
        ], md=4),
        
        # Refresh Button
        dbc.Col([
            dbc.Button(
                "Refresh Data",
                id="refresh-btn",
                color="secondary",
                className="w-100 mt-4"
            )
        ], md=4)
    ], className="mb-4 g-3"),
    
    # Summary Cards
    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardHeader("Income", className="text-center"),
            dbc.CardBody([
                html.H4(id='income-value', className="card-title text-success text-center")
            ])
        ], className="h-100"), md=4),
        
        dbc.Col(dbc.Card([
            dbc.CardHeader("Expenses", className="text-center"),
            dbc.CardBody([
                html.H4(id='expenses-value', className="card-title text-danger text-center")
            ])
        ], className="h-100"), md=4),
        
        dbc.Col(dbc.Card([
            dbc.CardHeader("Net", className="text-center"),
            dbc.CardBody([
                html.H4(id='net-value', className="card-title text-center")
            ])
        ], className="h-100"), md=4)
    ], className="mb-4 g-3"),
    
    # Charts Row
    dbc.Row([
        dbc.Col(dcc.Graph(id='monthly-trend-chart'), md=6),
        dbc.Col(dcc.Graph(id='category-pie-chart'), md=6)
    ], className="mb-4 g-3"),
    
    # Transactions Table
    dbc.Row([
        dbc.Col([
            html.H4("Recent Transactions", className="mb-3"),
            dash_table.DataTable(
                id='transactions-table',
                columns=[
                    {'name': 'Date', 'id': 'date', 'type': 'datetime'},
                    {'name': 'Description', 'id': 'description'},
                    {'name': 'Amount', 'id': 'amount', 'type': 'numeric',
                     'format': {'specifier': '$,.2f'}},
                    {'name': 'Category', 'id': 'category'},
                    {'name': 'Account', 'id': 'account'}
                ],
                style_table={'overflowX': 'auto'},
                style_cell={
                    'textAlign': 'left',
                    'padding': '10px',
                    'fontFamily': 'Arial, sans-serif'
                },
                style_header={
                    'backgroundColor': COLOR_SCHEME['background'],
                    'fontWeight': 'bold'
                },
                page_size=10,
                filter_action='native',
                sort_action='native'
            )
        ], width=12)
    ]),
    
    # Hidden storage
    dcc.Store(id='stored-data'),
    dcc.Store(id='upload-trigger', data=0)
], fluid=True)

# Callbacks
@app.callback(
    Output('stored-data', 'data'),
    [Input('refresh-btn', 'n_clicks'),
     Input('upload-data', 'contents')],
    [State('upload-data', 'filename'),
     State('upload-data', 'last_modified')]
)
def update_stored_data(n_clicks, contents, filename, last_modified):
    ctx = dash.callback_context
    if not ctx.triggered:
        return dash.no_update
    
    if ctx.triggered[0]['prop_id'] == 'upload-data.contents':
        if contents is None:
            return dash.no_update
            
        try:
            content_type, content_string = contents.split(',')
            decoded = base64.b64decode(content_string)
            
            # Use tempfile for Windows compatibility
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as tmp:
                tmp.write(decoded)
                tmp_path = tmp.name
            
            df = processor.load_csv(tmp_path)
            df = processor.categorize_transactions(df)
            processor.save_to_db(df)
            
            # Clean up temp file
            os.unlink(tmp_path)
            
        except Exception as e:
            print(f"File processing error: {e}")
            return dash.no_update
    
    # Get updated data
    df = processor.get_transactions()
    return df.to_dict('records')

@app.callback(
    [Output('income-value', 'children'),
     Output('expenses-value', 'children'),
     Output('net-value', 'children'),
     Output('monthly-trend-chart', 'figure'),
     Output('category-pie-chart', 'figure'),
     Output('transactions-table', 'data'),
     Output('upload-status', 'children')],
    [Input('stored-data', 'data'),
     Input('date-range', 'start_date'),
     Input('date-range', 'end_date')]
)
def update_dashboard(data, start_date, end_date):
    if not data:
        return [0, 0, 0, {}, {}, [], "Upload a CSV file to get started"]
    
    df = pd.DataFrame(data)
    df['date'] = pd.to_datetime(df['date'])
    df['amount'] = pd.to_numeric(df['amount'])
    
    # Filter by date range
    if start_date and end_date:
        mask = (df['date'] >= start_date) & (df['date'] <= end_date)
        df = df.loc[mask]
    
    # Calculate summary values
    income = df[df['amount'] > 0]['amount'].sum()
    expenses = df[df['amount'] < 0]['amount'].sum() * -1
    net = income - expenses
    
    # Format values
    income_str = f"${income:,.2f}"
    expenses_str = f"${expenses:,.2f}"
    net_str = f"${net:,.2f}"
    
    # Create monthly trend chart
    monthly_df = df.copy()
    monthly_df['month'] = monthly_df['date'].dt.to_period('M').astype(str)
    monthly_trend = monthly_df.groupby(['month', 'category'])['amount'].sum().reset_index()
    
    trend_fig = px.line(
        monthly_trend,
        x='month',
        y='amount',
        color='category',
        title='Monthly Spending Trends',
        labels={'amount': 'Amount', 'month': 'Month'},
        template='plotly_white'
    )
    
    # Create category pie chart
    expenses_df = df[df['amount'] < 0].copy()
    expenses_df['amount'] = expenses_df['amount'] * -1
    pie_fig = px.pie(
        expenses_df,
        values='amount',
        names='category',
        title='Spending by Category',
        hole=0.3,
        template='plotly_white'
    )
    
    # Update transactions table
    table_data = df.sort_values('date', ascending=False).to_dict('records')
    
    return [
        income_str,
        expenses_str,
        net_str,
        trend_fig,
        pie_fig,
        table_data,
        f"Showing {len(df)} transactions"
    ]

if __name__ == '__main__':
    print(f"Database path: {DB_PATH}")
    app.run(debug=True)