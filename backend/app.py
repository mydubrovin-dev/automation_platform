#!/usr/bin/env python3
"""
UIS Automation Platform — Backend
Flask + Playwright для автоматизации браузера
"""

import asyncio
import json
import logging
import os
import threading
import time
from datetime import datetime
from typing import Optional

from flask import Flask, jsonify, request, Response
from flask_cors import CORS
from playwright.async_api import async_playwright, Browser, Page

# ──────────────────────────────────────────────
# Конфигурация
# ──────────────────────────────────────────────
app = Flask(__name__)
CORS(app, origins="*")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

# Глобальное хранилище состояния задач
tasks: dict[str, dict] = {}

# ──────────────────────────────────────────────
# Сценарии
# ──────────────────────────────────────────────

SCENARIOS = {
    "switch_uis_936": {
        "id": "switch_uis_936",
        "name": "Переключить UIS на 936",
        "description": "Авторизуется в UIS, открывает карточку сотрудника и переключает телефон на 936",
        "params": [
            {"key": "login", "label": "Логин (email)", "type": "text", "required": True},
            {"key": "password", "label": "Пароль", "type": "password", "required": True},
            {"key": "phone_number", "label": "Номер телефона", "type": "text",
             "default": "936", "required": False},
        ]
    },
    "open_contact_page": {
        "id": "open_contact_page",
        "name": "Открыть карточку контакта",
        "description": "Открывает страницу редактирования контакта по recordId",
        "params": [
            {"key": "login", "label": "Логин (email)", "type": "text", "required": True},
            {"key": "password", "label": "Пароль", "type": "password", "required": True},
            {"key": "record_id", "label": "Record ID", "type": "text",
             "default": "8636863", "required": False},
        ]
    }
}

# ──────────────────────────────────────────────
# Вспомогательные функции
# ──────────────────────────────────────────────

def new_task_id() -> str:
    return f"task_{int(time.time() * 1000)}"


def push_log(task_id: str, message: str, level: str = "info"):
    """Добавить строку в лог задачи и распечатать в консоль."""
    ts = datetime.now().strftime("%H:%M:%S")
    entry = {"ts": ts, "level": level, "msg": message}
    if task_id in tasks:
        tasks[task_id]["logs"].append(entry)
    log.info("[%s] %s", task_id, message)


def set_status(task_id: str, status: str, result: Optional[str] = None):
    if task_id in tasks:
        tasks[task_id]["status"] = status
        tasks[task_id]["updated_at"] = datetime.now().isoformat()
        if result is not None:
            tasks[task_id]["result"] = result

# ──────────────────────────────────────────────
# Playwright — асинхронная автоматизация
# ──────────────────────────────────────────────

