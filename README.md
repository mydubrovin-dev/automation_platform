# UIS Automation Platform — Инструкция

## Структура проекта
```
automation_platform/
├── backend/
│   ├── app.py           # Flask + Playwright backend
│   └── requirements.txt
└── frontend/
    └── index.html       # Web UI
```

---

## 1. Установка backend

### Требования
- Python 3.10+
- pip

### Установка зависимостей

```bash
cd backend
pip install -r requirements.txt

# Установить браузер Chromium для Playwright
python -m playwright install chromium
python -m playwright install-deps chromium   # системные зависимости (Linux)
```

---

## 2. Запуск backend

```bash
cd backend
python app.py
# Запустится на http://0.0.0.0:5000
```

Или с кастомным портом:
```bash
PORT=8080 python app.py
```

---

## 3. Запуск frontend

Просто откройте `frontend/index.html` в браузере **или** раздайте через любой HTTP-сервер:

```bash
cd frontend
python -m http.server 8888
# Открыть: http://localhost:8888
```

---

## 4. Доступ с телефона через VPN

1. Поднимите VPN-сервер (WireGuard / OpenVPN) на машине, где запущен backend.
2. Подключитесь с телефона к VPN.
3. Откройте в браузере телефона: `http://<VPN-IP>:5000/api/health` — должно вернуть `{"status":"ok"}`.
4. Откройте `http://<VPN-IP>:8888` (frontend).
5. Или раздайте оба порта через nginx/caddy с HTTPS.

---

## 5. Настройка CSS-селекторов (важно!)

Страница UIS — SPA на JavaScript, поэтому CSS-селекторы в `app.py` нужно уточнить под реальную структуру DOM:

1. Авторизуйтесь вручную на https://app.uiscom.ru
2. Откройте DevTools → Elements
3. Найдите поля логина, пароля и кнопку «Войти» → скопируйте их селекторы
4. Найдите поле телефона в карточке сотрудника → скопируйте его селектор
5. Обновите переменные в функциях `run_switch_uis_936` и `run_open_contact_page`

### Текущие заглушки в app.py:
```python
login_selector = "input[type='email'], input[name='login'], ..."
phone_selector = "input[name*='phone'], input[placeholder*='телефон'], ..."
save_selector  = "button:has-text('Сохранить'), button[type='submit']"
```

---

## 6. API endpoints

| Метод | URL | Описание |
|-------|-----|----------|
| GET | /api/health | Проверка работоспособности |
| GET | /api/scenarios | Список сценариев |
| POST | /api/run | Запустить сценарий |
| GET | /api/task/:id | Статус задачи |
| GET | /api/tasks | История задач |
| GET | /api/task/:id/logs/stream | SSE-поток логов |

### Пример запуска через curl:
```bash
curl -X POST http://localhost:5000/api/run \
  -H "Content-Type: application/json" \
  -d '{"scenario_id":"switch_uis_936","params":{"login":"user@example.com","password":"secret","phone_number":"936"}}'
```

---

## 7. Добавление нового сценария

1. Добавьте описание в `SCENARIOS` dict в `app.py`
2. Напишите async функцию `async def run_my_scenario(task_id, params):`
3. Зарегистрируйте её в `SCENARIO_RUNNERS`

---

## 8. Деплой на сервер (опционально)

```bash
# Установить gunicorn
pip install gunicorn

# Запустить production-сервер
gunicorn -w 1 -b 0.0.0.0:5000 --timeout 300 app:app
```

> Используйте `-w 1` (1 воркер), т.к. состояние задач хранится в памяти.  
> Для продакшена рекомендуется Redis + Celery.
