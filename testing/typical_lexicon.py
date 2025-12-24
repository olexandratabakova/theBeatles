import json
from collections import Counter
import os
import pandas as pd
from typing import Dict, Tuple

# --- КОНСТАНТИ ---
# Шлях до вашого JSON-файлу
RELATIONS_FILEPATH = '../texts_result/relations_ver4.json'

# Словник: {Назва періоду: (Рік початку, Рік кінця)}
BEATLES_PERIODS: Dict[str, Tuple[int, int]] = {
    "1960-1962 (Ранній етап)": (1960, 1962),
    "1963-1964 (Бітломанія, «I Have A Dream»)": (1963, 1964),
    "1965-1967 (Психоделічна мрія)": (1965, 1967),
    "1968-1970 (Мрія закінчилася)": (1968, 1970)
}


def analyze_beatles_lexicon(filepath: str, periods: dict) -> dict:
    """
    Аналізує лексику The Beatles за заданими періодами, зчитуючи дані з JSON-файлу.
    (Тіло функції залишається майже незмінним)
    """
    print(f"Спроба зчитати файл: {os.path.abspath(filepath)}")

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)

    except FileNotFoundError:
        print(f"\n❌ ПОМИЛКА: Файл не знайдено за шляхом: {filepath}")
        return {}
    except json.JSONDecodeError:
        print("\n❌ ПОМИЛКА: Невірний формат JSON!")
        return {}
    except Exception as e:
        print(f"\n❌ Виникла невідома помилка при читанні файлу: {e}")
        return {}

    # 1. Збір лексики за періодами
    period_counters = {name: Counter() for name in periods}

    for item in data:
        year = item.get("song_year")
        lexicon = item.get("typical_lexicon", [])

        if year is None or not isinstance(lexicon, list):
            continue

        for name, (start, end) in periods.items():
            if start <= year <= end:
                period_counters[name].update([word.lower() for word in lexicon])
                break

    # 2. Визначення топ-слів (з фільтрацією стоп-слів)
    result_lexicon = {}

    stop_words = {'a', 'an', 'the', 'to', 'it', 'is', 'i', 'you', 'me', 'my', 'your', 'we',
                  'in', 'on', 'of', 'and', 'with', 'be', 'do', 'but', 'can', 'not', 'so',
                  'oh', 'yeah', 'yes', 'no', 'go', 'come', 'get', 'just', 'like', 'know',
                  'don\'t', 'want', 'baby', 'girl', 'she', 'he', 'we', 'they', 'our', 'what',
                  'when', 'where', 'why', 'how', 'am', 'are', 'was', 'were', 'have', 'had'}

    for name, counter in period_counters.items():
        filtered_counter = {word: count for word, count in counter.items() if word not in stop_words}
        top_words = Counter(filtered_counter).most_common(10)
        result_lexicon[name] = [word for word, count in top_words]

    return result_lexicon


def save_lexicon_to_excel(lexicon_data: dict, input_filepath: str,
                          output_filename: str = 'beatles_lexicon_summary.xlsx'):
    """
    Зберігає словник результатів у файл Excel у тій же директорії, що й вхідний файл.
    """
    if not lexicon_data:
        print("\n🚫 Немає даних для збереження.")
        return

    # 1. Створення списку словників для Pandas DataFrame
    data_list = []
    for period, lexicon in lexicon_data.items():
        data_list.append({
            "Період": period,
            "ТОП-10 Лексика (слова)": ', '.join([word.upper() for word in lexicon])
        })

    # 2. Створення DataFrame
    df = pd.DataFrame(data_list)

    # 3. Визначення вихідного шляху
    # Отримуємо директорію вхідного файлу
    input_dir = os.path.dirname(os.path.abspath(input_filepath))
    # Створюємо повний шлях до вихідного Excel-файлу
    output_filepath = os.path.join(input_dir, output_filename)

    # 4. Збереження у Excel
    try:
        df.to_excel(output_filepath, index=False, engine='openpyxl')
        print(f"\n✅ Успішно збережено результати в Excel-файл:")
        print(f"   {output_filepath}")
    except Exception as e:
        print(f"\n❌ ПОМИЛКА при збереженні в Excel: {e}")


# --- Виконання програми ---
if __name__ == "__main__":
    typical_lexicon_by_period = analyze_beatles_lexicon(RELATIONS_FILEPATH, BEATLES_PERIODS)

    # --- Виведення результатів у консоль ---
    print("\n" + "=" * 70)
    print("🎶 АНАЛІЗ ЛЕКСИКИ THE BEATLES ЗА ПЕРІОДАМИ 🎶")
    print("=" * 70)
    if typical_lexicon_by_period:
        for period, lexicon in typical_lexicon_by_period.items():
            print(f"\n## 🌟 Період: **{period}**")
            print(f"➡️ Притаманна лексика (ТОП-10): {len(lexicon)} слів")
            print(f"> {', '.join([f'**{word.upper()}**' for word in lexicon])}")

        # --- Збереження в Excel ---
        save_lexicon_to_excel(typical_lexicon_by_period, RELATIONS_FILEPATH)
    else:
        print("\nАналіз неможливий через помилку читання або відсутність даних.")