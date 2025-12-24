import networkx as nx
import matplotlib.pyplot as plt
import json
from matplotlib.lines import Line2D
import re
import numpy as np
from matplotlib.patches import Wedge
import os

NODE_DISTANCE = 10

# Параметри файлів (покладіть songs_TheBeatles.json поруч з relations файлом або вкажіть шлях)
RELATIONS_PATH = "../texts_result/relations_ver3.json"
SONGS_PATH = "../texts_result/songs_TheBeatles.json"

# --- Завантаження relations ---
with open(RELATIONS_PATH, "r", encoding="utf-8") as f:
    relations = json.load(f)


def normalize(text):
    text = (text or "").lower().strip()
    text = re.sub(r'[^a-z\s]', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text


relation_colors = {
    "co-occurrence": "#8ecae6",
    "metaphoric": "#ffb703",
    "emotional_association": "#fb8500",
}

# Генеруємо 29 унікальних кольорів для пісень
song_colors = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
    "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
    "#aec7e8", "#ffbb78", "#98df8a", "#ff9896", "#c5b0d5",
    "#c49c94", "#f7b6d2", "#c7c7c7", "#dbdb8d", "#9edae5",
    "#393b79", "#637939", "#8c6d31", "#843c39", "#7b4173",
    "#5254a3", "#8ca252", "#bd9e39", "#ad494a"
]

G = nx.Graph()
merge_map = {}

# Збираємо інформацію про пісні
songs = set()
node_songs = {}  # Словник для зберігання пісень, пов'язаних з кожним вузлом

for rel in relations:
    n1, n2 = normalize(rel.get("node1", "")), normalize(rel.get("node2", ""))
    merge_map[rel.get("node1", "")] = n1
    merge_map[rel.get("node2", "")] = n2
    color = relation_colors.get(rel.get("relation_type"), "gray")
    label = rel.get("symbolic_layer", "")
    song_title = rel.get("song_title", "Unknown")

    # Додаємо пісню до загального списку
    songs.add(song_title)

    # Додаємо пісню до вузлів
    if n1 not in node_songs:
        node_songs[n1] = set()
    if n2 not in node_songs:
        node_songs[n2] = set()

    node_songs[n1].add(song_title)
    node_songs[n2].add(song_title)

    G.add_edge(n1, n2, label=label, color=color)

# --- Завантаження файлу пісень і підрахунок кількості слів ---
song_word_counts = {}
if os.path.exists(SONGS_PATH):
    try:
        with open(SONGS_PATH, 'r', encoding='utf-8') as f:
            songs_data = json.load(f)

        # Очікуємо структуру: список об'єктів з ключами title і lyrics або text
        if isinstance(songs_data, dict):
            # Можлива структура {"songs": [...]}
            for key in ("songs", "data", "tracks"):
                if key in songs_data and isinstance(songs_data[key], list):
                    songs_list = songs_data[key]
                    break
            else:
                # Якщо це мапа заголовок->текст
                songs_list = []
                for k, v in songs_data.items():
                    songs_list.append({"title": k, "lyrics": v})
        elif isinstance(songs_data, list):
            songs_list = songs_data
        else:
            songs_list = []

        for item in songs_list:
            title = item.get('title') or item.get('song_title') or item.get('name') or 'Unknown'
            # Знайдемо текст у кількох можливих полях
            text = item.get('lyrics') or item.get('text') or item.get('content') or item.get('words') or ''
            if isinstance(text, list):
                text = ' '.join(text)
            if text is None:
                text = ''
            # Нормалізуємо і рахуємо слова
            t = re.sub(r"[^a-zA-Z0-9\sа-яА-ЯёЁіІїЇєЄ'-]", ' ', str(text))
            t = re.sub(r'\s+', ' ', t).strip()
            count = len(t.split()) if t else 0
            song_word_counts[title] = count
    except Exception as e:
        print("Не вдалося прочитати файл пісень:", e)
else:
    print(f"Файл пісень не знайдено за шляхом: {SONGS_PATH}. Підрахунок слів виконано тільки по заголовках в relations.")

