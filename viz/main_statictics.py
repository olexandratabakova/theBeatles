import json
import re
import pandas as pd
from collections import Counter
import matplotlib.pyplot as plt
import os


def count_word_frequency(text):
    cleaned_text = re.sub(r'[^\w\s\']', ' ', text)
    cleaned_text = cleaned_text.lower()
    words = cleaned_text.split()
    stop_words = {'a', 'an', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'it',
                  'you', 'me', 'my', 'your', 'i', 'he', 'she', 'we', 'they', 'be', 'been', 'am', 'are', 'was', 'were',
                  'so', 'oh', 'whoa', 'yeah', 'do', 'da', 'oooh', 'cmon', 'nah', "it's", "she's"}
    filtered_words = [word for word in words if len(word) > 1 and word not in stop_words]
    word_counts = Counter(filtered_words)
    return word_counts


file_path = "tables"
with open(file_path, 'r', encoding='utf-8') as file:
    data = json.load(file)

periods = {
    '1960-1962': (1960, 1962),
    '1962-1964': (1962, 1964),
    '1965-1967 Psychedelic Dream': (1965, 1967),
    '1968-1970 Dream Ended': (1968, 1970)
}

all_lyrics = ""
period_lyrics = {period_name: "" for period_name in periods.keys()}

for song in data['songs']:
    year = song['year']
    all_lyrics += song['lyrics'] + " "

    for period_name, (start, end) in periods.items():
        if start <= year <= end:
            period_lyrics[period_name] += song['lyrics'] + " "

all_frequency = count_word_frequency(all_lyrics)
period_frequencies = {}
for period_name, lyrics in period_lyrics.items():
    if lyrics.strip():
        period_frequencies[period_name] = count_word_frequency(lyrics)

output_dir = os.path.dirname(file_path)
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

all_df = pd.DataFrame(all_frequency.most_common(), columns=['Word', 'Frequency'])
all_df.to_excel(os.path.join(output_dir, 'all_periods_word_frequency.xlsx'), index=False)

fig1, ax1 = plt.subplots(figsize=(15, 8))
top_all = all_frequency.most_common(20)
words_all = [item[0] for item in top_all]
counts_all = [item[1] for item in top_all]

ax1.bar(words_all, counts_all, color='steelblue', alpha=0.8)
ax1.set_title('The Beatles: Top 20 Most Frequent Words (All Periods)', fontsize=16, fontweight='bold', pad=20)
ax1.set_xlabel('Words', fontsize=12, fontweight='bold')
ax1.set_ylabel('Frequency', fontsize=12, fontweight='bold')
ax1.tick_params(axis='x', rotation=45)
ax1.grid(True, alpha=0.3, linestyle='-')
plt.tight_layout()
plt.show()

for period_name, frequency in period_frequencies.items():
    period_df = pd.DataFrame(frequency.most_common(), columns=['Word', 'Frequency'])
    period_df.to_excel(os.path.join(output_dir, f'{period_name}_word_frequency.xlsx'), index=False)

    fig, ax = plt.subplots(figsize=(12, 6))
    top_words = frequency.most_common(15)
    if top_words:
        words = [item[0] for item in top_words]
        counts = [item[1] for item in top_words]

        ax.bar(words, counts, color='steelblue', alpha=0.8)
        ax.set_title(f'The Beatles: Top 15 Words - {period_name}', fontsize=14, fontweight='bold', pad=20)
        ax.set_xlabel('Words', fontsize=11, fontweight='bold')
        ax.set_ylabel('Frequency', fontsize=11, fontweight='bold')
        ax.tick_params(axis='x', rotation=45)
        ax.grid(True, alpha=0.3, linestyle='-')
        plt.tight_layout()
        plt.show()