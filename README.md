# HSE Annual Project 136: Прогнозирование цен на рынке электроэнергии Day-Ahead с использованием методов машинного обучения

## Итоговая тема работы
Прогнозирование цен на рынке электроэнергии Day-Ahead с использованием методов машинного обучения.

---

## Состав команды

| Имя и Фамилия| Telegram |
| :--- | :--- |
| Щеблыкина Виолетта| [@sch_letta] |
| Николаев Михаил| [@moraknik] |
| Письмаров Михаил| [@PismarovMike]|
| Велем Владислав| [@p3rs1]|

---

## Куратор команды
*   **ФИО куратора:** Сулейманов Нихат
*   **Контакты:** [@Nikhat_S]

---

## План работы на год

- [x] **Чекпоинт 1. Старт и планирование** (Дедлайн: 6 октября 23:59)
    *   Создать чат с командой и добавить куратора
    *   Созвониться с куратором и познакомиться
    *   Зафиксировать итоговую тему работы и план работы на год
    *   Создать на GitHub репозиторий проекта и оформить README.md
- [x] **Чекпоинт 2. Разведочный анализ данных (EDA)** (Дедлайн: 10 ноября 23:59)
    *   Собираем данные о ценах Day-Ahead и влияющих факторах, проводим разведочный анализ (сезонность, выбросы, взаимосвязи признаков), делаем визуализации и выводы.
    *   Результат: сводный [eda/EDA.ipynb](eda/EDA.ipynb), индивидуальные ноутбуки в [eda/](eda/), [практическая ценность проекта](docs/practical_value.pdf).
- [x] **Чекпоинт 3. Первые ML-модели** (Дедлайн: 10 декабря 23:59)
    *   Выбираем метрику, строим бейзлайн и первые ML-модели, подбираем гиперпараметры, сравниваем результаты.
    *   Результат: сводный [ml/ML.ipynb](ml/ML.ipynb), блоки авторов и описание основы в [ml/](ml/).

        | Блок | Автор | Где |
        |---|---|---|
        | Основа: сплит, признаки, метрики, бейзлайн; сборка сводного ноутбука | Михаил Николаев | [00_base.ipynb](ml/00_base.ipynb), [ml/README.md](ml/README.md), `src/dayahead` |
        | KNN | Виолетта Щеблыкина | [01_knn.ipynb](ml/01_knn.ipynb) |
        | Линейные модели | Михаил Писмаров | [Pismarov_linear_models_2.ipynb](ml/Pismarov_linear_models_2.ipynb) |
        | Признаки | Владислав Велем | [03_features.ipynb](ml/03_features.ipynb) |
- [ ] **Чекпоинт 4. ML-сервис** (Дедлайн: 20 декабря 23:59)
    *   Реализуем сервис на FastAPI, который принимает данные и возвращает прогноз цены.

        *Данный чекпойнт также является домашним заданием по дисциплине “Инструменты разработки”.*
- [ ] **Промежуточная защита проекта** (Ориентировочно: 10-15 января)
    *   Доклады команд по презентациям - о проделанной за семестр работе и планах на второй семестр.
- [ ] **Чекпоинт 5. Улучшение ML-модели** (Дедлайн: 15 марта 23:59)
    *   Улучшаем модель за счёт более сложных алгоритмов, новых признаков, очистки и расширения данных.
- [ ] **Чекпоинт 6. Нейронные сети** (Дедлайн: 5 мая 23:59)
    *   Применяем нейронные сети для прогнозирования цен и сравниваем их с ML-подходами.
- [ ] **Чекпоинт 7. Финальные доработки**
    *   Настраиваем MLflow и воспроизводимость экспериментов, логируем лучшую модель, анализируем ошибки и устойчивость.
- [ ] **Итоговая защита проекта** (Ориентировочно: 13-20 июня)
    *   Доклады команд по презентациям - о проделанной за год работе и результатах.

---

## Установка

