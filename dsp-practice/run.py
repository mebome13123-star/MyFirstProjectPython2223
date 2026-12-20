"""Запуск обоих экспериментов с начальными параметрами."""
from pathlib import Path
from src import coins, sound

if __name__ == "__main__":
    print("Изображение. Сколько монет видно на снимке?")
    coins.run()
    print("\nЗвук. Сравнение фильтров на синтетическом сигнале")
    sound.run()
    print("\nРезультаты:", Path(__file__).resolve().parent / "out")