# Якщо не знайшли ліріксів, намагаємось приписати мінімальний ваговий коефіцієнт 1 для наявних пісень
for s in songs:
    if s not in song_word_counts:
        song_word_counts[s] = 1

# Створюємо словник кольорів для пісень
song_color_map = {}
for i, song in enumerate(sorted(songs)):
    song_color_map[song] = song_colors[i % len(song_colors)]

connected_components = [c for c in nx.connected_components(G) if len(c) >= 3]
filtered_nodes = set().union(*connected_components) if connected_components else set()
G_filtered = G.subgraph(filtered_nodes)
components = list(nx.connected_components(G_filtered))


def improved_layout(G, k=1.2, iterations=200):
    pos = nx.spring_layout(G, k=k, iterations=iterations, threshold=1e-4, seed=42, scale=2)
    return optimize_layout(G, pos, additional_iterations=100)


def optimize_layout(G, pos, additional_iterations=100):
    nodes = list(G.nodes())
    edges = list(G.edges())
    pos = pos.copy()

    for iteration in range(additional_iterations):
        total_force = {node: np.array([0.0, 0.0]) for node in nodes}

        for i, node1 in enumerate(nodes):
            for j, node2 in enumerate(nodes):
                if i >= j:
                    continue
                x1, y1 = pos[node1]
                x2, y2 = pos[node2]
                dx, dy = x1 - x2, y1 - y2
                distance = max(np.sqrt(dx * dx + dy * dy), 0.1)

                repulsion_force = 2.0 / (distance * distance) if distance < 0.5 else 0.5 / (distance * distance)
                total_force[node1] += np.array([dx / distance * repulsion_force, dy / distance * repulsion_force])
                total_force[node2] -= np.array([dx / distance * repulsion_force, dy / distance * repulsion_force])

        for u, v in edges:
            x1, y1 = pos[u]
            x2, y2 = pos[v]
            dx, dy = x1 - x2, y1 - y2
            distance = max(np.sqrt(dx * dx + dy * dy), 0.1)

            attraction_force = distance * 0.3
            total_force[u] -= np.array([dx / distance * attraction_force, dy / distance * attraction_force])
            total_force[v] += np.array([dx / distance * attraction_force, dy / distance * attraction_force])

        damping = 0.1 * (1 - iteration / additional_iterations)
        for node in nodes:
            force_magnitude = np.sqrt(total_force[node][0] ** 2 + total_force[node][1] ** 2)
            if force_magnitude > 0.3:
                total_force[node] = total_force[node] / force_magnitude * 0.3
            pos[node] = (pos[node][0] + total_force[node][0] * damping,
                         pos[node][1] + total_force[node][1] * damping)

    return pos


def separate_clusters_layout(G, components, horizontal_spacing=3.0, vertical_spacing=2.0):
    base_pos = improved_layout(G, k=NODE_DISTANCE, iterations=200)

    cluster_data = []
    for cluster in components:
        cluster_nodes = list(cluster)

        x_coords = [base_pos[node][0] for node in cluster_nodes]
        y_coords = [base_pos[node][1] for node in cluster_nodes]

        center_x = (max(x_coords) + min(x_coords)) / 2
        center_y = (max(y_coords) + min(y_coords)) / 2
        width = max(x_coords) - min(x_coords)
        height = max(y_coords) - min(y_coords)

        cluster_data.append({
            'nodes': cluster_nodes,
            'center': (center_x, center_y),
            'width': width,
            'height': height,
            'original_pos': {node: base_pos[node] for node in cluster_nodes}
        })

    cluster_data.sort(key=lambda x: len(x['nodes']), reverse=True)

    separated_pos = {}
    cols = int(np.ceil(np.sqrt(len(components)))) if components else 1
    rows = int(np.ceil(len(components) / cols)) if components else 1

    for i, cluster in enumerate(cluster_data):
        row = i // cols
        col = i % cols

        new_center_x = col * horizontal_spacing
        new_center_y = row * vertical_spacing

        old_center_x, old_center_y = cluster['center']
        shift_x = new_center_x - old_center_x
        shift_y = new_center_y - old_center_y

        for node in cluster['nodes']:
            old_x, old_y = cluster['original_pos'][node]
            separated_pos[node] = (old_x + shift_x, old_y + shift_y)

    return separated_pos


