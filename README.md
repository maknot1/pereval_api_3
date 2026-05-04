# Pereval API

REST API для Федерации спортивного туризма. Сервис принимает данные о горных перевалах, сохраняет их в PostgreSQL, позволяет получить запись по id, отредактировать запись в статусе `new` и получить список записей пользователя по email.

## Что было реализовано

- Класс `Database` для подключения к PostgreSQL.
- Класс `PerevalRepository` для работы с таблицами БД.
- Метод `POST /submitData` для добавления новой записи о перевале.
- Метод `GET /submitData/{id}` для получения одной записи по id.
- Метод `PATCH /submitData/{id}` для редактирования записи в статусе `new`.
- Метод `GET /submitData/?user__email=<email>` для получения всех записей пользователя по email.
- Автоматическая установка статуса `new` при создании записи.
- Запрет изменения данных пользователя при `PATCH`: email, фамилия, имя, отчество, телефон.
- Чтение настроек подключения к БД из переменных окружения.
- Swagger/OpenAPI-документация через FastAPI.
- Базовые тесты для REST API и методов класса работы с БД.

## Стек

- Python
- FastAPI
- PostgreSQL
- psycopg2-binary
- Pydantic
- Pytest

## Структура проекта

```text
pereval_api/
├─ app/
│  ├─ __init__.py
│  ├─ db.py
│  ├─ main.py
│  ├─ schemas.py
│  └─ settings.py
├─ tests/
│  ├─ conftest.py
│  ├─ test_api.py
│  └─ test_repository.py
├─ .env.example
├─ .gitignore
├─ README.md
├─ requirements.txt
└─ schema.sql
```

## Переменные окружения

Проект использует переменные окружения для подключения к базе данных:

```env
FSTR_DB_HOST=localhost
FSTR_DB_PORT=5432
FSTR_LOGIN=postgres
FSTR_PASS=postgres
FSTR_DB_NAME=pereval
```

Также оставлена поддержка старых имён переменных как fallback:

```env
FSTR_DB_LOGIN=postgres
FSTR_DB_PASS=postgres
```

Пример файла находится в `.env.example`.

## Установка и запуск

### 1. Клонировать репозиторий

```bash
git clone <ссылка-на-репозиторий>
cd pereval_api
```

### 2. Создать виртуальное окружение

Linux/macOS:

```bash
python -m venv venv
source venv/bin/activate
```

Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Установить зависимости

```bash
pip install -r requirements.txt
```

### 4. Создать базу данных PostgreSQL

```sql
CREATE DATABASE pereval;
```

### 5. Создать таблицы

Выполнить SQL-скрипт из файла `schema.sql` в базе `pereval`.

Пример через `psql`:

```bash
psql -U postgres -d pereval -f schema.sql
```

### 6. Запустить приложение

```bash
uvicorn app.main:app --reload
```

После запуска API будет доступен локально:

```text
http://127.0.0.1:8000
```

## Swagger/OpenAPI

FastAPI автоматически генерирует Swagger-документацию.

После запуска проекта она доступна по адресам:

```text
http://127.0.0.1:8000/docs
http://127.0.0.1:8000/redoc
http://127.0.0.1:8000/openapi.json
```

В Swagger можно проверить все методы API прямо из браузера.

Если API опубликован на хостинге, нужно заменить локальный адрес на адрес хоста. Например:

```text
https://your-domain.example.com/docs
https://your-domain.example.com/submitData
```

## Описание методов API

## POST /submitData

Создаёт новую запись о перевале. При успешном создании запись получает статус `new`.

### Пример запроса

```http
POST /submitData
Content-Type: application/json
```

```json
{
  "beauty_title": "пер.",
  "title": "Пхия",
  "other_titles": "Триев",
  "connect": "",
  "add_time": "2021-09-22T13:18:13",
  "user": {
    "email": "qwerty@mail.ru",
    "fam": "Пупкин",
    "name": "Василий",
    "otc": "Иванович",
    "phone": "+7 555 55 55"
  },
  "coords": {
    "latitude": 45.3842,
    "longitude": 7.1525,
    "height": 1200
  },
  "level": {
    "winter": "",
    "summer": "1А",
    "autumn": "1А",
    "spring": ""
  },
  "images": [
    {
      "data": "ZmFrZQ==",
      "title": "Седловина"
    }
  ]
}
```

### Успешный ответ

```json
{
  "status": 200,
  "message": null,
  "id": 1
}
```

### Ошибка валидации

```json
{
  "status": 400,
  "message": "images: Value error, Нужно передать хотя бы одну фотографию",
  "id": null
}
```

### Ошибка сервера или БД

```json
{
  "status": 500,
  "message": "Ошибка подключения к базе данных",
  "id": null
}
```

## GET /submitData/{id}

Возвращает одну запись по id. В ответе выводится вся информация об объекте, включая статус модерации.

### Пример запроса

```http
GET /submitData/1
```

