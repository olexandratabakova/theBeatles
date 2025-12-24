import json
import re
from collections import defaultdict
import Levenshtein
import requests
from typing import Dict, List, Optional
import time


class BeautifulClusterAnalyzer:
    def __init__(self, songs_path: str, relations_path: str):
        self.songs_path = songs_path
        self.relations_path = relations_path
        self.songs_data = {}
        self.cluster_words = defaultdict(set)
        self.relations = []

        # Кеш для перевірки слів
        self.word_validation_cache = {}

    def load_data(self):
        """Завантаження всіх даних"""
        self.load_songs()
        self.load_cluster_relations()
        print("✅ Дані завантажено\n")

    def load_songs(self):
        """Завантаження текстів пісень"""
        try:
            with open(self.songs_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            songs_list = self._extract_songs_list(data)

            for song in songs_list:
                title = self._get_song_title(song)
                lyrics = self._get_song_text(song)
                self.songs_data[title] = self.normalize_text(lyrics)

        except Exception as e:
            print(f"❌ Помилка завантаження пісень: {e}")

    def _extract_songs_list(self, data):
        """Витягнення списку пісень"""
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

    def load_cluster_relations(self):
        """Завантаження відношень з кластерів"""
        try:
            with open(self.relations_path, 'r', encoding='utf-8') as f:
                self.relations = json.load(f)

            for rel in self.relations:
                node1 = self.normalize_word(rel.get('node1', ''))
                node2 = self.normalize_word(rel.get('node2', ''))
                song_title = rel.get('song_title', 'Unknown')

                if node1:
                    self.cluster_words[song_title].add(node1)
                if node2:
                    self.cluster_words[song_title].add(node2)

        except Exception as e:
            print(f"❌ Помилка завантаження кластерів: {e}")

    def normalize_text(self, text: str) -> str:
        """Нормалізація тексту"""
        text = text.lower()
        text = re.sub(r'[^\w\s\']', ' ', text)  # Залишаємо апострофи
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def normalize_word(self, word: str) -> str:
        """Нормалізація слова"""
        if not word:
            return ""
        word = word.lower().strip()
        word = re.sub(r'[^\w\s\']', '', word)  # Залишаємо апострофи
        return word.strip()

    def validate_word_with_api(self, word: str) -> Optional[Dict]:
        """Перевірка слова через Free Dictionary API"""
        if word in self.word_validation_cache:
            return self.word_validation_cache[word]

        try:
            # Free Dictionary API (безкоштовна, не вимагає API ключа)
            url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
            response = requests.get(url, timeout=5)

            if response.status_code == 200:
                data = response.json()
                result = {
                    'valid': True,
                    'word': data[0]['word'],
                    'phonetic': data[0].get('phonetic', ''),
                    'meanings': data[0].get('meanings', [])[:2]  # Перші 2 значення
                }
            else:
                result = {'valid': False}

            self.word_validation_cache[word] = result
            time.sleep(0.1)  # Щоб не перевантажити API
            return result

        except Exception:
            self.word_validation_cache[word] = {'valid': False}
            return {'valid': False}

    def find_unique_similar_words(self, similarity_threshold: float = 0.7) -> Dict:
        """Пошук унікальних схожих слів"""
        similar_results = {}

        for song_title, lyrics in self.songs_data.items():
            cluster_words = self.cluster_words.get(song_title, set())

            if not cluster_words:
                continue

            unique_similarities = {}

            for cluster_word in cluster_words:
                # Перевіряємо чи слово з кластеру існує
                cluster_word_info = self.validate_word_with_api(cluster_word)

                for i, text_word in enumerate(lyrics.split()):
                    if (text_word != cluster_word and
                            len(text_word) > 2 and
                            len(cluster_word) > 2):

                        similarity = Levenshtein.ratio(cluster_word, text_word)

                        if similarity >= similarity_threshold:
                            # Перевіряємо чи знайдене слово існує
                            found_word_info = self.validate_word_with_api(text_word)

                            match_key = (cluster_word, text_word)

                            if match_key not in unique_similarities:
                                # Отримуємо кращий контекст
                                context = self.get_better_context(lyrics, text_word, i)

                                unique_similarities[match_key] = {
                                    'cluster_word': cluster_word,
                                    'found_word': text_word,
                                    'similarity': round(similarity, 3),
                                    'context': context,
                                    'cluster_word_valid': cluster_word_info['valid'],
                                    'found_word_valid': found_word_info['valid'],
                                    'quality': self.get_similarity_quality(similarity),
                                    'count': 1
                                }
                            else:
                                unique_similarities[match_key]['count'] += 1

            # Сортуємо і фільтруємо результати
            song_similarities = [
                sim for sim in unique_similarities.values()
                if sim['found_word_valid']  # Показуємо тільки реальні слова
            ]
            song_similarities.sort(key=lambda x: x['similarity'], reverse=True)
            similar_results[song_title] = song_similarities

        return similar_results

    def get_better_context(self, lyrics: str, target_word: str, position: int, context_words: int = 4) -> str:
        """Отримання кращого контексту з виділенням"""
        words = lyrics.split()
        start = max(0, position - context_words)
        end = min(len(words), position + context_words + 1)

        context_parts = []
        for i in range(start, end):
            if i == position:
                context_parts.append(f"🎯{words[i]}🎯")
            else:
                context_parts.append(words[i])

        return ' '.join(context_parts)

    def get_similarity_quality(self, similarity: float) -> str:
        """Оцінка якості схожості"""
        if similarity >= 0.9:
            return "🎯 ВИСОКА"
        elif similarity >= 0.8:
            return "✅ СЕРЕДНЯ"
        elif similarity >= 0.7:
            return "⚠️ НИЗЬКА"
        else:
            return "❌ ДУЖЕ НИЗЬКА"

    def analyze_word_presence(self) -> Dict:
        """Аналіз наявності слів з кластерів"""
        presence_results = {}

        for song_title, lyrics in self.songs_data.items():
            cluster_words = self.cluster_words.get(song_title, set())
            lyrics_words = set(lyrics.split())

            found_words = [word for word in cluster_words if word in lyrics_words]
            missing_words = [word for word in cluster_words if word not in lyrics_words]

            presence_results[song_title] = {
                'found': found_words,
                'missing': missing_words,
                'found_count': len(found_words),
                'missing_count': len(missing_words),
                'total_cluster_words': len(cluster_words)
            }

        return presence_results

    def print_beautiful_presence_analysis(self, presence_results: Dict):
        """Красивий вивід аналізу наявності"""
        print("🎵" + "=" * 70)
        print("🎵 📊 НАЯВНІСТЬ СЛІВ З КЛАСТЕРІВ В ПІСНЯХ")
        print("🎵" + "=" * 70)

        total_stats = {'found': 0, 'missing': 0, 'total': 0}

        for song_title, data in presence_results.items():
            if data['total_cluster_words'] > 0:
                percentage = (data['found_count'] / data['total_cluster_words']) * 100

                # Емодзі для візуалізації
                if percentage >= 80:
                    emoji = "💚"
                elif percentage >= 50:
                    emoji = "💛"
                else:
                    emoji = "❤️"

                print(f"\n{emoji} **{song_title}**")
                print(f"   📈 {data['found_count']}/{data['total_cluster_words']} слів знайдено ({percentage:.1f}%)")

                if data['missing_count'] > 0:
                    print(f"   ❌ Відсутні: {', '.join(data['missing'][:4])}" +
                          ("..." if len(data['missing']) > 4 else ""))

                total_stats['found'] += data['found_count']
                total_stats['missing'] += data['missing_count']
                total_stats['total'] += data['total_cluster_words']

        if total_stats['total'] > 0:
            self._print_overall_statistics(total_stats)

    def _print_overall_statistics(self, stats: Dict):
        """Вивід загальної статистики"""
        overall_percentage = (stats['found'] / stats['total']) * 100

        print("\n" + "⭐" + "=" * 50)
        print("⭐ 📈 ЗАГАЛЬНА СТАТИСТИКА")
        print("⭐" + "=" * 50)

        print(f"🎯 Всього слів з кластерів: {stats['total']}")
        print(f"💚 Знайдено в піснях: {stats['found']} ({overall_percentage:.1f}%)")
        print(f"❤️  Відсутні в піснях: {stats['missing']} ({100 - overall_percentage:.1f}%)")

        # Прогрес бар
        bar_length = 30
        filled = int(bar_length * overall_percentage / 100)
        bar = "█" * filled + "░" * (bar_length - filled)
        print(f"📊 [{bar}] {overall_percentage:.1f}%")

    def print_beautiful_similar_words(self, similar_results: Dict):
        """Красивий вивід схожих слів"""
        print("\n🎵" + "=" * 70)
        print("🎵 🔍 СХОЖІ СЛОВА ТА ЗАМІНИ (ПЕРЕВІРЕНІ)")
        print("🎵" + "=" * 70)

        for song_title, similarities in similar_results.items():
            if similarities:
                print(f"\n🎶 **{song_title}**")
                print("   " + "─" * 50)

                for i, sim in enumerate(similarities[:6], 1):  # Обмежуємо до 6 на пісню
                    count_info = f" 🔄{sim['count']}" if sim['count'] > 1 else ""

                    # Іконки валідації
                    cluster_icon = "✅" if sim['cluster_word_valid'] else "❓"
                    found_icon = "✅" if sim['found_word_valid'] else "❓"

                    print(f"   {i}. {cluster_icon}{sim['cluster_word']} → {found_icon}{sim['found_word']}{count_info}")
                    print(f"      📏 Схожість: {sim['similarity']} {sim['quality']}")
                    print(f"      📖 Контекст: {sim['context']}")
                    print()

    def print_validation_summary(self, similar_results: Dict):
        """Підсумок перевірки слів"""
        print("\n🔍" + "=" * 70)
        print("🔍 📋 ПІДСУМОК ПЕРЕВІРКИ СЛІВ")
        print("🔍" + "=" * 70)

        validation_stats = {
            'total_pairs': 0,
            'both_valid': 0,
            'cluster_only_valid': 0,
            'found_only_valid': 0,
            'neither_valid': 0
        }

        for similarities in similar_results.values():
            for sim in similarities:
                validation_stats['total_pairs'] += 1
                if sim['cluster_word_valid'] and sim['found_word_valid']:
                    validation_stats['both_valid'] += 1
                elif sim['cluster_word_valid']:
                    validation_stats['cluster_only_valid'] += 1
                elif sim['found_word_valid']:
                    validation_stats['found_only_valid'] += 1
                else:
                    validation_stats['neither_valid'] += 1

        if validation_stats['total_pairs'] > 0:
            print(f"📊 Всього пар: {validation_stats['total_pairs']}")
            print(f"✅ Обидва слова реальні: {validation_stats['both_valid']}")
            print(f"⚠️  Тільки слово з кластеру реальне: {validation_stats['cluster_only_valid']}")
            print(f"⚠️  Тільки знайдене слово реальне: {validation_stats['found_only_valid']}")
            print(f"❌ Обидва слова не знайдені в словнику: {validation_stats['neither_valid']}")

    def comprehensive_analysis(self):
        """Комплексний аналіз з красивим виводом"""
        print("🚀 Запуск аналізу...")
        self.load_data()

        print("🔍 Аналіз наявності слів...")
        presence_results = self.analyze_word_presence()
        self.print_beautiful_presence_analysis(presence_results)

        print("\n🔍 Пошук схожих слів (це може зайняти хвилину)...")
        similar_results = self.find_unique_similar_words()
        self.print_beautiful_similar_words(similar_results)

        self.print_validation_summary(similar_results)

        return {
            'presence': presence_results,
            'similar_words': similar_results
        }


# Приклад використання
if __name__ == "__main__":
    analyzer = BeautifulClusterAnalyzer(
        songs_path="../text_for_analysis/songs_TheBeatles.json",
        relations_path="../texts_result/relations_ver4.json"
    )

    results = analyzer.comprehensive_analysis()