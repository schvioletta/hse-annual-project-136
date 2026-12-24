"""Обучение модели сервиса и сохранение в файл.

Нужен приватный CSV (data/raw/hu_dayahead_2024_2025.csv), поэтому скрипт запускается
только локально, не в Docker и не в тестах:

    uv run python scripts/train_model.py
    uv run python scripts/train_model.py --data путь/к/файлу.csv --out models/model.joblib
"""

import argparse
from pathlib import Path

from dayahead.data import DEFAULT_RAW
from dayahead.model import save
from dayahead.model import train


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_RAW, help="CSV с данными")
    parser.add_argument("--out", type=Path, default=Path("models/model.joblib"))
    args = parser.parse_args()

    artifact, metrics = train(args.data)
    path = save(artifact, args.out)
    for part, values in metrics.items():
        print(part, {k: round(v, 2) for k, v in values.items()})
    print("модель сохранена:", path)


if __name__ == "__main__":
    main()
