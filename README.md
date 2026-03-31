# The Beatles: Semantic Evolution (1960–1970)

This repository contains a computational linguistics study of **The Beatles'** discography. Using the **ConnexaData** methodology, this project visualizes how the band’s lyrical themes and semantic networks evolved over a decade of creative transformation.

---

## Research Overview

The goal of this project was to track the "semantic core" of The Beatles' lyrics through four distinct chronological periods. By converting song lyrics into dynamic networks, we can observe the transition from early "merseybeat" simplicity to the complex, psychedelic, and philosophical narratives of their later years.

### Methodology:
1. **Text Normalization:** Cleaning and preprocessing lyrics from the entire discography.
2. **Entity Extraction:** Identifying central concepts (e.g., "Love", "Wisdom", "Time") using LLM-assisted analysis.
3. **Graph Construction:** Building networks where nodes are concepts and edges represent their contextual proximity.
4. **Temporal Analysis:** Comparing 4 key periods to visualize the shift in lyrical complexity.

---

## Semantic Maps

The evolution is visualized through the following periods:

<p align="center">
  <img src="https://github.com/user-attachments/assets/8e47021d-9517-45f7-b0e3-dc42e47399b5" width="100%" alt="The Beatles Semantic Evolution">
</p>

* **1960–1962 (Early Era):** Focus on direct emotional connections and simple narrative structures ("Love Me Do").
* **1963–1964 (Beatlemania):** Expansion of the vocabulary and denser relational networks.
* **1965–1967 (Experimental/Psychedelic):** Shift towards abstract concepts, internal reflection, and complex metaphors.
* **1968–1970 (Late Era):** Maturity of themes, featuring "Wisdom" and broader social/philosophical commentary ("Let It Be").

---

## Technical Implementation

This project utilizes a specialized version of the **ConnexaData** engine:
* **Python** — Data processing and automation scripts.
* **NetworkX** — For calculating graph centrality and community detection.
* **Matplotlib / Plotly** — Rendering high-resolution semantic maps.
* **LLM Integration** — Extracting semantic relationships with high precision.
