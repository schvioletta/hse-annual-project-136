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

FastAPI-сервис прогноза цен Day-Ahead: код в `src/service`, база через SQLAlchemy и Alembic,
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
uv run uvicorn service.main:app --reload
```

### Авторизация

Все маршруты, кроме `/info`, `/health`, `/auth/register` и `/auth/login`, закрыты токеном.

```bash
# регистрация: JSON, имя от 3 до 32 символов, пароль от 8 до 128
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "demo", "password": "demo-password"}'

# вход: данные формы, не JSON
curl -X POST http://localhost:8000/auth/login \
  -d "username=demo" -d "password=demo-password"
```

Вход возвращает `{"access_token": "...", "token_type": "bearer"}`. Значение `access_token` сохранить
в переменную, её используют все примеры ниже:

```bash
TOKEN="сюда значение access_token"
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/auth/me
```

В Swagger токен вручную не нужен: кнопка Authorize, имя и пароль. Токен живёт
`ACCESS_TOKEN_EXPIRE_MINUTES` минут (по умолчанию 60), потом нужно войти заново.
Ошибки: 400 если имя занято, 401 при неверной паре или токене, 422 при нарушении схемы.

### Формат POST /forward

Нужен токен (см. «Авторизация»). Клиент присылает прогнозные факторы на часы
следующих суток и историю цены; календарь и лаги сервис считает сам.

```bash
curl -X POST http://localhost:8000/forward \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{
    "points": [{
      "timestamp": "2027-01-15T00:00:00+01:00",
      "demand_forecast_mwh": 5100.0, "solar_forecast_mwh": 0.0, "wind_forecast_mwh": 210.0,
      "nuclear_forecast_mwh": 1900.0, "temperature_forecast_c": -2.5,
      "net_exchange_forecast_mwh": 1500.0
    }],
    "price_history": [
      {"timestamp": "2027-01-08T00:00:00+01:00", "price_eur_mwh": 95.0},
      {"timestamp": "2027-01-13T01:00:00+01:00", "price_eur_mwh": 84.0}, {"timestamp": "2027-01-13T02:00:00+01:00", "price_eur_mwh": 80.5},
      {"timestamp": "2027-01-13T03:00:00+01:00", "price_eur_mwh": 78.0}, {"timestamp": "2027-01-13T04:00:00+01:00", "price_eur_mwh": 77.5},
      {"timestamp": "2027-01-13T05:00:00+01:00", "price_eur_mwh": 82.0}, {"timestamp": "2027-01-13T06:00:00+01:00", "price_eur_mwh": 96.5},
      {"timestamp": "2027-01-13T07:00:00+01:00", "price_eur_mwh": 118.0}, {"timestamp": "2027-01-13T08:00:00+01:00", "price_eur_mwh": 131.5},
      {"timestamp": "2027-01-13T09:00:00+01:00", "price_eur_mwh": 127.0}, {"timestamp": "2027-01-13T10:00:00+01:00", "price_eur_mwh": 115.5},
      {"timestamp": "2027-01-13T11:00:00+01:00", "price_eur_mwh": 108.0}, {"timestamp": "2027-01-13T12:00:00+01:00", "price_eur_mwh": 104.5},
      {"timestamp": "2027-01-13T13:00:00+01:00", "price_eur_mwh": 101.0}, {"timestamp": "2027-01-13T14:00:00+01:00", "price_eur_mwh": 103.5},
      {"timestamp": "2027-01-13T15:00:00+01:00", "price_eur_mwh": 109.0}, {"timestamp": "2027-01-13T16:00:00+01:00", "price_eur_mwh": 121.5},
      {"timestamp": "2027-01-13T17:00:00+01:00", "price_eur_mwh": 138.0}, {"timestamp": "2027-01-13T18:00:00+01:00", "price_eur_mwh": 146.5},
      {"timestamp": "2027-01-13T19:00:00+01:00", "price_eur_mwh": 142.0}, {"timestamp": "2027-01-13T20:00:00+01:00", "price_eur_mwh": 129.5},
      {"timestamp": "2027-01-13T21:00:00+01:00", "price_eur_mwh": 116.0}, {"timestamp": "2027-01-13T22:00:00+01:00", "price_eur_mwh": 107.5},
      {"timestamp": "2027-01-13T23:00:00+01:00", "price_eur_mwh": 99.0}, {"timestamp": "2027-01-14T00:00:00+01:00", "price_eur_mwh": 91.5}
    ]
  }'
