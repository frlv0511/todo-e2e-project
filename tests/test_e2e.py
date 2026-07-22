"""
Комбинированный E2E-набор для TODO-приложения: один и тот же сценарий
проверяется на всех трёх уровнях — UI, API и БД.

Все тесты работают против настоящего HTTP-сервера (фикстура live_server из
conftest.py), поэтому Playwright открывает реальные страницы, а requests
делает реальные HTTP-запросы к тому же серверу.
"""
import requests
from playwright.sync_api import expect

from app import db as db_module


# ---------- UI: создание задачи через форму и проверка, что она появилась ----------

def test_ui_create_task_appears_in_list(page, live_server_url):
    """Задача, созданная через UI-форму, должна сразу отобразиться в списке."""
    page.goto(live_server_url)

    page.fill("#task-input", "Купить молоко")
    page.click("#add-task-btn")

    task_item = page.locator(".task-item", has_text="Купить молоко")
    expect(task_item).to_be_visible()


def test_ui_toggle_task_marks_it_done(page, live_server_url):
    """Отметка чекбокса должна визуально помечать задачу как выполненную."""
    page.goto(live_server_url)
    page.fill("#task-input", "Помыть машину")
    page.click("#add-task-btn")

    task_item = page.locator(".task-item", has_text="Помыть машину")
    task_item.locator("input[type=checkbox]").check()

    expect(task_item).to_have_class("task-item done")


# ---------- API: создание задачи напрямую через JSON API ----------

def test_api_create_task_returns_expected_json(live_server_url):
    """POST /api/tasks должен вернуть 201 и созданную задачу с корректными полями."""
    response = requests.post(f"{live_server_url}/api/tasks", json={"title": "Сделать отчёт"})
    data = response.json()

    assert response.status_code == 201
    assert data["title"] == "Сделать отчёт"
    assert data["done"] == 0
    assert "id" in data


def test_api_create_task_without_title_returns_400(live_server_url):
    """POST /api/tasks без title должен вернуть 400."""
    response = requests.post(f"{live_server_url}/api/tasks", json={})
    assert response.status_code == 400


# ---------- Полный цикл: UI создаёт -> API видит -> БД хранит ----------

def test_task_created_in_ui_is_visible_via_api_and_in_db(page, live_server_url, db_path):
    """
    Полный E2E-цикл одного действия:
    1. Создаём задачу через UI (Playwright).
    2. Проверяем, что она видна через API (requests).
    3. Проверяем, что она реально записана в БД (прямой SQL-запрос).
    """
    task_title = "Полить цветы"

    # 1. UI
    page.goto(live_server_url)
    page.fill("#task-input", task_title)
    page.click("#add-task-btn")
    expect(page.locator(".task-item", has_text=task_title)).to_be_visible()

    # 2. API
    api_response = requests.get(f"{live_server_url}/api/tasks")
    tasks_from_api = api_response.json()
    matching_api = [t for t in tasks_from_api if t["title"] == task_title]
    assert len(matching_api) == 1

    # 3. БД напрямую, в обход и UI, и API
    task_in_db = db_module.get_task_by_title(db_path, task_title)
    assert task_in_db is not None
    assert task_in_db["title"] == task_title
    assert task_in_db["done"] == 0


def test_task_created_via_api_appears_in_ui_after_reload(page, live_server_url):
    """Задача, созданная через API, должна отобразиться в UI после обновления страницы."""
    requests.post(f"{live_server_url}/api/tasks", json={"title": "Позвонить клиенту"})

    page.goto(live_server_url)
    expect(page.locator(".task-item", has_text="Позвонить клиенту")).to_be_visible()


def test_delete_task_removes_it_from_ui_and_db(page, live_server_url, db_path):
    """Удаление задачи через UI должно убрать её из интерфейса и из БД."""
    page.goto(live_server_url)
    page.fill("#task-input", "Временная задача")
    page.click("#add-task-btn")

    task_item = page.locator(".task-item", has_text="Временная задача")
    expect(task_item).to_be_visible()
    task_item.locator(".delete-btn").click()

    expect(page.locator(".task-item", has_text="Временная задача")).to_have_count(0)
    assert db_module.get_task_by_title(db_path, "Временная задача") is None
