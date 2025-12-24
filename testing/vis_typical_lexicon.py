import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import dash_cytoscape as cyto
import networkx as nx
import json
import os
import itertools

RELATIONS_FILEPATH = '../texts_result/relations_ver4.json'

ENGLISH_STOP_WORDS = {
    'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from', 'has', 'he',
    'in', 'is', 'it', 'its', 'of', 'on', 'that', 'the', 'to', 'was', 'were',
    'will', 'with', 'you', 'your', 'but', 'not', 'or', 'if', 'then', 'so',
    'them', 'they', 'this', 'that', 'these', 'those', 'am', 'i', 'me', 'my',
    'mine', 'we', 'us', 'our', 'ours', 'she', 'her', 'hers', 'him', 'his',
    'what', 'when', 'where', 'why', 'how', 'which', 'who', 'whom', 'can', 'could',
    'would', 'should', 'have', 'had', 'do', 'does', 'did', 'don', 't', 's', 'll',
    've', 'm', 're', 'yourselves', 'myself', 'himself', 'herself', 'itself',
    'themselves', 'about', 'above', 'after', 'again', 'against', 'all', 'any',
    'before', 'below', 'between', 'both', 'each', 'few', 'more', 'most', 'other',
    'some', 'such', 'only', 'own', 'same', 'too', 'very', 'just', 'now', 'down',
    'up', 'out', 'off', 'over', 'under', 'through', 'down', 'during', 'before', 'after'
}

NODE_LAYER_COLORS = {
    1: '#FF5733',
    4: '#FFC433',
}

# Оновлена палітра з більш високим контрастом
THEME_PALETTE = [
    '#e41a1c',  # Strong Red
    '#377eb8',  # Strong Blue
    '#4daf4a',  # Strong Green
    '#984ea3',  # Purple
    '#ff7f00',  # Orange
    '#ffff33',  # Bright Yellow
    '#a65628',  # Brown
    '#f781bf',  # Pink
    '#6a3d9a',  # Deep Violet
    '#b15928',  # Dark Brown
    '#fb9a99',  # Light Red
    '#fdbf6f',  # Light Orange
    '#a6cee3',  # Light Blue
    '#b2df8a',  # Light Green
    '#cab2d6',  # Light Purple
    '#000000',  # Black (для максимального контрасту)
]

RELATION_COLORS = {
    "has_theme": '#17becf',
    "has_lexicon": '#7f7f7f',
    "default": '#9467bd'
}


