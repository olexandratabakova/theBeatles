from network_calculations import NetworkCalculator, CONFIG
from network_visualizer import NetworkVisualizer

# Доповнення конфігурації параметрами для візуалізації
VISUALIZATION_CONFIG = {
    **CONFIG,
    "font_sizes": {
        "title": 16,
        "cluster_title": 10,
        "node_label": 6,
        "edge_label": 4,
        "legend": 9,
        "button": 10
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
        "cluster_selection": (12, 8),
        "cluster_detail": (16, 10)
    },
    "button_position": [0.8, 0.02, 0.15, 0.04],
    "legend_marker_size": 10,
    "layout_params": {
        "k": 2,
        "iterations": 100,
        "scale_factor_multiplier": 0.02
    }
}


def main():
    # Ініціалізація калькулятора для розрахунків
    calculator = NetworkCalculator(CONFIG)
    calculator.load_data()

    # Ініціалізація візуалізатора
    visualizer = NetworkVisualizer(calculator, VISUALIZATION_CONFIG)
    visualizer.create_interactive_visualization()


if __name__ == "__main__":
    main()