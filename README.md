# TODO App — Комбинированный E2E-проект (UI + API + БД)

Этот проект демонстрирует, что я понимаю всю экосистему тестирования —
не только один слой, а связку **фронтенд + бэкенд + база данных** в одном тестовом наборе.

Простое TODO-приложение на **Flask + SQLite + HTML-шаблоны (Jinja2)**.
Один и тот же пользовательский сценарий (создание/удаление задачи) проверяется
сразу на трёх уровнях:

1. **UI** (Playwright) — открыть страницу, ввести текст, нажать кнопку, проверить, что элемент появился в DOM.
2. **API** (requests) — создать задачу через `POST /api/tasks`, получить список через `GET /api/tasks`.
3. **БД** (sqlite3, напрямую) — убедиться, что запись реально попала в таблицу `tasks`, в обход и UI, и API.

## Архитектура приложения

```
app/
├── __init__.py     # фабрика приложения: UI-роуты (HTML) + JSON API
├── db.py           # слой доступа к БД, чистый SQL (sqlite3)
└── templates/
    └── index.html  # единственная страница со списком задач и формой добавления
```

| Слой | Путь | Назначение |
|---|---|---|
| UI | `GET /` | Страница со списком задач |
| UI | `POST /tasks` | Добавить задачу (форма) |
| UI | `POST /tasks/<id>/toggle` | Отметить задачу выполненной |
| UI | `POST /tasks/<id>/delete` | Удалить задачу |
| API | `GET /api/tasks` | Список задач в JSON |
| API | `POST /api/tasks` | Создать задачу через JSON |
| API | `DELETE /api/tasks/<id>` | Удалить задачу через API |

## Как тесты объединяют все три слоя

Ключевая фикстура `live_server` (`tests/conftest.py`) поднимает **настоящий HTTP-сервер**
Flask-приложения в отдельном потоке (через `werkzeug.serving.make_server`) с отдельной
временной SQLite-базой под каждый тест. Это принципиально: и Playwright, и `requests`
должны стучаться в реальный работающий сервер, а не в тестовый клиент Flask —
только так можно честно проверить весь стек целиком.

Из этой фикстуры получаются три производные:
- `live_server_url` — для Playwright (`page.goto(...)`) и для `requests`;
- `db_path` — путь к файлу БД для прямых SQL-проверок через `app/db.py`.

Пример теста, объединяющего все три уровня (`test_task_created_in_ui_is_visible_via_api_and_in_db`):

```python
def test_task_created_in_ui_is_visible_via_api_and_in_db(page, live_server_url, db_path):
    # 1. Создаём задачу через UI (Playwright)
    page.goto(live_server_url)
    page.fill("#task-input", "Полить цветы")
    page.click("#add-task-btn")

    # 2. Проверяем, что она видна через API (requests)
    tasks = requests.get(f"{live_server_url}/api/tasks").json()
    assert any(t["title"] == "Полить цветы" for t in tasks)

    # 3. Проверяем, что она реально в БД (прямой SQL)
    assert db_module.get_task_by_title(db_path, "Полить цветы") is not None
```

## Тесты в проекте (7 штук)

- `test_ui_create_task_appears_in_list` — UI
- `test_ui_toggle_task_marks_it_done` — UI
- `test_api_create_task_returns_expected_json` — API
- `test_api_create_task_without_title_returns_400` — API, негативный сценарий
- `test_task_created_in_ui_is_visible_via_api_and_in_db` — **UI + API + БД в одном тесте**
- `test_task_created_via_api_appears_in_ui_after_reload` — API → UI
- `test_delete_task_removes_it_from_ui_and_db` — UI + БД

## Установка и запуск

```bash
git clone https://github.com/<ваш-username>/todo-e2e-project.git
cd todo-e2e-project

python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

pip install -r requirements.txt
playwright install chromium

pytest -v
```

Запустить приложение локально (чтобы посмотреть UI глазами):

```bash
python run.py
# открыть http://localhost:5000
```

## Возможности для развития

- Добавить авторизацию пользователей (несколько списков задач).
- Перевести БД на PostgreSQL для приближения к продакшен-стеку.
- Добавить визуальные регрессионные UI-тесты (screenshot diff).
- Разложить тесты по маркерам (`@pytest.mark.ui`, `@pytest.mark.api`, `@pytest.mark.db`)
  для выборочного запуска слоёв.
