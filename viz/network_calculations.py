import networkx as nx
import json
import re
import os

CONFIG = {
    "relations_path": "../texts_result/relations_ver4.json",
    "songs_path": "../text_for_analysis/songs_TheBeatles.json",
    "relation_colors": {
        "co-occurrence": "#8ecae6",
        "metaphoric": "#ffb703",
        "emotional_association": "#fb8500",
    },
    "song_colors": [
        "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
        "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
        "#aec7e8", "#ffbb78", "#98df8a", "#ff9896", "#c5b0d5",
        "#ff6b6b", "#4ecdc4", "#45b7d1", "#96ceb4", "#feca57",
        "#ff9ff3", "#54a0ff", "#5f27cd", "#00d2d3", "#ff9f43"
    ]
}


class NetworkCalculator:
    def __init__(self, config):
        self.config = config
        self.G = nx.Graph()
        self.song_color_map = {}
        self.node_songs = {}
        self.edge_data = {}
        self.song_word_counts = {}
        self.clusters = []

    def load_data(self):
        """Завантаження та обробка даних"""
        with open(self.config["relations_path"], "r", encoding="utf-8") as f:
            relations = json.load(f)
        self._build_graph(relations)
        self._load_song_data()
        self._calculate_clusters()

    def _build_graph(self, relations):
        """Побудова графу з відношень"""
        songs = set()
        for rel in relations:
            n1, n2 = self.normalize(rel.get("node1", "")), self.normalize(rel.get("node2", ""))
            color = self.config["relation_colors"].get(rel.get("relation_type"), "gray")
            song_title = rel.get("song_title", "Unknown")
            songs.add(song_title)

            self.node_songs.setdefault(n1, set()).add(song_title)
            self.node_songs.setdefault(n2, set()).add(song_title)

            edge_key = tuple(sorted([n1, n2]))
            if edge_key not in self.edge_data:
                self.edge_data[edge_key] = {
                    'typical_lexicon': set(),
                    'relation_type': rel.get("relation_type", ""),
                    'song_title': song_title
                }

            typical_lexicon = rel.get("typical_lexicon", [])
            if typical_lexicon:
                self.edge_data[edge_key]['typical_lexicon'].update(typical_lexicon)

            self.G.add_edge(n1, n2,
                            label=rel.get("symbolic_layer", ""),
                            color=color,
                            relation_type=rel.get("relation_type", ""))

        # Створення мапи кольорів для пісень
        for i, song in enumerate(sorted(songs)):
            self.song_color_map[song] = self.config["song_colors"][i % len(self.config["song_colors"])]

    def _load_song_data(self):
        """Завантаження даних про пісні"""
        if not os.path.exists(self.config["songs_path"]):
            print("Song file not found")
            return

        with open(self.config["songs_path"], 'r', encoding='utf-8') as f:
            songs_data = json.load(f)

        songs_list = self._extract_songs_list(songs_data)
        for item in songs_list:
            title = self._get_song_title(item)
            text = self._get_song_text(item)
            self.song_word_counts[title] = self._count_words(text)

    def _extract_songs_list(self, data):
        """Витягнення списку пісень з різних форматів даних"""
        if isinstance(data, dict):
            for key in ("songs", "data", "tracks"):
                if key in data and isinstance(data[key], list):
                    return data[key]
            return [{"title": k, "lyrics": v} for k, v in data.items()]
        return data if isinstance(data, list) else []

    def _get_song_title(self, item):
        """Отримання назви пісні"""
        return (item.get('title') or item.get('song_title') or
                item.get('name') or 'Unknown')

    def _get_song_text(self, item):
        """Отримання тексту пісні"""
        text = (item.get('lyrics') or item.get('text') or
                item.get('content') or item.get('words') or '')
        return ' '.join(text) if isinstance(text, list) else text

    def _count_words(self, text):
        """Підрахунок слів у тексті"""
        clean_text = re.sub(r"[^a-zA-Z0-9\sа-яА-ЯёЁіІїЇєЄ'-]", ' ', str(text))
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()
        return len(clean_text.split()) if clean_text else 0

    def _calculate_clusters(self):
        """Розрахунок кластерів графу"""
        components = [c for c in nx.connected_components(self.G) if len(c) >= 5]
        if not components:
            print("No clusters with ≥5 nodes found")
            return

        self.clusters = list(nx.connected_components(self.G.subgraph(set().union(*components))))
        print(f"Found {len(self.clusters)} clusters")
        self._print_statistics()

    def _print_statistics(self):
        """Виведення статистики"""
        G_filtered = self.G.subgraph(set().union(*self.clusters))

        print(f"Number of clusters: {len(self.clusters)}")
        print(f"Nodes: {G_filtered.number_of_nodes()}")
        print(f"Relations: {G_filtered.number_of_edges()}")
        print(f"Songs: {len(self.song_color_map)}")

        cluster_sizes = [len(c) for c in self.clusters]
        print(f"Cluster sizes:")
        for i, size in enumerate(sorted(cluster_sizes, reverse=True), 1):
            print(f"  {i}: {size} nodes")

    def get_cluster_data(self, cluster_index):
        """Отримання даних конкретного кластеру"""
        if cluster_index < 0 or cluster_index >= len(self.clusters):
            return None

        cluster = self.clusters[cluster_index]
        return {
            'nodes': cluster,
            'graph': self.G.subgraph(cluster),
            'edge_data': self.edge_data,
            'node_songs': self.node_songs,
            'song_color_map': self.song_color_map
        }

    def get_all_clusters_info(self):
        """Отримання інформації про всі кластери"""
        clusters_info = []
        for i, cluster in enumerate(self.clusters):
            G_cluster = self.G.subgraph(cluster)
            clusters_info.append({
                'index': i,
                'node_count': len(cluster),
                'edge_count': G_cluster.number_of_edges(),
                'nodes': cluster
            })
        return clusters_info

    @staticmethod
    def normalize(text):
        """Нормалізація тексту"""
        text = (text or "").lower().strip()
        text = re.sub(r'[^a-z\s]', '', text)
        return re.sub(r'\s+', ' ', text)