async def run_switch_uis_936(task_id: str, params: dict):
    """Сценарий: переключить телефон на 936 в UIS."""
    login = params.get("login", "")
    password = params.get("password", "")
    phone = params.get("phone_number", "936")

    target_url = (
        "https://app.uiscom.ru/#controller.id=%22services.ats.staff.controller.ContactEditPage%22"
        "&controller.params.recordId=8636863"
        "&controller.params.backConfig.text=%22%5Cu0412%5Cu0435%5Cu0440%5Cu043d%5Cu0443%5Cu0442%5Cu044c%5Cu0441%5Cu044f%20%5Cu043a%20%5Cu0441%5Cu043f%5Cu0438%5Cu0441%5Cu043a%5Cu0443%20%5Cu0441%5Cu043e%5Cu0442%5Cu0440%5Cu0443%5Cu0434%5Cu043d%5Cu0438%5Cu043a%5Cu043e%5Cu0432%22"
        "&controller.params.backConfig.controller.id=%22Comagic.services.ats.staff.controller.Page%22"
        "&controller.params.backConfig.controller.params.recordId=null"
        "&controller.params.backConfig.controller.action=%22Index%22"
        "&controller.params.backConfig.id=%22Comagic.services.ats.staff.controller.ContactList%22"
        "&siteId=100175"
        "&dateRange.startDate=%222026-05-25T00%3A00%3A00%22"
        "&dateRange.endDate=%222026-05-25T23%3A59%3A59%22"
        "&dateRange.compareStartDate=null&dateRange.compareEndDate=null"
    )

    async with async_playwright() as pw:
        push_log(task_id, "Запуск браузера (headless)…")
        browser: Browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        page: Page = await context.new_page()

        try:
            # ── 1. Открыть страницу входа ──────────────────────────────
            push_log(task_id, "Открываю https://app.uiscom.ru …")
            await page.goto("https://app.uiscom.ru", timeout=30_000)
            await page.wait_for_load_state("networkidle", timeout=30_000)

            # ── 2. Авторизация ─────────────────────────────────────────
            # Ждём поля логина (селекторы могут отличаться — адаптировать под реальную форму)
            push_log(task_id, "Ищу форму авторизации…")
            #login_selector = "input[type='email'], input[name='login'], input[name='email'], input[placeholder*='mail'], input[placeholder*='огин']"
            login_selector = "input type='text' name='login' class='b-auth__emailinput b-auth__emailinput--js_init ok' placeholder='E-mail / логин' data-b-auth__emailinput-bemid='4'"
            await page.wait_for_selector(login_selector, timeout=15_000)

            push_log(task_id, f"Ввожу логин: {login}")
            await page.fill(login_selector, login)

            #pass_selector = "input[type='password']"
            pass_selector = "input type='password' name='password' id='password-input' class='b-auth__passwordinput b-auth__passwordinput--js_init ok' placeholder='Пароль' data-b-auth__passwordinput-bemid='5'"
            await page.wait_for_selector(pass_selector, timeout=5_000)
            await page.fill(pass_selector, password)

            push_log(task_id, "Нажимаю «Войти»…")
            submit_selector = "button[type='submit'], button:has-text('Войти'), button:has-text('Вход')"
            await page.click(submit_selector)
            await page.wait_for_load_state("networkidle", timeout=30_000)

            # Проверка — если снова видна форма логина, значит неверный пароль
            if await page.is_visible(login_selector):
                raise RuntimeError("Ошибка авторизации: неверный логин или пароль")
            push_log(task_id, "Авторизация успешна ✓")

            # ── 3. Переход к целевой странице ──────────────────────────
            push_log(task_id, "Перехожу на страницу карточки контакта…")
            await page.goto(target_url, timeout=30_000)
            await page.wait_for_load_state("networkidle", timeout=30_000)
            await asyncio.sleep(2)

            push_log(task_id, "Страница карточки загружена ✓")

            # ── 4. Поиск поля телефона и ввод номера ───────────────────
            # Селекторы нужно уточнить по реальной структуре DOM страницы
            phone_selector = (
                "input[name*='phone'], input[placeholder*='телефон'], "
                "input[placeholder*='номер'], input[data-field*='phone']"
            )
            push_log(task_id, f"Ищу поле телефона…")

            try:
                await page.wait_for_selector(phone_selector, timeout=10_000)
                current_val = await page.input_value(phone_selector)
                push_log(task_id, f"Текущее значение поля: «{current_val}»")

                await page.fill(phone_selector, phone)
                push_log(task_id, f"Введено новое значение: «{phone}» ✓")

                # ── 5. Сохранить ────────────────────────────────────────
                save_selector = "button:has-text('Сохранить'), button[type='submit']"
                push_log(task_id, "Нажимаю «Сохранить»…")
                await page.click(save_selector)
                await page.wait_for_load_state("networkidle", timeout=15_000)
                push_log(task_id, "Данные сохранены ✓", "success")
                set_status(task_id, "done", f"Телефон переключён на {phone}")

            except Exception as inner_err:
                # Если не нашли поле — делаем скриншот и возвращаем URL
                push_log(task_id, f"Поле телефона не найдено: {inner_err}. Делаю скриншот…", "warn")
                screenshot_path = f"/tmp/{task_id}.png"
                await page.screenshot(path=screenshot_path, full_page=True)
                push_log(task_id, f"Скриншот: {screenshot_path}", "warn")
                current_url = page.url
                push_log(task_id, f"Текущий URL: {current_url}")
                set_status(task_id, "warn",
                           f"Страница открыта ({current_url}), но поле телефона не найдено. "
                           "Уточните CSS-селектор в app.py → run_switch_uis_936.")

        except Exception as e:
            push_log(task_id, f"ОШИБКА: {e}", "error")
            set_status(task_id, "error", str(e))
        finally:
            await browser.close()
            push_log(task_id, "Браузер закрыт.")