def adjust_positions_for_labels(pos, G, min_distance=0.4):
    pos_new = pos.copy()
    nodes = list(G.nodes())

    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            node1, node2 = nodes[i], nodes[j]
            x1, y1 = pos_new[node1]
            x2, y2 = pos_new[node2]
            dx, dy = x1 - x2, y1 - y2
            distance = np.sqrt(dx * dx + dy * dy)

            if distance < min_distance:
                if abs(dx) < 0.01 and abs(dy) < 0.01:
                    dx, dy = 0.1, 0.1
                    distance = np.sqrt(dx * dx + dy * dy)

                factor = (min_distance - distance) / distance
                move_x, move_y = dx * factor * 0.3, dy * factor * 0.3
                pos_new[node1] = (x1 + move_x, y1 + move_y)
                pos_new[node2] = (x2 - move_x, y2 - move_y)

    return pos_new


pos = separate_clusters_layout(G_filtered, components, horizontal_spacing=4.0, vertical_spacing=3.0)
pos = adjust_positions_for_labels(pos, G_filtered)

node_degrees = dict(G_filtered.degree())
edge_colors = [G_filtered[u][v]["color"] for u, v in G_filtered.edges()]

# Підрахунок загальної ваги пісень для кожного вузла (сума слів пісень вузла)
node_song_word_sum = {}
for node in G_filtered.nodes():
    songs_for_node = node_songs.get(node, set())
    total = sum(song_word_counts.get(s, 1) for s in songs_for_node)
    node_song_word_sum[node] = total

# Нормалізація для масштабування радіусів (щоб не було занадто великих кружків)
all_sums = list(node_song_word_sum.values()) if node_song_word_sum else [1]
min_sum, max_sum = min(all_sums), max(all_sums)

plt.figure(figsize=(20, 16))

nx.draw_networkx_edges(G_filtered, pos, alpha=0.6, edge_color=edge_colors, width=1.2)


def draw_node_with_multiple_songs(node, pos, songs, radius_base=0.15):
    x, y = pos[node]
    song_list = list(songs)
    num_songs = len(song_list)

    # Ваги пісень у вузлі (кількість слів)
    weights = [song_word_counts.get(s, 1) for s in song_list]
    total_weight = sum(weights) if sum(weights) > 0 else 1

    # Відносні частки для клинів
    fractions = [w / total_weight for w in weights]

    # Розмір вузла базується на сумі слів (з нормалізацією)
    node_total = node_song_word_sum.get(node, 1)
    if max_sum != min_sum:
        scale = (node_total - min_sum) / (max_sum - min_sum)
    else:
        scale = 0.5
    radius = radius_base + scale * 0.35 + node_degrees.get(node, 0) * 0.01

    if num_songs == 1:
        color = song_color_map[song_list[0]]
        circle = plt.Circle((x, y), radius, color=color, alpha=0.9, edgecolor='black', linewidth=0.6)
        plt.gca().add_patch(circle)
    else:
        # Малюємо клини пропорційно кількості слів у пісні
        start_angle = 0
        for song, frac in zip(song_list, fractions):
            angle = 360.0 * frac
            color = song_color_map.get(song, '#cccccc')
            wedge = Wedge((x, y), radius, start_angle, start_angle + angle,
                          facecolor=color, alpha=0.9, edgecolor='black', linewidth=0.4)
            plt.gca().add_patch(wedge)
            start_angle += angle


for node in G_filtered.nodes():
    songs_for_node = node_songs.get(node, set())
    valid_songs = [song for song in songs_for_node if song in song_color_map]
    if valid_songs:
        draw_node_with_multiple_songs(node, pos, valid_songs)


node_labels = {}
for node in G_filtered.nodes():
    if len(node) > 25:
        words = node.split()
        shortened = ""
        for word in words:
            if len(shortened + word) <= 22:
                shortened += word + " "
            else:
                break
        node_labels[node] = shortened.strip() + "..."
    elif len(node) > 20:
        node_labels[node] = node[:18] + "..."
    else:
        node_labels[node] = node

