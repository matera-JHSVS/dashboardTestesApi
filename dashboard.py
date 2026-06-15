import dash
from dash import html, dcc, Input, Output
import os
from robot.result import ExecutionResult
import datetime
import plotly.graph_objs as go

app = dash.Dash(__name__)

RESULTS_PATH = r'C:\Desenvolvimento\robot\renda-fixa-testes-funcionais\robot-framework\acceptance-tests\api-renda-fixa\results'

def get_latest_results():
    try:
        all_files = []
        for root, dirs, files in os.walk(RESULTS_PATH):
            for file in files:
                if file.endswith('.xml'):
                    all_files.append(os.path.join(root, file))
        if not all_files:
            return None
        latest_file = max(all_files, key=lambda f: os.path.getmtime(f))
        result = ExecutionResult(latest_file)
        return result, latest_file, os.path.basename(latest_file)
    except Exception as e:
        return None, str(e)

def aggregate_results():
    print("Lendo arquivos XML em:", RESULTS_PATH)
    all_files = []
    for root, dirs, files in os.walk(RESULTS_PATH):
        for file in files:
            if file.endswith('.xml'):
                print("Encontrado:", os.path.join(root, file))
                all_files.append(os.path.join(root, file))
    execucoes = len(all_files)
    total_tests = 0
    passed = 0
    failed = 0
    skipped = 0
    tempo_total = datetime.timedelta()
    exec_labels = []
    exec_passed = []
    exec_failed = []
    exec_skipped = []
    exec_success_rate = []
    exec_duration = []
    for f in sorted(all_files, key=lambda f: os.path.getmtime(f)):
        try:
            result = ExecutionResult(f)
            result.suite  # Força o parse
            stats = result.statistics
            t = stats.total.total
            p = stats.total.passed
            fa = stats.total.failed
            sk = stats.total.skipped
            total_tests += t
            passed += p
            failed += fa
            skipped += sk
            exec_labels.append(os.path.basename(f))
            exec_passed.append(p)
            exec_failed.append(fa)
            exec_skipped.append(sk)
            exec_success_rate.append((p/t)*100 if t else 0)
            # Duração
            duration = datetime.timedelta()
            for suite in result.suite.suites:
                for test in suite.tests:
                    if hasattr(test, "elapsed_time"):
                        duration += test.elapsed_time
                    elif hasattr(test, "elapsedtime"):
                        duration += datetime.timedelta(milliseconds=test.elapsedtime)
            exec_duration.append(duration.total_seconds()/60)
            tempo_total += duration
        except Exception as e:
            print(f"Erro ao processar {f}: {e}")
            continue
    sucesso_global = (passed/total_tests)*100 if total_tests else 0
    return {
        'execucoes': execucoes,
        'testes': total_tests,
        'passou': passed,
        'quebrou': failed,
        'sucesso_global': sucesso_global,
        'tempo_total': str(tempo_total),
        'labels': exec_labels,
        'exec_passed': exec_passed,
        'exec_failed': exec_failed,
        'exec_skipped': exec_skipped,
        'exec_success_rate': exec_success_rate,
        'exec_duration': exec_duration
    }

app.layout = html.Div(style={'backgroundColor': '#1a2233', 'color': '#fff', 'padding': '20px'}, children=[
    html.H2("Dashboard - Renda Fixa · Testes Funcionais", style={'color': '#b6fffa'}),
    dcc.Interval(id='interval-component', interval=5*1000, n_intervals=0),
    html.Div(id='results-display')
])

@app.callback(Output('results-display', 'children'),
              Input('interval-component', 'n_intervals'))
