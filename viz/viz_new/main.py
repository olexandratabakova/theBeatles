import json
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Circle
from matplotlib.lines import Line2D
from matplotlib.widgets import Button
from collections import defaultdict
import numpy as np

# Конфігурація
CONFIG = {
    "relations_path": "relations_ver4.json",
    "songs_path": "songs_TheBeatles.json",
    "font_sizes": {
        "title": 16,
        "cluster_title": 10,
        "node_label": 13,
        "edge_label": 10,
        "legend": 9,
        "button": 10,
        "period_title": 18,
        "detail_title": 16
    },
    "node_sizes": {
        "base_radius": 0.05,
        "degree_multiplier": 0.018,
        "small_base_radius": 0.06,
        "small_degree_multiplier": 0.014,
        "marker_size": 16
    },
    "edge_width": 2.5,
    "window_sizes": {
        "period_selection": (14, 9),
        "period_clusters": (18, 14),
        "cluster_detail": (16, 10),
        "period_preview": (12, 8)
    },
    "button_position": [0.85, 0.02, 0.12, 0.04],
    "legend_marker_size": 10,
    "layout_params": {
        "k": 1.5,
        "iterations": 80,
        "scale_factor_multiplier": 0.02
    },
    "periods": {
        "1960-1962": (1960, 1962),
        "1963-1964": (1963, 1964),
        "1965-1967": (1965, 1967),
        "1968-1970": (1968, 1970)
    },
    "relation_colors": {
        "co-occurrence": "#1f77b4",
        "thematic": "#ff7f0e",
        "emotional": "#2ca02c",
        "symbolic": "#d62728",
        "lexical": "#9467bd"
    },
    "visualization": {
        "min_cluster_size": 3,
        "max_clusters_per_page": 6,
        "rows": 2,
        "cols": 3,
        "cluster_spacing": 0.15
    }
}


