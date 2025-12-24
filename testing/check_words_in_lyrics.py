import json
import re
from typing import List, Dict, Any, Set


def load_json_file(filepath: str) -> Any:
    """
    Завантажує дані з JSON-файлу за вказаним шляхом.
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Помилка: Файл не знайдено за шляхом: {filepath}")
        return None
    except json.JSONDecodeError:
        print(f"Помилка: Невірний формат JSON у файлі: {filepath}")
        return None


def normalize_lyrics(lyrics: str) -> str:
    """
    Очищує текст пісні від пунктуації, приводить до нижнього регістру
    та повертає очищений рядок для пошуку фраз.

    Це дозволяє шукати багатослівні фрази.
    """
    lyrics = lyrics.lower()
    # Замінюємо будь-які символи, що не є літерами, цифрами, апострофами чи пробілами, на пробіл.
    lyrics = re.sub(r'[^\w\s\']', ' ', lyrics)

    # Зводимо кілька пробілів до одного, прибираємо пробіли на початку/кінці
    return ' '.join(lyrics.split()).strip()


def check_lexicon_in_songs(relations_filepath: str, songs_filepath: str):
    """
    Головна функція для перевірки наявності типічного лексикону в піснях.
    Результати сортуються: спочатку неповне покриття, потім повне або відсутні дані.
    """
    # 1. Завантаження даних
    relations = load_json_file(relations_filepath)
    songs_data = load_json_file(songs_filepath)

    if not relations or not songs_data:
        print("Неможливо продовжити через помилки завантаження файлів.")
        return

    # 2. Агрегація та нормалізація типічного лексикону за назвою пісні
    typical_lexicons: Dict[str, Set[str]] = {}
    for item in relations:
        title = item.get("song_title")
        # Нормалізуємо кожен термін (слово чи фразу) до нижнього регістру
        lexicon = {word.lower() for word in item.get("typical_lexicon", [])}
        if title:
            if title not in typical_lexicons:
                typical_lexicons[title] = set()
            typical_lexicons[title].update(lexicon)

    # Словник для зберігання результатів до виводу
    results = []

    # 3. Обробка та збереження результатів для кожної пісні
    for song in songs_data.get("songs", []):
        song_title = song.get("title")
        lyrics = song.get("lyrics", "")
        song_year = song.get("year", "N/A")

        # Ініціалізація структури результату
        current_result = {
            "title": song_title,
            "year": song_year,
            "required_lexicon": set(),
            "found_lexicon": set(),
            "missing_lexicon": set(),
            "required_count": 0,
            "found_count": 0,
            "coverage_percent": 0.0,
            "has_lexicon_data": False
        }

        # Перевірка, чи є для цієї пісні визначений лексикон у relations
        if song_title in typical_lexicons:
            required_lexicon = typical_lexicons[song_title]
            normalized_full_lyrics = normalize_lyrics(lyrics)
            found_lexicon: Set[str] = set()

            # Пошук кожного терміна
            for term in required_lexicon:
                # Шаблон для пошуку точного слова/фрази, оточеного межами слова (\b)
                term_pattern = r'\b' + re.escape(term).replace(r'\ ', r'\s+') + r'\b'

                if re.search(term_pattern, normalized_full_lyrics):
                    found_lexicon.add(term)

            missing_lexicon = required_lexicon - found_lexicon
            required_count = len(required_lexicon)
            found_count = len(found_lexicon)
            coverage_percent = (found_count / required_count) * 100 if required_count > 0 else 0.0

            # Оновлення результату
            current_result.update({
                "required_lexicon": required_lexicon,
                "found_lexicon": found_lexicon,
                "missing_lexicon": missing_lexicon,
                "required_count": required_count,
                "found_count": found_count,
                "coverage_percent": coverage_percent,
                "has_lexicon_data": True
            })

        results.append(current_result)

    # 4. Допоміжна функція для виводу
    def print_song_result(result: Dict[str, Any]):
        print(f"==================================================")
        print(f"Пісня: {result['title']} (Рік: {result['year']})")

        if result["has_lexicon_data"]:
            print(f"Увесь необхідний типічний лексикон (слова/фрази):")
            print(f"  {sorted(list(result['required_lexicon']))}")
            print(f"Знайдений лексикон у тексті:")
            print(f"  {sorted(list(result['found_lexicon']))}")
            print(f"Відсутній лексикон у тексті:")
            print(f"  {sorted(list(result['missing_lexicon']))}")
            print(
                f"Ступінь входження: {result['found_count']}/{result['required_count']} ({result['coverage_percent']:.2f}%)")
        else:
            print("Типічний лексикон для цієї пісні відсутній у файлі relations.")

        print(f"==================================================\n")

    # 5. Вивід результатів за критеріями

    # 5a. Спочатку виводимо результати з покриттям менше 100%
    print("\n\n##################################################")
    print("## РЕЗУЛЬТАТИ З ПОКРИТТЯМ МЕНШЕ 100% (Відсутній лексикон) ##")
    print("##################################################\n")

    for result in results:
        if result["has_lexicon_data"] and result["coverage_percent"] < 100.0:
            print_song_result(result)

    # 5b. Потім виводимо всі інші (100% або немає даних у relations)
    print("\n\n##################################################")
    print("## РЕЗУЛЬТАТИ З ПОВНИМ ПОКРИТТЯМ (100%) АБО БЕЗ ДАНИХ ##")
    print("##################################################\n")

    for result in results:
        is_fully_covered = result["has_lexicon_data"] and result["coverage_percent"] == 100.0
        is_missing_data = not result["has_lexicon_data"]

        if is_fully_covered or is_missing_data:
            print_song_result(result)


if __name__ == "__main__":
    check_lexicon_in_songs(
        relations_filepath='../texts_result/relations_ver4.json',
        songs_filepath='../text_for_analysis/songs_TheBeatles.json'
    )