### Пример ответа

```json
{
  "id": 1,
  "status": "new",
  "beauty_title": "пер.",
  "title": "Пхия",
  "other_titles": "Триев",
  "connect": "",
  "add_time": "2021-09-22T13:18:13",
  "user": {
    "email": "qwerty@mail.ru",
    "fam": "Пупкин",
    "name": "Василий",
    "otc": "Иванович",
    "phone": "+7 555 55 55"
  },
  "coords": {
    "latitude": 45.3842,
    "longitude": 7.1525,
    "height": 1200
  },
  "level": {
    "winter": "",
    "summer": "1А",
    "autumn": "1А",
    "spring": ""
  },
  "images": [
    {
      "data": "ZmFrZQ==",
      "title": "Седловина"
    }
  ]
}
```

### Если запись не найдена

```json
{
  "status": 404,
  "message": "Запись не найдена",
  "id": 1
}
```

## PATCH /submitData/{id}

Редактирует существующую запись.

Метод принимает такой же JSON, как `POST /submitData`.

Редактирование разрешено только при статусе:

```text
new
```

Поля пользователя менять нельзя:

- `user.email`
- `user.fam`
- `user.name`
- `user.otc`
- `user.phone`

Остальные поля можно заменить.

### Пример запроса

```http
PATCH /submitData/1
Content-Type: application/json
```

Тело запроса такое же, как у `POST /submitData`.

### Успешный ответ

```json
{
  "state": 1,
  "message": null
}
```

### Если запись нельзя обновить

```json
{
  "state": 0,
  "message": "Редактирование невозможно: статус записи 'accepted', а должен быть 'new'"
}
```

### Если пользователь пытается изменить защищённые поля

```json
{
  "state": 0,
  "message": "Нельзя изменять email пользователя"
}
```

### Если запись не найдена

```json
{
  "state": 0,
  "message": "Запись с id=1 не найдена"
}
```

## GET /submitData/?user__email=<email>

Возвращает список всех объектов, которые пользователь с указанной почтой отправил на сервер.

### Пример запроса

```http
GET /submitData/?user__email=qwerty@mail.ru
```

### Пример ответа

```json
[
  {
    "id": 1,
    "status": "new",
    "beauty_title": "пер.",
    "title": "Пхия",
    "other_titles": "Триев",
    "connect": "",
    "add_time": "2021-09-22T13:18:13",
    "user": {
      "email": "qwerty@mail.ru",
      "fam": "Пупкин",
      "name": "Василий",
      "otc": "Иванович",
      "phone": "+7 555 55 55"
    },
    "coords": {
      "latitude": 45.3842,
      "longitude": 7.1525,
      "height": 1200
    },
    "level": {
      "winter": "",
      "summer": "1А",
      "autumn": "1А",
      "spring": ""
    },
    "images": [
      {
        "data": "ZmFrZQ==",
        "title": "Седловина"
      }
    ]
  }
]
```

Если у пользователя нет записей, API вернёт пустой список:

```json
[]
```

## Примеры curl-запросов

### Создать запись

```bash
curl -X POST "http://127.0.0.1:8000/submitData" \
  -H "Content-Type: application/json" \
  -d '{
    "beauty_title": "пер.",
    "title": "Пхия",
    "other_titles": "Триев",
    "connect": "",
    "add_time": "2021-09-22T13:18:13",
    "user": {
      "email": "qwerty@mail.ru",
      "fam": "Пупкин",
      "name": "Василий",
      "otc": "Иванович",
      "phone": "+7 555 55 55"
    },
    "coords": {
      "latitude": 45.3842,
      "longitude": 7.1525,
      "height": 1200
    },
    "level": {
      "winter": "",
      "summer": "1А",
      "autumn": "1А",
      "spring": ""
    },
    "images": [
      {
        "data": "ZmFrZQ==",
        "title": "Седловина"
      }
    ]
  }'
```

### Получить запись по id

```bash
curl "http://127.0.0.1:8000/submitData/1"
```

### Обновить запись

```bash
curl -X PATCH "http://127.0.0.1:8000/submitData/1" \
  -H "Content-Type: application/json" \
  -d @example.json
```

### Получить записи пользователя по email

```bash
curl "http://127.0.0.1:8000/submitData/?user__email=qwerty@mail.ru"
```

## Тесты

В проект добавлены тесты для REST API и класса `PerevalRepository`.

Запуск тестов:

```bash
pytest
```

Пример успешного результата:

```text
12 passed
```

Тесты проверяют:

- добавление записи через `POST /submitData`;
- получение записи через `GET /submitData/{id}`;
- обработку ситуации, когда запись не найдена;
- обновление записи через `PATCH /submitData/{id}`;
- запрет изменения защищённых полей пользователя;
- получение списка записей по `user__email`;
- ошибку валидации при пустом списке изображений;
- декодирование изображений в `PerevalRepository`;
- запрет редактирования записей не в статусе `new`.