class GraphProcessor:
    def __init__(self, filepath):
        self.filepath = filepath
        self.G = nx.DiGraph()
        self.song_roots = []
        self.THEME_COLOR_MAP = {}
        self.THEME_COLORS_USED_INDEX = 0
        self.lexicon_theme_map = {}

    def _get_theme_color(self, theme_id):
        if theme_id not in self.THEME_COLOR_MAP:
            color = THEME_PALETTE[self.THEME_COLORS_USED_INDEX % len(THEME_PALETTE)]
            self.THEME_COLOR_MAP[theme_id] = color
            self.THEME_COLORS_USED_INDEX += 1
        return self.THEME_COLOR_MAP[theme_id]

    def _build_graph(self, data):
        for obj in data:
            song_title = obj['song_title']
            emotion = obj['dominant_emotion']
            lexicon = obj['typical_lexicon']

            song_node_id = f"song::{song_title}"
            if song_node_id not in self.G:
                self.G.add_node(song_node_id, type='song', layer=1)

            theme_node_id = f"theme::{emotion}"
            theme_color = self._get_theme_color(theme_node_id)

            if theme_node_id not in self.G:
                self.G.add_node(theme_node_id, type='theme', layer=2, color=theme_color)

            self.G.add_edge(song_node_id, theme_node_id, type="has_theme", color=RELATION_COLORS["has_theme"])

            filtered_lexicon = [word for word in lexicon if word.lower() not in ENGLISH_STOP_WORDS]

            for word in filtered_lexicon:
                lex_node_id = f"lex::{word}"

                if lex_node_id not in self.lexicon_theme_map:
                    self.lexicon_theme_map[lex_node_id] = set()
                self.lexicon_theme_map[lex_node_id].add(theme_node_id)

                if lex_node_id not in self.G:
                    self.G.add_node(lex_node_id, type='lexicon', layer=4)

                self.G.add_edge(theme_node_id, lex_node_id, type="has_lexicon", color=RELATION_COLORS["has_lexicon"])

    def process_data(self):
        try:
            with open(self.filepath, 'r') as f:
                relations_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"❌ Помилка завантаження даних із {self.filepath}: {e}")
            return False

        self._build_graph(relations_data)

        for lex_id, theme_set in self.lexicon_theme_map.items():
            if lex_id in self.G:
                themes_data = []
                for theme_id in theme_set:
                    themes_data.append({
                        'color': self.THEME_COLOR_MAP[theme_id]
                    })
                self.G.nodes[lex_id]['themes_data'] = themes_data

        self.song_roots = [node for node, data in self.G.nodes(data=True) if data.get('layer') == 1]

        return True

    def _nx_to_cytoscape_elements(self, G_cluster):
        elements = []

        for node, data in G_cluster.nodes(data=True):
            label = node.split('::')[-1]

            node_data = {
                'id': node,
                'label': label,
                'type': data['type'],
                'layer': data.get('layer', 4)
            }
            classes = f'layer-{data.get("layer", 4)}'

            if data['layer'] == 2:
                node_data['color'] = data['color']

            elif data['layer'] == 4 and 'themes_data' in data:
                themes_list = data['themes_data']
                num_themes = len(themes_list)

                if num_themes == 1:
                    # Single theme lexicon node gets the exact theme color
                    node_data['color'] = themes_list[0]['color']
                    classes += ' single-theme-lexicon'
                else:
                    # Multi-theme lexicon node uses pie chart data
                    # Розмір (size) розраховується як 100% / кількість_тем (для рівних частин)
                    for i, theme_info in enumerate(themes_list[:16]):
                        node_data[f'pie-{i + 1}-color'] = theme_info['color']
                        node_data[f'pie-{i + 1}-size'] = 100 / num_themes
                    classes += ' multi-theme-lexicon'

            elements.append({
                'data': node_data,
                'classes': classes
            })

        for u, v, data in G_cluster.edges(data=True):
            elements.append({
                'data': {
                    'source': u,
                    'target': v,
                    'edge_type': data.get('type', 'default'),
                    'color': data.get('color', RELATION_COLORS['default'])
                }
            })

        return elements

    def get_song_subgraph_elements(self, song_root_id):
        reachable_nodes = nx.descendants(self.G, song_root_id)
        reachable_nodes.add(song_root_id)

        subgraph = self.G.subgraph(reachable_nodes).copy()

        return self._nx_to_cytoscape_elements(subgraph)