```

- `points`: от 1 до 25 часов подряд (25 в день перевода часов).
- `price_history`: цены прошедших часов, порядок не важен. Для каждого часа прогноза нужны цены за 24 и 168 ч до него и за все часы с 47 по 24 ч до него (окно для среднего и разброса). Проще всего прислать неделю подряд перед первым часом. Если какой-то цены нет, ответ 400.
- Запрос на все 25 часов суток перевода времени даёт 400 из-за последнего часа: цена за 24 ч до него это первый час тех же суток, она ещё неизвестна. На такой день присылайте первые 24 часа.
- `timestamp` на начало часа и только с часовым поясом.
- Ответ: `id`, `model_name`, `model_version`, `created_at`, `predictions` (список `timestamp`, `price_eur_mwh`).
- Ошибки: 422 при нарушении схемы, 400 если истории не хватает, 401 без токена.

### Модель

Сервис считает прогноз моделью Lasso с новыми признаками (лучшая по validation в ЧП3, `ml/ML.ipynb`):
MAE 21.46 на validation и 19.02 на test (EUR/MWh). Код обучения `src/dayahead/model.py`, признаки в
сервисе считает `service/services/lasso.py` теми же правилами, совпадение проверяет `tests/service/test_lasso.py`.

Модель обучается на train и validation и лежит в `models/model.joblib` (5 КБ: коэффициенты и средние
значения признаков, строк данных в файле нет). Путь задаёт `MODEL_PATH`; если он не задан, работает
заглушка «цена сутки назад». Чтобы обучить заново, нужен приватный CSV в `data/raw/`:

```bash
uv run python scripts/train_model.py        # создаёт models/model.joblib и печатает метрики
```

### История и статистика

Все три маршрута работают с прогнозами текущего пользователя. Фильтры передаются в строке
запроса. `date_from` и `date_to` задают даты **создания запроса** в UTC включительно
(`YYYY-MM-DD`). Можно указать только одну границу. `model_name` и `model_version` задают
точное имя и версию модели.

- `GET /history` возвращает последние запросы первыми. В `items` у каждого прогноза есть
  цены по часам, начало и конец прогноза, число часов и время расчёта.
  `limit` задаёт размер страницы (от 1 до 100, по умолчанию 20), `offset` задаёт число
  пропущенных записей (по умолчанию 0). `total` показывает, сколько записей подошло под фильтры.
- `GET /stats` считает запросы (`total`) и часы прогноза (`total_points`) по всей выборке.
  Для двух прогнозов на 24 и 3 часа получим `total=2` и `total_points=27`. В `duration_ms` возвращаются
  среднее время расчёта и перцентили p50, p90, p95, p99. Если записей нет, оба счётчика
  равны нулю, а `duration_ms` равен `null`.
- `DELETE /history` возвращает число удалённых записей в `deleted`. **Без фильтров удаляется
  вся история текущего пользователя.** Чтобы проверить выборку, сначала вызовите
  `GET /history` с теми же фильтрами и посмотрите `total`. Параметры `limit` и `offset`
  доступны только для `GET /history`.

Без токена сервис отвечает 401, при неверных параметрах или обратном порядке дат — 422.

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/history?model_name=lasso_features&limit=10&offset=0"
curl -H "Authorization: Bearer $TOKEN" "http://localhost:8000/stats?model_name=lasso_features"
curl -H "Authorization: Bearer $TOKEN" "http://localhost:8000/history?date_to=2026-01-01"
curl -X DELETE -H "Authorization: Bearer $TOKEN" "http://localhost:8000/history?date_to=2026-01-01"
```

