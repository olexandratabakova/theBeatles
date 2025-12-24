import json
import re
from collections import defaultdict


class RelationProximityAnalyzer:
    def __init__(self, songs_path, relations_path):
        self.songs_path = songs_path
        self.relations_path = relations_path
        self.songs_data = {}
        self.relations = []

    def load_data(self):
        """Завантаження всіх даних"""
        self.load_songs()
        self.load_relations()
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

            print(f"📖 Завантажено {len(self.songs_data)} пісень")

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

    def load_relations(self):
        """Завантаження відношень з JSON"""
        try:
            with open(self.relations_path, 'r', encoding='utf-8') as f:
                self.relations = json.load(f)
            print(f"🔗 Завантажено {len(self.relations)} відношень")

        except Exception as e:
            print(f"❌ Помилка завантаження відношень: {e}")

    def normalize_text(self, text):
        """Нормалізація тексту"""
        text = text.lower()
        text = re.sub(r'[^\w\s\']', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def normalize_word(self, word):
        """Нормалізація слова"""
        if not word:
            return ""
        word = word.lower().strip()
        word = re.sub(r'[^\w\s\']', '', word)
        return word.strip()

    def check_relations_proximity(self, max_distance=10):
        """Перевірка чи пари слів з relations стоять поряд у текстах"""
        results = []

        for rel in self.relations:
            song_title = rel.get('song_title', 'Unknown')
            node1 = self.normalize_word(rel.get('node1', ''))
            node2 = self.normalize_word(rel.get('node2', ''))
            rel_type = rel.get('relation_type', '')

            if not node1 or not node2 or song_title not in self.songs_data:
                continue

            lyrics = self.songs_data[song_title]
            words = lyrics.split()

            # Шукаємо позиції обох слів
            positions1 = [i for i, w in enumerate(words) if w == node1]
            positions2 = [i for i, w in enumerate(words) if w == node2]

            # Перевіряємо чи стоять поряд
            closest_distance = None
            best_context = ""

            for pos1 in positions1:
                for pos2 in positions2:
                    distance = abs(pos1 - pos2)
                    if distance <= max_distance:
                        if closest_distance is None or distance < closest_distance:
                            closest_distance = distance
                            best_context = self.get_context(words, pos1, pos2)

            results.append({
                'song': song_title,
                'node1': node1,
                'node2': node2,
                'relation_type': rel_type,
                'both_words_present': len(positions1) > 0 and len(positions2) > 0,
                'closest_distance': closest_distance,
                'context': best_context,
                'positions_found': (len(positions1), len(positions2))
            })

        return results

    def get_context(self, words, pos1, pos2, context_words=3):
        """Отримання контексту навколо слів"""
        start = max(0, min(pos1, pos2) - context_words)
        end = min(len(words), max(pos1, pos2) + context_words + 1)

        context = []
        for i in range(start, end):
            word = words[i]
            if i == pos1 or i == pos2:
                word = f"**{word}**"
            context.append(word)

        return ' '.join(context)

    def print_relations_analysis(self, results):
        """Вивід аналізу відношень"""
        print("🔍" + "=" * 70)
        print("🔍 ПЕРЕВІРКА ВІДНОШЕНЬ З JSON: ЧИ СЛОВА ПОРУЧ У ТЕКСТАХ")
        print("🔍" + "=" * 70)

        # Статистика
        total_relations = len(results)
        both_present = sum(1 for r in results if r['both_words_present'])
        close_pairs = sum(1 for r in results if r['closest_distance'] is not None)

        print(f"\n📊 СТАТИСТИКА:")
        print(f"   📋 Всього відношень: {total_relations}")
        print(f"   ✅ Обидва слова є в тексті: {both_present}")
        print(f"   🎯 Слова стоять поруч: {close_pairs}")

        # Групуємо по піснях
        songs_results = defaultdict(list)
        for result in results:
            songs_results[result['song']].append(result)

        # Вивід по піснях
        for song_title, song_relations in songs_results.items():
            close_in_song = sum(1 for r in song_relations if r['closest_distance'] is not None)

            print(f"\n🎵 **{song_title}**")
            print(f"   📊 {close_in_song}/{len(song_relations)} пар стоять поруч")

            # Показуємо тільки ті, що стоять поруч
            close_relations = [r for r in song_relations if r['closest_distance'] is not None]
            for rel in close_relations[:4]:  # Перші 4
                distance_emoji = "🎯" if rel['closest_distance'] == 1 else "📍"
                print(f"   {distance_emoji} {rel['node1']} ↔ {rel['node2']} ({rel['closest_distance']} слів)")
                print(f"      📖 {rel['context']}")

            if len(close_relations) > 4:
                print(f"   ... і ще {len(close_relations) - 4} пар")

    def print_problematic_relations(self, results):
        """Вивід проблемних відношень (слова відсутні)"""
        print("\n⚠️ " + "=" * 70)
        print("⚠️  ПРОБЛЕМНІ ВІДНОШЕНЯ (СЛОВА ВІДСУТНІ)")
        print("⚠️ " + "=" * 70)

        problematic = [r for r in results if not r['both_words_present']]

        if not problematic:
            print("🎉 Всі слова з відношень знайдені в текстах!")
            return

        songs_problems = defaultdict(list)
        for rel in problematic:
            songs_problems[rel['song']].append(rel)

        for song_title, problems in songs_problems.items():
            print(f"\n🎵 {song_title}:")
            for rel in problems[:6]:  # Перші 6 проблем
                missing = []
                if rel['positions_found'][0] == 0:
                    missing.append(rel['node1'])
                if rel['positions_found'][1] == 0:
                    missing.append(rel['node2'])
                print(f"   ❌ {rel['node1']} ↔ {rel['node2']} - відсутні: {', '.join(missing)}")

    def find_most_common_close_pairs(self, results):
        """Пошук найпоширеніших пар, що стоять поруч"""
        print("\n🏆" + "=" * 70)
        print("🏆 НАЙПОШИРЕНІШІ ПАРИ ЩО СТОЯТЬ ПОРУЧ")
        print("🏆" + "=" * 70)

        close_pairs = [r for r in results if r['closest_distance'] is not None]

        if not close_pairs:
            print("🤷 Не знайдено пар слів, що стоять поруч")
            return

        # Рахуємо скільки разів кожна пара зустрічається поруч
        pair_count = defaultdict(int)
        for rel in close_pairs:
            pair_key = tuple(sorted([rel['node1'], rel['node2']]))
            pair_count[pair_key] += 1

        # Сортуємо за частотою
        common_pairs = sorted(pair_count.items(), key=lambda x: x[1], reverse=True)

        print(f"\nНайчастіші пари (зустрічаються поруч у {len(close_pairs)} відношеннях):")
        for (word1, word2), count in common_pairs[:8]:  # Топ-8
            print(f"   🎯 {word1} ↔ {word2}: {count} разів")

    def comprehensive_analysis(self):
        """Комплексний аналіз"""
        print("🚀 Перевірка відношень з JSON...")
        self.load_data()

        # Аналізуємо відношення
        results = self.check_relations_proximity()

        # Виводимо результати
        self.print_relations_analysis(results)
        self.print_problematic_relations(results)
        self.find_most_common_close_pairs(results)

        return results


# Приклад використання
if __name__ == "__main__":
    analyzer = RelationProximityAnalyzer(
        songs_path="../text_for_analysis/songs_TheBeatles.json",
        relations_path="../texts_result/relations_ver4.json"
    )

    results = analyzer.comprehensive_analysis()