def get_cytoscape_stylesheet():
    stylesheet = [
        {
            'selector': 'node',
            'style': {
                'label': 'data(label)',
                'font-size': '10px',
                'text-valign': 'center',
                'text-halign': 'center',
                'background-color': '#cccccc',
                'width': '40px',
                'height': '40px',
                'border-width': 1,
                'border-color': '#333',
                'transition-property': 'background-color, border-color, line-color',
                'transition-duration': '0.5s',
            }
        },
        {
            'selector': 'edge',
            'style': {
                'curve-style': 'bezier',
                'target-arrow-shape': 'triangle',
                'line-color': 'data(color)',
                'target-arrow-color': 'data(color)',
                'width': 1.5,
                'opacity': 0.7
            }
        },
        {
            'selector': 'node:selected',
            'style': {
                'border-width': 3,
                'border-color': '#333'
            }
        }
    ]

    # Layer 1: Songs
    stylesheet.append({
        'selector': '.layer-1',
        'style': {
            'background-color': NODE_LAYER_COLORS[1],
            'opacity': 0.95
        }
    })

    # Layer 2: Themes (Use dynamic color stored in node data)
    stylesheet.append({
        'selector': '.layer-2',
        'style': {
            'background-color': 'data(color)',
            'opacity': 0.95
        }
    })

    # Layer 4: Lexicon (Single theme case - Use dynamic color)
    stylesheet.append({
        'selector': '.single-theme-lexicon',
        'style': {
            'background-color': 'data(color)',
            'opacity': 0.8
        }
    })

    # Layer 4: Multi-Theme Lexicon (Use pie chart)
    pie_styles = {}
    for i in range(1, 17):
        pie_styles[f'pie-{i}-background-color'] = f'data(pie-{i}-color)'
        pie_styles[f'pie-{i}-background-size'] = f'data(pie-{i}-size)'

    stylesheet.append({
        'selector': '.multi-theme-lexicon',
        'style': {
            'background-color': '#ffffff',
            **pie_styles
        }
    })

    return stylesheet


processor = GraphProcessor(RELATIONS_FILEPATH)
if not processor.process_data():
    print("Неможливо запустити Dash без даних.")
    exit()

song_options = [
    {'label': song_id.split('::')[-1], 'value': song_id}
    for song_id in processor.song_roots
]

app = dash.Dash(__name__)

app.layout = html.Div(style={'backgroundColor': '#f8f9fa', 'padding': '20px'}, children=[
    html.H1("Візуалізація Графів: Пісня → Тема → Лексикон (Multi-Theme Coloring)",
            style={'textAlign': 'center', 'color': '#343a40'}),
    html.Hr(),

    html.Div([
        html.H3("Оберіть Пісню:", style={'marginRight': '10px', 'color': '#495057'}),
        dcc.Dropdown(
            id='song-dropdown',
            options=song_options,
            value=song_options[0]['value'] if song_options else None,
            clearable=False,
            style={'width': '400px', 'fontSize': '16px'}
        )
    ], style={'display': 'flex', 'alignItems': 'center', 'justifyContent': 'center', 'marginBottom': '20px'}),

    html.Div(id='graph-stats', style={'textAlign': 'center', 'marginBottom': '20px', 'fontSize': '14px'}),

    cyto.Cytoscape(
        id='cytoscape-song-graph',
        style={'width': '100%', 'height': '80vh', 'border': '1px solid #dee2e6'},
        stylesheet=get_cytoscape_stylesheet(),
        elements=[]
    )
])


@app.callback(
    [Output('cytoscape-song-graph', 'elements'),
     Output('cytoscape-song-graph', 'layout'),
     Output('graph-stats', 'children')],
    [Input('song-dropdown', 'value')]
)
def update_graph(selected_song_id):
    if not selected_song_id:
        return [], {'name': 'null'}, "Оберіть пісню для відображення графу."

    elements = processor.get_song_subgraph_elements(selected_song_id)

    subgraph_nodes_count = len([elem for elem in elements if 'source' not in elem['data']])
    subgraph_edges_count = len([elem for elem in elements if 'source' in elem['data']])

    layout = {
        'name': 'breadthfirst',
        'roots': f'[id = "{selected_song_id}"]',
        'spacingFactor': 1.5,
        'directed': True,
        'circle': False
    }

    stats_text = (
        f"Відображається Граф для Пісні: **{selected_song_id.split('::')[-1]}** | "
        f"Вузлів: {subgraph_nodes_count} | "
        f"Ребер: {subgraph_edges_count}"
    )

    return elements, layout, dcc.Markdown(stats_text)


if __name__ == '__main__':
    print("🌐 Запуск Dash-сервера. Відкрийте http://127.0.0.1:8050/ у вашому браузері.")
    app.run_server(debug=True)