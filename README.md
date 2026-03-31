# The Beatles: Semantic Evolution (1960–1970)

This repository contains a computational linguistics study of **The Beatles'** discography. Using the **ConnexaData** methodology, this project visualizes how the band’s lyrical themes and semantic networks evolved over a decade of creative transformation.

---
## Abstract
Semantic Fields and Lexical Features of The Beatles Song Lyrics
The study focuses on examining the semantic fields and lexical features of The Beatles' lyrics. The band was extremely popular in the 1960s and 1970s, so the characteristic vocabulary and main images that influenced the perception of listeners were identified. This is still relevant today, both because of their popularity and because of The Beatles' influence on music and people. Twenty-nine compositions from the Official Singles Chart were selected for analysis. The first chapter highlights the theoretical foundations for studying lexical-semantic fields. The second chapter reviews methods for determining these fields, and the third chapter analyses the band's song lyrics using these methods and a developed programme for automated processing.

The work covers four periods (1960–62, 1962–64, 1965–67, 1968–70) of The Beatles, which were identified and analysed separately in order to track changes in the vocabulary of the lyrics. This analysis made it possible to identify characteristic vocabulary using computer technology and classical linguistic methods. Non-obvious images and words in the lyrics were identified using Large Language Models (LLM) based on semantic and semiotic analysis, and supplemented and verified using traditional methods. To confirm the results, a quantitative analysis was performed, showing the number of times words were used in each period. In total, five word usage diagrams and eight semantic maps were created, showing the connections and cores of the fields. This research may assist in the study of semantic fields using automated programmes with classical linguistic methods.

Keywords: semantic fields, The Beatles, lexical-semantic fields, LLM, semantic analysis, quantitative analysis, lexical analysis.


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

---

## Project Poster (Summary)

Below is a poster summarizing the entire research project, object of research, methods, and key visualizations.

<img width="4760" height="6736" alt="Poster" src="https://github.com/user-attachments/assets/789492c7-b4ab-4a3c-bcc9-2683a73da3ce" />