async def run_open_contact_page(task_id: str, params: dict):
    """Сценарий: открыть карточку контакта."""
    login = params.get("login", "")
    password = params.get("password", "")
    record_id = params.get("record_id", "8636863")

    url = (
        f"https://app.uiscom.ru/#controller.id=%22services.ats.staff.controller.ContactEditPage%22"
        f"&controller.params.recordId={record_id}&siteId=100175"
    )

    async with async_playwright() as pw:
        push_log(task_id, "Запуск браузера (headless)…")
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await context.new_page()

        try:
            push_log(task_id, "Открываю UIS…")
            await page.goto("https://app.uiscom.ru", timeout=30_000)
            await page.wait_for_load_state("networkidle", timeout=30_000)

            login_selector = "input[type='email'], input[name='login'], input[name='email']"
            await page.wait_for_selector(login_selector, timeout=15_000)
            await page.fill(login_selector, login)
            await page.fill("input[type='password']", password)
            await page.click("button[type='submit'], button:has-text('Войти')")
            await page.wait_for_load_state("networkidle", timeout=30_000)

            if await page.is_visible(login_selector):
                raise RuntimeError("Неверный логин или пароль")
            push_log(task_id, "Авторизован ✓")

            push_log(task_id, f"Открываю карточку (recordId={record_id})…")
            await page.goto(url, timeout=30_000)
            await page.wait_for_load_state("networkidle", timeout=30_000)
            await asyncio.sleep(2)

            title = await page.title()
            push_log(task_id, f"Заголовок страницы: «{title}» ✓")
            set_status(task_id, "done", f"Карточка {record_id} успешно открыта")

        except Exception as e:
            push_log(task_id, f"ОШИБКА: {e}", "error")
            set_status(task_id, "error", str(e))
        finally:
            await browser.close()


# ──────────────────────────────────────────────
# Запуск сценария в отдельном потоке
# ──────────────────────────────────────────────

SCENARIO_RUNNERS = {
    "switch_uis_936": run_switch_uis_936,
    "open_contact_page": run_open_contact_page,
}


def run_in_thread(scenario_id: str, task_id: str, params: dict):
    """Запускает асинхронный сценарий в отдельном потоке с собственным event loop."""
    runner = SCENARIO_RUNNERS.get(scenario_id)
    if runner is None:
        set_status(task_id, "error", f"Неизвестный сценарий: {scenario_id}")
        return

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(runner(task_id, params))
    finally:
        loop.close()

# ──────────────────────────────────────────────
# REST API
# ──────────────────────────────────────────────

@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "ts": datetime.now().isoformat()})


@app.get("/api/scenarios")
def get_scenarios():
    return jsonify(list(SCENARIOS.values()))


@app.post("/api/run")
def run_scenario():
    body = request.get_json(force=True, silent=True) or {}
    scenario_id = body.get("scenario_id")
    params = body.get("params", {})

    if scenario_id not in SCENARIOS:
        return jsonify({"error": f"Сценарий «{scenario_id}» не найден"}), 400

    # Проверка обязательных параметров
    for p in SCENARIOS[scenario_id]["params"]:
        if p["required"] and not params.get(p["key"]):
            return jsonify({"error": f"Обязательный параметр: {p['label']}"}), 400

    task_id = new_task_id()
    tasks[task_id] = {
        "id": task_id,
        "scenario_id": scenario_id,
        "status": "running",
        "params": {k: ("***" if "password" in k else v) for k, v in params.items()},
        "logs": [],
        "result": None,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
    }
    push_log(task_id, f"Сценарий «{SCENARIOS[scenario_id]['name']}» запущен")

    t = threading.Thread(target=run_in_thread, args=(scenario_id, task_id, params), daemon=True)
    t.start()

    return jsonify({"task_id": task_id, "status": "running"})


@app.get("/api/task/<task_id>")
def get_task(task_id: str):
    task = tasks.get(task_id)
    if task is None:
        return jsonify({"error": "Задача не найдена"}), 404
    return jsonify(task)


@app.get("/api/tasks")
def list_tasks():
    # Последние 20 задач, от новых к старым
    sorted_tasks = sorted(tasks.values(), key=lambda t: t["created_at"], reverse=True)[:20]
    return jsonify(sorted_tasks)


@app.get("/api/task/<task_id>/logs/stream")
def stream_logs(task_id: str):
    """SSE-поток логов задачи."""
    def generate():
        seen = 0
        while True:
            task = tasks.get(task_id)
            if task is None:
                yield "data: {\"error\": \"not found\"}\n\n"
                return
            logs = task["logs"]
            while seen < len(logs):
                entry = logs[seen]
                yield f"data: {json.dumps(entry, ensure_ascii=False)}\n\n"
                seen += 1
            if task["status"] in ("done", "error", "warn"):
                yield f"data: {{\"done\": true, \"status\": \"{task['status']}\"}}\n\n"
                return
            time.sleep(0.3)

    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ──────────────────────────────────────────────
# Точка входа
# ──────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    log.info("UIS Automation Platform backend запущен на http://0.0.0.0:%d", port)
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
