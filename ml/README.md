# ml: модели чекпоинта 3

Общая основа для всех экспериментов: один сплит, один набор признаков, одни метрики.
Иначе результаты разных людей нельзя сравнить.

## Как пользоваться

Файл с данными лежит в `data/raw/hu_dayahead_2024_2025.csv` (см. `data/raw/README.md`).

```python
from dayahead.split import load_splits
from dayahead.metrics import evaluate

s = load_splits()
# s.X_train, s.y_train, s.X_val, s.y_val, s.X_test, s.y_test

model.fit(s.X_train, s.y_train)
evaluate(s.y_val, model.predict(s.X_val))
```

### В Colab

Через `pip install dayahead` пакет не ставится, его нет в PyPI. Нужно склонировать репозиторий
и добавить `src` в путь:

```python
!git clone https://github.com/schvioletta/hse-annual-project-136.git
!pip install holidays
import sys; sys.path.insert(0, "hse-annual-project-136/src")

from dayahead.split import load_splits
from dayahead.metrics import evaluate

s = load_splits("путь к csv")  # файл с данными загрузить в Colab или подключить Google Drive
```

Файл с данными в репозиторий и в публичные ссылки не выкладываем.

Рабочий пример: [00_base.ipynb](00_base.ipynb).

## Сплит

По времени Будапешта, без перемешивания:

| Часть | Период | Для чего |
|---|---|---|
| train | 2024 (с 8 января, первые строки без недельных лагов отброшены) | обучение |
| validation | январь-июнь 2025 | подбор гиперпараметров и признаков |
| test | июль-декабрь 2025 | итоговая оценка, один раз в конце |

Итоговая оценка: модель с выбранными на validation настройками переобучается на
`s.X_trainval`, `s.y_trainval` (train + validation) и один раз проверяется на test.
Так она видит полгода, ближайшие к test.

Случайный сплит и обычный `KFold` не используем: через лаги цены модель увидит будущее.

### Скользящая валидация

Альтернатива фиксированному сплиту для подбора гиперпараметров: `time_cv`. Окно train
расширяется, validation каждого фолда идёт сразу после своего train. Test туда не попадает:
на данных с июля 2025 функция падает.

```python
from sklearn.model_selection import GridSearchCV
from dayahead.split import load_splits, time_cv

s = load_splits()
search = GridSearchCV(
    pipe,
    {"model__n_neighbors": [5, 15, 50]},
    cv=time_cv(s.X_trainval, n_splits=5),
    scoring="neg_mean_absolute_error",
)
search.fit(s.X_trainval, s.y_trainval)
```

`pipe` это `Pipeline` с масштабированием внутри: тогда нормализация в каждом фолде
считается только по его train. В таблицу сравнения моделей идут числа на фиксированном
validation, чтобы у всех они были сопоставимы.

## Признаки

Базовый набор, 14 штук (`dayahead.features.BASE_FEATURES`):

- прогнозы на сутки вперёд: спрос, солнце, ветер, АЭС, температура, сальдо обмена;
- календарь по времени Будапешта: `hour`, `dow`, `is_weekend`, `season` (0 зима, 1 весна, 2 лето, 3 осень), `month` (1-12);
- `residual_load` = спрос - солнце - ветер - АЭС;
- история цены: `price_lag_24`, `price_lag_168`.

Правила:

- Аукцион на сутки D проходит в D-1, поэтому из истории цены можно брать только то, что старше 24 ч.
  Функция `dayahead.features.lag` на меньший сдвиг выдаёт ошибку.
- Лаги цены по решению куратора: сутки и неделя. Другие лаги и скользящие статистики
  добавляем, только если у них сильная связь с ценой; обоснование в своём ноутбуке.
  Лаг 48 ч и скользящие за сутки и неделю после учёта лагов 24 и 168 почти ничего
  не добавляют, см. [00_base.ipynb](00_base.ipynb).
- Праздники как признак не используем (решение куратора). Для анализа есть
  `dayahead.features.holiday_flag(feat.index)`.
- `hour`, `dow`, `season`, `month` это категории, записанные числами. Для линейных моделей и KNN
  их нужно кодировать (one-hot, sin/cos или Фурье, на свой выбор).
- `month` добавлен по указанию куратора (03.12). Предупреждение: train покрывает один год,
  и one-hot месяца запоминает уровень цен 2024. У LinearRegression на validation MAE с ним
  хуже, чем без него (числа в [00_base.ipynb](00_base.ipynb)). У `season` тот же риск
  в меньшей степени. Стоит сравнить модель с ними и без них.
- `season` и `month` вместе в one-hot для линейной модели дублируют друг друга: сезон
  однозначно задаётся месяцем. Достаточно кодировать что-то одно.
- Масштабирование и кодирование каждый делает сам внутри `Pipeline`, чтобы параметры
  считались только по train.

Свои признаки добавляются до сплита:

```python
from dayahead.features import TARGET, lag
from dayahead.split import VAL_START, load_features, make_splits

feat = load_features()
feat["price_lag_48"] = lag(feat[TARGET], 48)

# связь с ценой смотрим только на train
train = feat[feat.index < VAL_START]
print(train["price_lag_48"].corr(train[TARGET]))

s = make_splits(feat)
```

Пропуски от новых лагов в начале train отбрасываются. Пропуск в validation или test это ошибка:
состав строк там у всех должен совпадать.

## Метрики

`evaluate(y_true, y_pred)` возвращает словарь:

- `MAE`: **ключевая метрика** (согласована с куратором 19.11), по ней выбираем модели и настройки;
- `RMSE`, `WAPE`: вспомогательные (WAPE добавлен куратором 03.12);
- `MAE_le0`, `MAE_gt300`: диагностика, MAE на часах с ценой <= 0 и > 300 EUR/MWh.

`WAPE` = sum(|y - y_pred|) / sum(|y|), доля (0.20 это 20%). В знаменателе модуль, потому что
цена бывает отрицательной. MAPE не считаем: цена бывает нулевой.

## Бейзлайн

Цена вчера в этот час (`price_lag_24`). Числа в [00_base.ipynb](00_base.ipynb).
Модель имеет смысл, только если она лучше бейзлайна на validation.

## Данные

Данные приватные. В выводах ноутбуков не оставляем строки таблиц (`head`, `tail`, `sample`),
только размеры, агрегаты, метрики и графики.

## Проверка данных

`dayahead.quality.check_quality(df)` считает по правилам: пропуски, дубли и дыры во времени,
отрицательные значения там, где их быть не может, значения вне пределов, одиночные скачки,
солнце в ночные часы (ночь определяется по самим данным). Возвращает три таблицы со счётчиками:
`summary`, `by_hour`, `by_month`. Результат на нашем датасете в [00_base.ipynb](00_base.ipynb):
ошибок нет, данные не правим.