class PeriodNetworkAnalyzer:
    def __init__(self, config):
        self.config = config
        self.relations = []
        self.songs = []
        self.node_songs = defaultdict(set)
        self.song_colors = {}
        self.period_graphs = {}
        self.period_clusters = {}

    def load_data(self):
        """Load data from files"""
        try:
            # Load relations
            with open(self.config["relations_path"], 'r', encoding='utf-8') as f:
                self.relations = json.load(f)
                print(f"Loaded {len(self.relations)} relations")

            # Load songs
            with open(self.config["songs_path"], 'r', encoding='utf-8') as f:
                songs_data = json.load(f)
                self.songs = songs_data.get("songs", [])
                print(f"Loaded {len(self.songs)} songs")

            # Create song color map
            self._create_song_colors()
            # Build graphs for each period
            self._build_period_graphs()
            # Find clusters for each period
            self._find_clusters_for_periods()

        except FileNotFoundError as e:
            print(f"Error loading data: {e}")
            raise

    def _create_song_colors(self):
        """Create unique colors for songs"""
        song_titles = set()
        for relation in self.relations:
            if 'song_title' in relation:
                song_titles.add(relation['song_title'])

        for song in self.songs:
            song_titles.add(song.get('title', ''))

        color_palette = plt.cm.tab20.colors
        for i, song in enumerate(sorted(song_titles)):
            if song:
                self.song_colors[song] = color_palette[i % len(color_palette)]

    def _build_period_graphs(self):
        """Build graphs for each period"""
        for period_name in self.config["periods"]:
            self.period_graphs[period_name] = nx.Graph()

        for relation in self.relations:
            node1 = relation.get('node1', '').lower()
            node2 = relation.get('node2', '').lower()
            rel_type = relation.get('relation_type', 'co-occurrence')
            song_title = relation.get('song_title', '')
            song_year = relation.get('song_year')

            if not node1 or not node2 or not song_title:
                continue

            period_name = None
            for period, (start, end) in self.config["periods"].items():
                if song_year and start <= song_year <= end:
                    period_name = period
                    break

            if not period_name:
                continue

            G = self.period_graphs[period_name]

            if not G.has_node(node1):
                G.add_node(node1, songs=set())
            if not G.has_node(node2):
                G.add_node(node2, songs=set())

            G.nodes[node1]['songs'].add(song_title)
            G.nodes[node2]['songs'].add(song_title)

            if not G.has_edge(node1, node2):
                G.add_edge(node1, node2,
                           relations=[],
                           typical_lexicon=set(),
                           color=self.config["relation_colors"].get(rel_type, "#cccccc"))

            edge_data = G.edges[node1, node2]
            edge_data['relations'].append(relation)

            if 'typical_lexicon' in relation:
                lexicon = set(relation['typical_lexicon'])
                edge_data['typical_lexicon'].update(lexicon)

            if 'color' not in edge_data:
                edge_data['color'] = self.config["relation_colors"].get(rel_type, "#cccccc")

    def _find_clusters_for_periods(self):
        """Find clusters (connected components) for each period"""
        for period_name, G in self.period_graphs.items():
            if G.number_of_nodes() == 0:
                self.period_clusters[period_name] = []
                continue

            # Find all connected components
            components = list(nx.connected_components(G))

            # Filter by minimum size
            min_size = self.config["visualization"]["min_cluster_size"]
            components = [comp for comp in components if len(comp) >= min_size]

            # Sort by size (largest first)
            components.sort(key=len, reverse=True)

            # Create subgraphs for each cluster
            clusters = []
            for i, component_nodes in enumerate(components):
                subgraph = G.subgraph(component_nodes).copy()

                # Add attributes
                for node in subgraph.nodes():
                    if 'songs' in G.nodes[node]:
                        subgraph.nodes[node]['songs'] = G.nodes[node]['songs'].copy()

                clusters.append({
                    'index': i,
                    'graph': subgraph,
                    'nodes': list(component_nodes),
                    'size': len(component_nodes),
                    'edges': subgraph.number_of_edges()
                })

            self.period_clusters[period_name] = clusters

            # Statistics
            print(f"Period {period_name}: {len(clusters)} clusters, "
                  f"{sum(c['size'] for c in clusters)} total nodes")

    def get_period_clusters(self, period_name):
        """Get all clusters for a period"""
        return self.period_clusters.get(period_name, [])

    def get_cluster_data(self, period_name, cluster_index):
        """Get detailed data for a specific cluster"""
        clusters = self.period_clusters.get(period_name, [])
        if cluster_index < 0 or cluster_index >= len(clusters):
            return None

        cluster = clusters[cluster_index]
        G = cluster['graph']

        # Prepare data for visualization
        cluster_data = {
            'graph': G,
            'index': cluster['index'],
            'nodes': cluster['nodes'],
            'size': cluster['size'],
            'edges': cluster['edges'],
            'period': period_name,
            'node_songs': {},
            'song_color_map': self.song_colors,
            'edge_data': {}
        }

        # Collect songs for each node
        for node in G.nodes():
            if 'songs' in G.nodes[node]:
                cluster_data['node_songs'][node] = G.nodes[node]['songs']
            else:
                cluster_data['node_songs'][node] = set()

        # Collect edge data
        for u, v in G.edges():
            edge_key = tuple(sorted([u, v]))
            edge_attrs = G.edges[u, v]

            cluster_data['edge_data'][edge_key] = {
                'typical_lexicon': list(edge_attrs.get('typical_lexicon', set()))[:10],
                'color': edge_attrs.get('color', '#cccccc')
            }

        return cluster_data