nx.draw_networkx_labels(G_filtered, pos, labels=node_labels, font_size=7, font_weight='bold',
                        bbox=dict(facecolor='white', alpha=0.8, edgecolor='none', boxstyle='round,pad=0.3'))

edge_labels = nx.get_edge_attributes(G_filtered, "label")
formatted_edge_labels = {}
for edge, label in edge_labels.items():
    label_str = str(label)
    if len(label_str) > 20:
        words = label_str.split()
        lines = []
        current_line = ""
        for word in words:
            if len(current_line + word) <= 15:
                current_line += word + " "
            else:
                if current_line:
                    lines.append(current_line.strip())
                current_line = word + " "
                if len(lines) >= 2:
                    break
        if current_line and len(lines) < 3:
            lines.append(current_line.strip())
        formatted_edge_labels[edge] = "\n".join(lines)
    elif len(label_str) > 10:
        words = label_str.split()
        if len(words) > 1:
            mid = len(words) // 2
            formatted_edge_labels[edge] = " ".join(words[:mid]) + "\n" + " ".join(words[mid:])
        else:
            formatted_edge_labels[edge] = label_str
    else:
        formatted_edge_labels[edge] = label_str

# Малюємо мітки ребер з кращим позиціонуванням
if formatted_edge_labels:
    nx.draw_networkx_edge_labels(G_filtered, pos, edge_labels=formatted_edge_labels,
                                 font_size=5, font_color="dimgray",
                                 bbox=dict(facecolor='white', alpha=0.7, edgecolor='none',
                                           boxstyle='round,pad=0.2'))

# Легенда для типів зв'язків
relation_legend = [Line2D([0], [0], color=color, lw=2, label=typ) for typ, color in relation_colors.items()]

# Легенда для пісень (показуємо перші 15 за алфавітом)
song_legend_items = []
for i, (song, color) in enumerate(list(song_color_map.items())[:15]):
    song_legend_items.append(Line2D([0], [0], marker='o', color='w', label=song,
                                    markerfacecolor=color, markersize=8))

plt.legend(handles=relation_legend + song_legend_items, title="Легенда карти",
           loc="center left", frameon=True, bbox_to_anchor=(1, 0.5))

plt.axis('off')
plt.tight_layout()
plt.subplots_adjust(right=0.85)
plt.show()

# --- Друк статистики для кількісного аналізу ---
print(f"Загальна кількість кластерів: {len(components)}")
print(f"Загальна кількість вузлів: {G_filtered.number_of_nodes()}")
print(f"Загальна кількість ребер: {G_filtered.number_of_edges()}")
print(f"Загальна кількість пісень (знайдених у relations): {len(songs)}")

# Топ пісень за кількістю слів
sorted_songs_by_words = sorted(song_word_counts.items(), key=lambda x: x[1], reverse=True)
print("\nТоп 10 пісень за кількістю слів:")
for title, count in sorted_songs_by_words[:10]:
    print(f"- {title}: {count} слів")

# Розподіл пісень по вузлах
node_song_counts = [len(node_songs.get(node, set())) for node in G_filtered.nodes()]
print(f"\nРозподіл пісень по вузлах:")
print(f"- Вузли з 1 піснею: {node_song_counts.count(1)}")
print(f"- Вузли з 2 піснями: {node_song_counts.count(2)}")
print(f"- Вузли з 3+ піснями: {len([x for x in node_song_counts if x >= 3])}")

# Додаткова метрика: "точність" вузла як відношення сумарної довжини пісень вузла до середньої довжини пісні у всій множині
avg_song_length = np.mean(list(song_word_counts.values())) if song_word_counts else 1
node_accuracy = {node: node_song_word_sum.get(node, 0) / avg_song_length for node in G_filtered.nodes()}

print("\nПриклад: метрика точності (node_accuracy) для перших 10 вузлів:")
for i, n in enumerate(list(G_filtered.nodes())[:10]):
    print(f"- {n}: {node_accuracy.get(n):.2f}")