def update_results(n):
    try:
        data = aggregate_results()
        if data['execucoes'] == 0:
            return html.Div([
                html.H3('Nenhum arquivo XML de resultado válido encontrado!'),
                html.P(f'Pasta verificada: {RESULTS_PATH}'),
                html.P('Gere resultados do Robot Framework e recarregue o dashboard.')
            ])
        return html.Div([
            html.Div([
                html.Div([
                    html.H4("EXECUÇÕES"),
                    html.H3(data['execucoes'], style={'color': '#29b6f6'})
                ], style={'display': 'inline-block', 'width': '16%', 'textAlign': 'center'}),
                html.Div([
                    html.H4("TESTES"),
                    html.H3(data['testes'], style={'color': '#29b6f6'})
                ], style={'display': 'inline-block', 'width': '16%', 'textAlign': 'center'}),
                html.Div([
                    html.H4("PASSOU"),
                    html.H3(data['passou'], style={'color': '#4caf50'})
                ], style={'display': 'inline-block', 'width': '16%', 'textAlign': 'center'}),
                html.Div([
                    html.H4("QUEBROU"),
                    html.H3(data['quebrou'], style={'color': '#f44336'})
                ], style={'display': 'inline-block', 'width': '16%', 'textAlign': 'center'}),
                html.Div([
                    html.H4("SUCESSO GLOBAL"),
                    html.H3(f"{data['sucesso_global']:.1f}%", style={'color': '#29b6f6'})
                ], style={'display': 'inline-block', 'width': '16%', 'textAlign': 'center'}),
                html.Div([
                    html.H4("TEMPO TOTAL"),
                    html.H3(data['tempo_total'], style={'color': '#29b6f6'})
                ], style={'display': 'inline-block', 'width': '16%', 'textAlign': 'center'}),
            ], style={'marginBottom': '30px'}),
            html.Div([
                html.Div([
                    dcc.Graph(
                        figure=go.Figure(
                            data=[
                                go.Bar(name='Passou', x=data['labels'], y=data['exec_passed'], marker_color='#4caf50'),
                                go.Bar(name='Quebrou', x=data['labels'], y=data['exec_failed'], marker_color='#f44336'),
                                go.Bar(name='Skip', x=data['labels'], y=data['exec_skipped'], marker_color='#ff9800')
                            ],
                            layout=go.Layout(
                                title="RESULTADOS POR EXECUÇÃO",
                                barmode='stack',
                                plot_bgcolor='#26314f',
                                paper_bgcolor='#26314f',
                                font=dict(color='#fff')
                            )
                        ),
                        config={'displayModeBar': False}
                    )
                ], style={'width': '48%', 'display': 'inline-block', 'verticalAlign': 'top'}),
                html.Div([
                    dcc.Graph(
                        figure=go.Figure(
                            data=[
                                go.Pie(
                                    labels=['Passou', 'Quebrou', 'Skip'],
                                    values=[data['passou'], data['quebrou'], data['testes']-data['passou']-data['quebrou']],
                                    marker=dict(colors=['#4caf50', '#f44336', '#ff9800']),
                                    hole=0.6
                                )
                            ],
                            layout=go.Layout(
                                title="DISTRIBUIÇÃO GLOBAL",
                                plot_bgcolor='#26314f',
                                paper_bgcolor='#26314f',
                                font=dict(color='#fff')
                            )
                        ),
                        config={'displayModeBar': False}
                    )
                ], style={'width': '48%', 'display': 'inline-block', 'verticalAlign': 'top'}),
            ]),
            html.Div([
                html.Div([
                    dcc.Graph(
                        figure=go.Figure(
                            data=[
                                go.Scatter(
                                    x=data['labels'],
                                    y=data['exec_success_rate'],
                                    mode='lines+markers',
                                    line=dict(color='#29b6f6')
                                )
                            ],
                            layout=go.Layout(
                                title="TAXA DE SUCESSO (%)",
                                plot_bgcolor='#26314f',
                                paper_bgcolor='#26314f',
                                font=dict(color='#fff')
                            )
                        ),
                        config={'displayModeBar': False}
                    )
                ], style={'width': '48%', 'display': 'inline-block', 'verticalAlign': 'top'}),
                html.Div([
                    dcc.Graph(
                        figure=go.Figure(
                            data=[
                                go.Bar(
                                    x=data['labels'],
                                    y=data['exec_duration'],
                                    marker_color='#ff9800'
                                )
                            ],
                            layout=go.Layout(
                                title="DURAÇÃO POR EXECUÇÃO (MIN)",
                                plot_bgcolor='#26314f',
                                paper_bgcolor='#26314f',
                                font=dict(color='#fff')
                            )
                        ),
                        config={'displayModeBar': False}
                    )
                ], style={'width': '48%', 'display': 'inline-block', 'verticalAlign': 'top'}),
            ])
        ])
    except Exception as e:
        return html.Div([
            html.H3('Erro no callback'),
            html.P(f'Detalhes: {str(e)}')
        ])

if __name__ == '__main__':
    app.run(debug=True, port=8051)
