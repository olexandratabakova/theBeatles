import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Circle
from matplotlib.lines import Line2D
import networkx as nx


class NetworkVisualizer:
    def __init__(self, calculator, config):
        self.calculator = calculator
        self.config = config
        self.current_cluster_index = 0
        self.cluster_window = None
        self.current_figure = None
        self.return_button = None

    def create_interactive_visualization(self):
        """Створення інтерактивної візуалізації"""
        if not self.calculator.clusters:
            print("No clusters available for visualization")
            return

        self._create_cluster_selection_window()

    def _create_cluster_selection_window(self):
        """Створення вікна вибору кластерів"""
        if self.current_figure:
            plt.close(self.current_figure)

        self.cluster_window = plt.figure(figsize=self.config["window_sizes"]["cluster_selection"])
        self.current_figure = self.cluster_window

        plt.suptitle("Select a cluster to display",
                     fontsize=self.config["font_sizes"]["title"], y=0.95)

        num_clusters = len(self.calculator.clusters)
        cols = min(4, num_clusters)
        rows = (num_clusters + cols - 1) // cols

        for i in range(num_clusters):
            ax = plt.subplot(rows, cols, i + 1)
            self._draw_cluster_preview(i, ax)

        plt.tight_layout(rect=[0, 0, 1, 0.95])
        self.cluster_window.canvas.mpl_connect('pick_event', self._on_cluster_selected)
        plt.show()

    def _draw_cluster_preview(self, cluster_index, ax):
        """Малювання прев'ю кластеру"""
        cluster_data = self.calculator.get_cluster_data(cluster_index)
        if not cluster_data:
            return

        G_cluster = cluster_data['graph']
        pos = nx.spring_layout(G_cluster, seed=42,
                               k=self.config["layout_params"]["k"],
                               iterations=50)

        # Малювання ребер
        edge_colors = [G_cluster[u][v]["color"] for u, v in G_cluster.edges()]
        nx.draw_networkx_edges(G_cluster, pos, ax=ax, alpha=0.6,
                               edge_color=edge_colors, width=1.5)

        # Малювання вузлів
        for node in G_cluster.nodes():
            x, y = pos[node]
            songs = list(cluster_data['node_songs'].get(node, set()))
            if songs:
                color = cluster_data['song_color_map'].get(songs[0], '#cccccc')
                ax.plot(x, y, 'o',
                        markersize=self.config["node_sizes"]["marker_size"],
                        color=color, alpha=0.8,
                        markeredgecolor='black', markeredgewidth=0.5)

        ax.set_title(
            f"Cluster {cluster_index + 1}\n({len(G_cluster.nodes())} nodes, {G_cluster.number_of_edges()} rel.)",
            fontsize=self.config["font_sizes"]["cluster_title"], pad=10)

        ax.axis('off')
        ax.set_xlim(-1.0, 1.0)
        ax.set_ylim(-1.0, 1.0)
        ax.set_picker(True)
        ax.cluster_index = cluster_index

    def _on_cluster_selected(self, event):
        """Обробник вибору кластеру"""
        if hasattr(event.artist, 'cluster_index'):
            cluster_index = event.artist.cluster_index
            if self.cluster_window:
                plt.close(self.cluster_window)
            self._display_cluster_details(cluster_index)

    def _display_cluster_details(self, cluster_index):
        """Відображення деталей кластеру"""
        fig = plt.figure(figsize=self.config["window_sizes"]["cluster_detail"])
        self.current_figure = fig
        ax = plt.axes([0.1, 0.1, 0.65, 0.8])

        cluster_data = self.calculator.get_cluster_data(cluster_index)
        if not cluster_data:
            return

        G_cluster = cluster_data['graph']
        cluster_nodes = cluster_data['nodes']

        # Розрахунок позицій
        pos = self._calculate_positions(G_cluster, cluster_nodes)
        pos = self._improve_layout(G_cluster, pos)

        # Малювання графу
        self._draw_detailed_graph(G_cluster, pos, ax, cluster_data)

        # Додавання легенди
        self._add_side_legend(ax, G_cluster, cluster_data)

        ax.set_title(
            f"Cluster {cluster_index + 1} - {len(cluster_nodes)} nodes, {G_cluster.number_of_edges()} relations",
            fontsize=self.config["font_sizes"]["title"], pad=20, fontweight='bold')
        ax.axis('off')

        # Додавання кнопки повернення
        self._add_return_button(fig)

        plt.show()

    def _calculate_positions(self, G_cluster, cluster_nodes):
        """Розрахунок позицій вузлів"""
        if len(cluster_nodes) >= 30:
            return nx.kamada_kawai_layout(G_cluster)
        else:
            return nx.spring_layout(G_cluster, seed=42,
                                    k=self.config["layout_params"]["k"] * 2,
                                    iterations=self.config["layout_params"]["iterations"])

    def _improve_layout(self, G, pos):
        """Покращення розташування вузлів"""
        nodes = list(G.nodes())
        n = len(nodes)

        if n > 1:
            scale_factor = min(2.0, 1.5 + n * self.config["layout_params"]["scale_factor_multiplier"])
            for node in nodes:
                pos[node] = [coord * scale_factor for coord in pos[node]]

        return pos

    def _draw_detailed_graph(self, G_cluster, pos, ax, cluster_data):
        """Малювання деталізованого графу"""
        # Малювання ребер
        edge_colors = [G_cluster[u][v]["color"] for u, v in G_cluster.edges()]
        nx.draw_networkx_edges(G_cluster, pos, ax=ax, alpha=0.8,
                               edge_color=edge_colors,
                               width=self.config["edge_width"],
                               style='-')

        # Малювання вузлів
        for node in G_cluster.nodes():
            self._draw_detailed_node(node, pos[node], ax, G_cluster, cluster_data)

        # Додавання міток вузлів
        labels = {node: node for node in G_cluster.nodes()}
        nx.draw_networkx_labels(G_cluster, pos, labels, ax=ax,
                                font_size=self.config["font_sizes"]["node_label"],
                                font_weight='bold',
                                bbox=dict(facecolor='white', alpha=0.95,
                                          edgecolor='black', pad=3, boxstyle='round,pad=0.4'))

        # Додавання міток ребер
        self._add_edge_labels(G_cluster, pos, ax, cluster_data)

    def _draw_detailed_node(self, node, position, ax, G_cluster, cluster_data):
        """Малювання деталізованого вузла"""
        x, y = position
        songs = list(cluster_data['node_songs'].get(node, set()))
        if not songs:
            return

        # Розрахунок розміру вузла
        if len(G_cluster.nodes()) >= 30:
            radius = (self.config["node_sizes"]["small_base_radius"] +
                      G_cluster.degree(node) * self.config["node_sizes"]["small_degree_multiplier"])
        else:
            radius = (self.config["node_sizes"]["base_radius"] +
                      G_cluster.degree(node) * self.config["node_sizes"]["degree_multiplier"])

        # Малювання вузла
        if len(songs) == 1:
            color = cluster_data['song_color_map'].get(songs[0], '#cccccc')
            circle = Circle((x, y), radius, color=color, alpha=0.9,
                            edgecolor='black', linewidth=1.2)
            ax.add_patch(circle)
        else:
            start_angle = 0
            for song in songs:
                color = cluster_data['song_color_map'].get(song, '#cccccc')
                angle = 360.0 / len(songs)
                wedge = Wedge((x, y), radius, start_angle, start_angle + angle,
                              facecolor=color, alpha=0.9, edgecolor='black', linewidth=1.0)
                ax.add_patch(wedge)
                start_angle += angle

    def _add_edge_labels(self, G_cluster, pos, ax, cluster_data):
        """Додавання міток до ребер"""
        for (u, v) in G_cluster.edges():
            edge_key = tuple(sorted([u, v]))
            edge_info = cluster_data['edge_data'].get(edge_key, {})
            lexicon = edge_info.get('typical_lexicon', set())

            if lexicon:
                typical_words = [word for word in lexicon if word not in [u, v]]
                typical_words = list(dict.fromkeys(typical_words))[:2]

                if typical_words:
                    label_text = ", ".join(typical_words)
                    x = (pos[u][0] + pos[v][0]) / 2
                    y = (pos[u][1] + pos[v][1]) / 2

                    ax.text(x, y, label_text,
                            fontsize=self.config["font_sizes"]["edge_label"],
                            ha='center', va='center',
                            color='black', alpha=0.8,
                            rotation=0,
                            bbox=dict(boxstyle="round,pad=0.1", facecolor="white",
                                      alpha=0.7, edgecolor='none'))

    def _add_side_legend(self, ax, G_cluster, cluster_data):
        """Додавання бічної легенди"""
        cluster_songs = set()
        for node in G_cluster.nodes():
            cluster_songs.update(cluster_data['node_songs'].get(node, set()))

        legend_elements = []

        # Додавання типів відношень
        for rel_type, color in self.config["relation_colors"].items():
            legend_elements.append(Line2D([0], [0], color=color, lw=4, label=rel_type))

        legend_elements.append(Line2D([0], [0], color='white', lw=0, label=''))

        # Додавання пісень
        for song in sorted(cluster_songs):
            color = cluster_data['song_color_map'].get(song, '#cccccc')
            short_name = song[:20] + "..." if len(song) > 23 else song
            legend_elements.append(Line2D([0], [0], marker='o', color='w',
                                          markerfacecolor=color,
                                          markersize=self.config["legend_marker_size"],
                                          label=short_name))

        legend = ax.legend(handles=legend_elements,
                           loc='center left',
                           bbox_to_anchor=(1.05, 0.5),
                           ncol=1,
                           fontsize=self.config["font_sizes"]["legend"],
                           framealpha=0.95)

    def _add_return_button(self, fig):
        """Додавання кнопки повернення"""
        return_ax = plt.axes(self.config["button_position"])
        self.return_button = plt.Button(return_ax, '← Back',
                                        color='lightgray',
                                        hovercolor='white')
        self.return_button.on_clicked(lambda event: self._on_return_clicked(fig))

    def _on_return_clicked(self, fig):
        """Обробник кнопки повернення"""
        plt.close(fig)
        self._create_cluster_selection_window()