Нужен [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pre-commit install
uv run jupyter lab
```

---

## Сервис (чекпоинт 4)

FastAPI-сервис прогноза цен Day-Ahead: код в `src/dayahead/service`, база через SQLAlchemy и Alembic,
авторизация по JWT. Данные проекта приватные: в примерах и тестах только выдуманные числа.

### Запуск в Docker

```bash
cp .env.example .env        # заменить значения change-me
docker compose up --build
```

Поднимаются PostgreSQL и приложение, миграции применяются при старте.
Документация: http://localhost:8000/docs

```bash
curl http://localhost:8000/info
curl http://localhost:8000/health
```

### Запуск локально

```bash
uv sync
cp .env.example .env        # заменить JWT_SECRET; база по умолчанию SQLite в файле dayahead.db
uv run alembic upgrade head
uv run uvicorn dayahead.service.main:app --reload
```

### Формат POST /forward

Нужен токен: `Authorization: Bearer <токен>`. Клиент присылает прогнозные факторы на часы
следующих суток и историю цены; календарь и лаги сервис считает сам.

```bash
curl -X POST http://localhost:8000/forward \
  -H "Authorization: Bearer <токен>" -H "Content-Type: application/json" \
  -d '{
    "points": [{
      "timestamp": "2027-01-15T00:00:00+01:00",
      "demand_forecast_mwh": 5100.0, "solar_forecast_mwh": 0.0, "wind_forecast_mwh": 210.0,
      "nuclear_forecast_mwh": 1900.0, "temperature_forecast_c": -2.5,
      "net_exchange_forecast_mwh": 1500.0
    }],
    "price_history": [{"timestamp": "2027-01-14T00:00:00+01:00", "price_eur_mwh": 95.0}]
  }'
```

- `points`: от 1 до 25 часов подряд (25 в день перевода часов).
- `price_history`: цены по часам без пропусков, от «первый час минус 168 ч» до «последний час минус 24 ч».
- `timestamp` на начало часа и только с часовым поясом.
- Ответ: `id`, `model_name`, `model_version`, `created_at`, `predictions` (список `timestamp`, `price_eur_mwh`).
- Ошибки: 422 при нарушении схемы, 400 если истории не хватает, 401 без токена.

### Таблицы

| Таблица | Колонки |
|---|---|
| `users` | `id`, `username` (уникальное), `hashed_password`, `is_active`, `created_at` |
| `predictions` | `id`, `user_id`, `created_at`, `model_name`, `model_version`, `target_start`, `target_end`, `n_points`, `predictions` (JSON), `duration_ms` |

Одна строка `predictions` это один вызов `/forward`. Время в базе в UTC.

### Для команды: где чей блок

Общая ветка `feature/cp4-service`. Свой блок делаем в ветке от неё (`feature/cp4-forward`,
`feature/cp4-history`, `feature/cp4-auth`), PR открываем в `feature/cp4-service`, не в `main`.

| Блок | Автор | Файлы |
|---|---|---|
| Каркас, `/info`, `/health`, Docker, сборка | Михаил Николаев | `main.py`, `config.py`, `api/deps.py`, `api/system.py`, `db/`, `migrations/` |
| Прогноз: модель из ЧП3, `POST /forward`, запись в базу | Виолетта Щеблыкина | новые `api/forward.py`, `db/predictions.py`; свой класс рядом с `services/predictor.py`, одна строка в `get_predictor` (`api/deps.py`) |
| История: `GET /history` с фильтрами и пагинацией, `GET /stats`, `DELETE /history` | Владислав Велем | новые `api/history.py`, `schemas/history.py`; запросы в `db/predictions.py` |
| Авторизация: регистрация, вход, JWT | Михаил Писмаров | `services/security.py`, `api/auth.py`, `schemas/auth.py`, `db/users.py`, тело `get_current_user` в `api/deps.py` |

Пути указаны от `src/dayahead/service`. Правила:

- Слои: маршрут в `api/` разбирает запрос и выбирает код ответа, логика в `services/`, запросы к базе в `db/`,
  форматы в `schemas/`. Новый роутер подключается в `main.py`.
- Зависимости брать готовые из `api/deps.py`: `DbSession`, `CurrentUser`, `ModelDep`, `SettingsDep`.
  Закрытый маршрут это параметр `user: CurrentUser`, пример в `api/auth.py`.
- Пока авторизация не готова, `get_current_user` это заглушка: любой токен даёт пользователя `stub`.
  В curl достаточно заголовка `Authorization: Bearer x`; кнопка Authorize в Swagger заработает,
  когда появится `POST /auth/login`. До сдачи заглушку нужно заменить.
- Изменили `db/models.py`: нужна миграция.
  `uv run alembic revision --autogenerate -m "что изменилось"`, файл из `migrations/versions` закоммитить.
- Секреты только в `.env`. Новую переменную добавить в `config.py` и в `.env.example` (без настоящего значения).

Тесты и проверки перед коммитом:

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

Фикстуры в `tests/service/conftest.py`: `client` (без токена), `auth_client` (с пользователем),
`db_session` (тестовая база SQLite), `user`. Postgres и Docker для тестов не нужны.

---
*Проект выполняется в рамках учебного курса магистратуры НИУ ВШЭ.*