class PeriodNetworkVisualizer:
    def __init__(self, analyzer, config):
        self.analyzer = analyzer
        self.config = config
        self.current_period = None
        self.current_figure = None
        self.return_button = None

    def create_interactive_period_visualization(self):
        """Create interactive visualization by periods"""
        self._create_period_selection_window()

    def _create_period_selection_window(self):
        """Create period selection window"""
        if self.current_figure:
            plt.close(self.current_figure)

        fig = plt.figure(figsize=self.config["window_sizes"]["period_selection"])
        self.current_figure = fig

        plt.suptitle("Select a period to view all clusters",
                     fontsize=self.config["font_sizes"]["title"], y=0.95)

        periods = list(self.config["periods"].keys())
        num_periods = len(periods)
        cols = min(2, num_periods)
        rows = (num_periods + cols - 1) // cols

        for i, period_name in enumerate(periods):
            ax = plt.subplot(rows, cols, i + 1)
            self._draw_period_preview(period_name, ax)

        plt.tight_layout(rect=[0, 0, 1, 0.95])
        fig.canvas.mpl_connect('pick_event', self._on_period_selected)
        plt.show()

    def _draw_period_preview(self, period_name, ax):
        """Draw period preview"""
        clusters = self.analyzer.get_period_clusters(period_name)

        if not clusters:
            ax.text(0.5, 0.5,
                    f"No clusters\nfor {period_name}\n(min size: {self.config['visualization']['min_cluster_size']} nodes)",
                    ha='center', va='center', fontsize=10, color='gray')
            ax.set_title(f"{period_name}\n(No clusters)",
                         fontsize=self.config["font_sizes"]["period_title"], pad=10)
            ax.axis('off')
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            return

        # Draw simple visualization of all clusters
        total_nodes = sum(cluster['size'] for cluster in clusters)
        total_edges = sum(cluster['edges'] for cluster in clusters)

        # Draw circles representing clusters
        max_clusters = 6  # Show up to 6 clusters in preview
        for i, cluster in enumerate(clusters[:max_clusters]):
            # Calculate position in a circle
            angle = 2 * np.pi * i / min(len(clusters), max_clusters)
            x = np.cos(angle) * 0.3
            y = np.sin(angle) * 0.3

            # Draw cluster circle
            radius = 0.1 + 0.05 * np.log(cluster['size'] + 1)
            circle = Circle((x, y), radius,
                            color=plt.cm.Set3(i % 12),
                            alpha=0.7,
                            edgecolor='black',
                            linewidth=1)
            ax.add_patch(circle)

            # Add cluster size label
            ax.text(x, y, str(cluster['size']),
                    fontsize=9, ha='center', va='center',
                    fontweight='bold')

        # Add "..." if there are more clusters
        if len(clusters) > max_clusters:
            ax.text(0, -0.45, f"+{len(clusters) - max_clusters} more clusters",
                    fontsize=8, ha='center', va='center', color='gray')

        ax.set_title(f"{period_name}\n{len(clusters)} clusters, {total_nodes} nodes, {total_edges} edges",
                     fontsize=self.config["font_sizes"]["period_title"], pad=15)

        ax.axis('off')
        ax.set_xlim(-1.0, 1.0)
        ax.set_ylim(-1.0, 1.0)
        ax.set_picker(True)
        ax.period_name = period_name

    def _on_period_selected(self, event):
        """Handle period selection"""
        if hasattr(event.artist, 'period_name'):
            period_name = event.artist.period_name

            if self.current_figure:
                plt.close(self.current_figure)

            self._display_all_clusters(period_name)

    def _display_all_clusters(self, period_name):
        """Display all clusters for a period on one page"""
        clusters = self.analyzer.get_period_clusters(period_name)

        if not clusters:
            fig = plt.figure(figsize=self.config["window_sizes"]["period_clusters"])
            ax = plt.gca()
            ax.text(0.5, 0.5,
                    f"No clusters found for period {period_name}\n(minimum cluster size: {self.config['visualization']['min_cluster_size']} nodes)",
                    ha='center', va='center', fontsize=12, color='gray')
            ax.set_title(f"Period {period_name}",
                         fontsize=self.config["font_sizes"]["title"], pad=20)
            ax.axis('off')
            self._add_return_button(fig, lambda: self._create_period_selection_window())
            plt.show()
            return

        # Determine layout
        rows = self.config["visualization"]["rows"]
        cols = self.config["visualization"]["cols"]
        clusters_per_page = rows * cols

        # For now, just show first page
        clusters_to_show = clusters[:clusters_per_page]

        # Create figure
        fig = plt.figure(figsize=self.config["window_sizes"]["period_clusters"])
        self.current_figure = fig

        plt.suptitle(f"Period {period_name} - All Clusters",
                     fontsize=self.config["font_sizes"]["period_title"], y=0.98)

        # Display each cluster in its own subplot
        for i, cluster in enumerate(clusters_to_show):
            ax = plt.subplot(rows, cols, i + 1)
            self._draw_cluster_preview(period_name, cluster['index'], ax)

        # Add overall statistics
        total_nodes = sum(c['size'] for c in clusters)
        total_edges = sum(c['edges'] for c in clusters)

        stats_text = f"Total: {len(clusters)} clusters, {total_nodes} nodes, {total_edges} edges"
        if len(clusters) > clusters_per_page:
            stats_text += f" (showing first {clusters_per_page})"

        plt.figtext(0.5, 0.02, stats_text, ha='center',
                    fontsize=self.config["font_sizes"]["cluster_title"] - 1,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgray", alpha=0.7))

        plt.tight_layout(rect=[0, 0.05, 1, 0.95])

        # Add return button
        self._add_return_button(fig, lambda: self._create_period_selection_window())

        # Connect click event
        fig.canvas.mpl_connect('pick_event',
                               lambda event: self._on_cluster_selected(event, period_name))

        plt.show()

    def _draw_cluster_preview(self, period_name, cluster_index, ax):
        """Draw a cluster preview (clickable)"""
        cluster_data = self.analyzer.get_cluster_data(period_name, cluster_index)
        if not cluster_data:
            return

        G = cluster_data['graph']

        # Calculate positions
        pos = nx.spring_layout(G, seed=cluster_index,
                               k=self.config["layout_params"]["k"],
                               iterations=50)

        # Draw edges
        edge_colors = []
        for u, v in G.edges():
            if G.has_edge(u, v):
                edge_colors.append(G.edges[u, v].get('color', '#cccccc'))

        if edge_colors:
            nx.draw_networkx_edges(G, pos, ax=ax, alpha=0.7,
                                   edge_color=edge_colors,
                                   width=1.5)

        # Draw nodes
        for node in G.nodes():
            x, y = pos[node]
            songs = list(cluster_data['node_songs'].get(node, set()))
            if songs:
                song_color = cluster_data['song_color_map'].get(songs[0], '#cccccc')
                ax.plot(x, y, 'o',
                        markersize=self.config["node_sizes"]["marker_size"],
                        color=song_color, alpha=0.8,
                        markeredgecolor='black', markeredgewidth=0.5)

        # Cluster title
        ax.set_title(f"Cluster {cluster_index + 1}\n({cluster_data['size']} nodes, {cluster_data['edges']} edges)",
                     fontsize=self.config["font_sizes"]["cluster_title"], pad=10)

        ax.axis('off')
        ax.set_xlim(-1.2, 1.2)
        ax.set_ylim(-1.2, 1.2)
        ax.set_picker(True)
        ax.cluster_data = cluster_data
        ax.period_name = period_name

    def _on_cluster_selected(self, event, period_name):
        """Handle cluster selection"""
        if hasattr(event.artist, 'cluster_data'):
            cluster_data = event.artist.cluster_data

            if self.current_figure:
                plt.close(self.current_figure)

            self._display_cluster_detail(cluster_data, period_name)

    def _display_cluster_detail(self, cluster_data, period_name):
        """Display detailed view of a single cluster"""
        fig = plt.figure(figsize=self.config["window_sizes"]["cluster_detail"])
        self.current_figure = fig
        ax = plt.axes([0.1, 0.1, 0.65, 0.8])

        G = cluster_data['graph']

        # Calculate positions
        pos = nx.spring_layout(G, seed=42,
                               k=self.config["layout_params"]["k"] * 2,
                               iterations=self.config["layout_params"]["iterations"])

        # Draw detailed graph
        self._draw_detailed_graph(G, pos, ax, cluster_data)

        # Title
        title = f"Period {period_name} - Cluster {cluster_data['index'] + 1}\n"
        title += f"{cluster_data['size']} nodes, {cluster_data['edges']} relations"
        ax.set_title(title, fontsize=self.config["font_sizes"]["detail_title"],
                     pad=20, fontweight='bold')

        # Add legend
        self._add_detailed_legend(ax, G, cluster_data, period_name)

        ax.axis('off')

        # Add return button
        self._add_return_button(fig, lambda: self._display_all_clusters(period_name))

        plt.show()

    def _draw_detailed_graph(self, G, pos, ax, cluster_data):
        """Draw detailed graph with edge labels on the edges"""
        # Draw edges
        edge_colors = []
        for u, v in G.edges():
            if G.has_edge(u, v):
                edge_colors.append(G.edges[u, v].get('color', '#cccccc'))

        nx.draw_networkx_edges(G, pos, ax=ax, alpha=0.8,
                               edge_color=edge_colors,
                               width=self.config["edge_width"],
                               style='-')

        # Draw nodes
        for node in G.nodes():
            self._draw_detailed_node(node, pos[node], ax, G, cluster_data)

        # Add node labels
        labels = {node: node for node in G.nodes()}
        nx.draw_networkx_labels(G, pos, labels, ax=ax,
                                font_size=self.config["font_sizes"]["node_label"],
                                font_weight='bold',
                                bbox=dict(facecolor='white', alpha=0.95,
                                          edgecolor='black', pad=3, boxstyle='round,pad=0.4'))

        # Add edge labels DIRECTLY ON THE EDGES
        self._add_edge_labels_on_edges(G, pos, ax, cluster_data)

    def _draw_detailed_node(self, node, position, ax, G, cluster_data):
        """Draw detailed node"""
        x, y = position
        songs = list(cluster_data['node_songs'].get(node, set()))
        if not songs:
            return

        # Calculate node size
        if len(G.nodes()) >= 30:
            radius = (self.config["node_sizes"]["small_base_radius"] +
                      G.degree(node) * self.config["node_sizes"]["small_degree_multiplier"])
        else:
            radius = (self.config["node_sizes"]["base_radius"] +
                      G.degree(node) * self.config["node_sizes"]["degree_multiplier"])

        # Draw node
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

    def _add_edge_labels_on_edges(self, G, pos, ax, cluster_data):
        """Add edge labels directly on the edges (not offset)"""
        for (u, v) in G.edges():
            edge_key = tuple(sorted([u, v]))
            edge_info = cluster_data['edge_data'].get(edge_key, {})
            lexicon = edge_info.get('typical_lexicon', [])

            if lexicon:
                typical_words = [word for word in lexicon if word not in [u, v]]
                typical_words = list(dict.fromkeys(typical_words))[:2]

                if typical_words:
                    label_text = ", ".join(typical_words)
                    x = (pos[u][0] + pos[v][0]) / 2
                    y = (pos[u][1] + pos[v][1]) / 2

                    # Calculate edge direction for rotation
                    dx = pos[v][0] - pos[u][0]
                    dy = pos[v][1] - pos[u][1]

                    # Calculate rotation angle in degrees
                    angle = np.degrees(np.arctan2(dy, dx))

                    # Adjust angle for readability (text shouldn't be upside down)
                    if angle > 90 or angle < -90:
                        angle += 180

                    # Place label directly on the edge
                    ax.text(x, y, label_text,
                            fontsize=self.config["font_sizes"]["edge_label"],
                            ha='center', va='center',
                            color='black', alpha=0.9,
                            rotation=angle,
                            bbox=dict(boxstyle="round,pad=0.2",
                                      facecolor="white", alpha=0.95,
                                      edgecolor=edge_info.get('color', '#cccccc'),
                                      linewidth=1.0))

    def _add_detailed_legend(self, ax, G, cluster_data, period_name):
        """Add detailed legend for cluster view"""
        # Collect all songs in the cluster
        all_songs = set()
        for songs in cluster_data['node_songs'].values():
            all_songs.update(songs)

        legend_elements = []

        # Period and cluster info
        legend_elements.append(Line2D([0], [0], color='white', lw=0,
                                      label=f"Period: {period_name}"))
        legend_elements.append(Line2D([0], [0], color='white', lw=0,
                                      label=f"Cluster: {cluster_data['index'] + 1}"))
        legend_elements.append(Line2D([0], [0], color='white', lw=0,
                                      label=f"Nodes: {G.number_of_nodes()}"))
        legend_elements.append(Line2D([0], [0], color='white', lw=0,
                                      label=f"Edges: {G.number_of_edges()}"))

        legend_elements.append(Line2D([0], [0], color='white', lw=0, label=''))

        # Relation types
        legend_elements.append(Line2D([0], [0], color='white', lw=0,
                                      label="Relation Types:"))
        for rel_type, color in self.config["relation_colors"].items():
            legend_elements.append(Line2D([0], [0], color=color, lw=4, label=rel_type))

        legend_elements.append(Line2D([0], [0], color='white', lw=0, label=''))

        # Songs in this cluster
        if all_songs:
            legend_elements.append(Line2D([0], [0], color='white', lw=0,
                                          label=f"Songs in cluster ({len(all_songs)}):"))
            for song in sorted(all_songs)[:8]:  # Limit to 8 songs
                color = cluster_data['song_color_map'].get(song, '#cccccc')
                song_display = song.split('(')[0].strip() if '(' in song else song
                short_name = song_display[:15] + "..." if len(song_display) > 18 else song_display
                legend_elements.append(Line2D([0], [0], marker='o', color='w',
                                              markerfacecolor=color,
                                              markersize=self.config["legend_marker_size"],
                                              label=short_name))

            if len(all_songs) > 8:
                legend_elements.append(Line2D([0], [0], color='white', lw=0,
                                              label=f"...and {len(all_songs) - 8} more"))

        legend = ax.legend(handles=legend_elements,
                           loc='center left',
                           bbox_to_anchor=(1.05, 0.5),
                           ncol=1,
                           fontsize=self.config["font_sizes"]["legend"],
                           framealpha=0.95)

    def _add_return_button(self, fig, callback):
        """Add return button with custom callback"""
        return_ax = plt.axes(self.config["button_position"])
        self.return_button = Button(return_ax, '← Back',
                                    color='lightgray',
                                    hovercolor='white')
        self.return_button.on_clicked(lambda event: callback())

    def _on_return_clicked(self, fig):
        """Handle return button click"""
        plt.close(fig)
        self._create_period_selection_window()


def main():
    """Main function"""
    print("=" * 60)
    print("THE BEATLES NETWORK VISUALIZATION - ALL CLUSTERS BY PERIOD")
    print("=" * 60)
    print("Loading data...")

    analyzer = PeriodNetworkAnalyzer(CONFIG)

    try:
        analyzer.load_data()
    except Exception as e:
        print(f"Error loading data: {e}")
        print("\nMake sure these files are in the current folder:")
        print(f"- {CONFIG['relations_path']}")
        print(f"- {CONFIG['songs_path']}")
        print("\nPress Enter to exit...")
        input()
        return

    print("\n" + "=" * 60)
    print("Available periods with clusters:")
    print("=" * 60)

    for period in CONFIG["periods"]:
        clusters = analyzer.get_period_clusters(period)
        if clusters:
            total_nodes = sum(c['size'] for c in clusters)
            total_edges = sum(c['edges'] for c in clusters)
            print(f"• {period}: {len(clusters)} clusters, {total_nodes} nodes, {total_edges} edges")
        else:
            print(f"• {period}: No clusters (min size: {CONFIG['visualization']['min_cluster_size']} nodes)")

    print("\n" + "=" * 60)
    print("Creating visualization...")
    print("=" * 60)
    print("\nINSTRUCTIONS:")
    print("1. Click on a period to view all its clusters")
    print("2. Click on any cluster to see detailed view")
    print("3. In detailed view, edge labels are ON the edges")
    print("4. Use 'Back' button to return")
    print("=" * 60)

    visualizer = PeriodNetworkVisualizer(analyzer, CONFIG)
    visualizer.create_interactive_period_visualization()


if __name__ == "__main__":
    main()