### Таблицы

`users` (миграция `0001`): `id`, `username` (уникальное), `hashed_password`, `is_active`, `created_at`.

В таблицу `predictions` (миграция `0002`) попадает одна запись на каждый успешный вызов
`POST /forward`. История и статистика используют эту же таблицу.

| Колонка | Тип | Примечание |
|---|---|---|
| `id` | int, PK | |
| `user_id` | int, FK `users.id`, индекс | кто запросил |
| `created_at` | datetime UTC, индекс | фильтр по дате в `/history` |
| `model_name` | str(64) | |
| `model_version` | str(32) | |
| `target_start` | datetime UTC, индекс | первый час прогноза |
| `target_end` | datetime UTC | последний час прогноза |
| `n_points` | int | сколько часов |
| `predictions` | JSON | список `{timestamp, price_eur_mwh}` |
| `duration_ms` | float | время расчёта прогноза без записи в базу, для `/stats` |

Входные данные запроса в базу не пишем. Меняем колонки только по договорённости обоих блоков.

### Для команды: где чей блок

Общая ветка `feature/cp4-service`. Свой блок делаем в ветке от неё (`feature/cp4-forward`,
`feature/cp4-history`, `feature/cp4-auth`), PR открываем в `feature/cp4-service`, не в `main`.

| Блок | Автор | Файлы |
|---|---|---|
| Каркас, `/info`, `/health`, таблица `users`, Docker, сборка | Михаил Николаев | `main.py`, `config.py`, `api/deps.py`, `api/system.py`, `db/base.py`, `db/session.py`, `migrations/env.py` |
| Прогноз: модель из ЧП3, `POST /forward`, запись в базу | Виолетта Щеблыкина | новый `api/forward.py`; свой класс рядом с `services/predictor.py`, одна строка в `get_predictor` (`api/deps.py`); запись через функцию из `db/predictions.py`; файл модели добавить в `Dockerfile` (`COPY`), иначе его не будет в образе |
| История и статистика (`GET /history` с фильтрами и пагинацией, `GET /stats`, `DELETE /history`) | Владислав Велем | `api/history.py`, `schemas/history.py`, `services/history.py`, запросы к таблице `predictions` в `db/predictions.py` |
| Авторизация: регистрация, вход, JWT | Михаил Писмаров | `services/security.py`, `api/auth.py`, `schemas/auth.py`, `db/users.py`, тело `get_current_user` в `api/deps.py` |

Пути указаны от `src/service`. Правила:

- Слои: маршрут в `api/` разбирает запрос и выбирает код ответа, логика в `services/`, запросы к базе в `db/`,
  форматы в `schemas/`. Новый роутер подключается в `main.py`.
- Зависимости брать готовые из `api/deps.py`: `DbSession`, `CurrentUser`, `ModelDep`, `SettingsDep`.
  Закрытый маршрут это параметр `user: CurrentUser`, пример в `api/auth.py`.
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
Каждый блок пишет тесты на свои маршруты в своём файле `tests/service/test_<блок>.py`.

Тесты по требованиям ЧП4 (pytest + TestClient):

| Блок | Обязательные тесты |
|---|---|
| Каркас | `GET /info`, `GET /health`, миграции совпадают с моделями (готово) |
| Прогноз | 422 на неверный запрос `/forward`; основной сценарий: прогноз вернулся и записан в базу |
| Авторизация | 401 без токена и с неверным токеном; регистрация и вход |
| История | `/history` с фильтрами и пагинацией, `/stats`; `DELETE /history` без токена 401, с токеном удаляет записи |

---
*Проект выполняется в рамках учебного курса магистратуры НИУ ВШЭ.*
