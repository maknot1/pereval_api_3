from __future__ import annotations
import traceback
import base64
import json
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import psycopg2
from psycopg2.extras import Json

from .schemas import PerevalIn
from .settings import settings


class DatabaseConnectionError(RuntimeError):
    pass


class DatabaseInsertError(RuntimeError):
    pass


class DatabaseReadError(RuntimeError):
    pass


class DatabaseUpdateError(RuntimeError):
    pass


@dataclass
class Database:
    host: str = settings.db_host
    port: int = settings.db_port
    user: str = settings.db_login
    password: str = settings.db_pass
    dbname: str = settings.db_name
    schema_initialized: bool = False

    def get_connection(self):
        host = str(self.host).strip().replace("\ufeff", "")
        port = int(self.port)
        user = str(self.user).strip().replace("\ufeff", "")
        password = str(self.password).strip().replace("\ufeff", "")
        dbname = str(self.dbname).strip().replace("\ufeff", "")

        print("DB DEBUG:")
        print("host =", repr(host))
        print("port =", repr(port))
        print("user =", repr(user))
        print("dbname =", repr(dbname))
        print("password length =", len(password))

        try:
            connection = psycopg2.connect(
                host=host,
                port=port,
                user=user,
                password=password,
                dbname=dbname,
                connect_timeout=5,
            )
            connection.set_client_encoding("UTF8")
            return connection

        except UnicodeDecodeError as exc:
            raise DatabaseConnectionError(
                "Ошибка подключения к PostgreSQL. "
                "PostgreSQL вернул сообщение об ошибке в несовместимой кодировке. "
                "Проверь, что сервер запущен, база существует, логин и пароль верные. "
                f"Техническая ошибка: {exc!r}"
            ) from exc

        except psycopg2.Error as exc:
            raise DatabaseConnectionError(
                f"Ошибка подключения к базе данных: {exc}"
            ) from exc

    def ensure_schema(self) -> None:
        """Создаёт таблицы из schema.sql, если они ещё не созданы."""
        if self.schema_initialized:
            return

        schema_path = Path(__file__).resolve().parent.parent / "schema.sql"
        if not schema_path.exists():
            self.schema_initialized = True
            return

        try:
            with self.get_connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(self._read_text_with_fallback(schema_path))
            self.schema_initialized = True
        except psycopg2.Error as exc:
            raise DatabaseConnectionError(
                f"Ошибка инициализации схемы базы данных: {exc}"
            ) from exc

    @staticmethod
    def _read_text_with_fallback(path: Path) -> str:
        """Читает SQL-файл, даже если он сохранён не в UTF-8."""
        for encoding in ("utf-8", "utf-8-sig", "cp1251", "latin-1"):
            try:
                return path.read_text(encoding=encoding)
            except UnicodeDecodeError:
                continue

        return path.read_text(encoding="utf-8", errors="ignore")


class PerevalRepository:
    def __init__(self, database: Database):
        self.database = database

    def _ensure_schema(self) -> None:
        ensure_schema = getattr(self.database, "ensure_schema", None)
        if callable(ensure_schema):
            ensure_schema()

    def add_pereval(self, payload: PerevalIn) -> int:
        print("DEBUG 1: add_pereval started")

        self._ensure_schema()
        print("DEBUG 2: schema ensured")

        data = payload.model_dump(mode="json")
        print("DEBUG 3: payload dumped")

        with self.database.get_connection() as connection:
            print("DEBUG 4: connection opened")

            with connection.cursor() as cursor:
                print("DEBUG 5: cursor opened")

                try:
                    print("DEBUG 6: before upsert user")
                    user_id = self._upsert_user(cursor, data["user"])
                    print("DEBUG 7: user_id =", user_id)

                    print("DEBUG 8: before insert coords")
                    coords_id = self._insert_coords(cursor, data["coords"])
                    print("DEBUG 9: coords_id =", coords_id)

                    print("DEBUG 10: before insert pereval")
                    pereval_id = self._insert_pereval(cursor, data, user_id, coords_id)
                    print("DEBUG 11: pereval_id =", pereval_id)

                    print("DEBUG 12: before upsert level")
                    self._upsert_level(cursor, pereval_id, data["level"])
                    print("DEBUG 13: level inserted")

                    print("DEBUG 14: before insert images")
                    self._insert_images(cursor, pereval_id, data["images"])
                    print("DEBUG 15: images inserted")

                    return pereval_id

                except Exception as exc:
                    print("DEBUG ERROR in add_pereval:", repr(exc))
                    traceback.print_exc()
                    connection.rollback()
                    raise

    def get_pereval_by_id(self, pereval_id: int) -> dict[str, Any] | None:
        self._ensure_schema()

        with self.database.get_connection() as connection:
            with connection.cursor() as cursor:
                try:
                    row = self._select_pereval_row(cursor, pereval_id)
                    if row is None:
                        return None
                    columns = [description[0] for description in cursor.description]
                    return self._build_pereval_response(cursor, row, columns)
                except psycopg2.Error as exc:
                    raise DatabaseReadError(f"Ошибка при получении данных: {exc}") from exc

    def get_perevals_by_user_email(self, email: str) -> list[dict[str, Any]]:
        self._ensure_schema()

        with self.database.get_connection() as connection:
            with connection.cursor() as cursor:
                try:
                    cursor.execute(
                        """
                        SELECT
                            p.id,
                            p.beauty_title,
                            p.title,
                            p.other_titles,
                            p.connect,
                            p.add_time,
                            p.status,
                            u.email,
                            u.fam,
                            u.name,
                            u.otc,
                            u.phone,
                            c.latitude,
                            c.longitude,
                            c.height,
                            l.winter,
                            l.summer,
                            l.autumn,
                            l.spring
                        FROM pereval_added AS p
                        JOIN users AS u ON u.id = p.user_id
                        JOIN coords AS c ON c.id = p.coords_id
                        LEFT JOIN pereval_levels AS l ON l.pereval_id = p.id
                        WHERE u.email = %s
                        ORDER BY p.id;
                        """,
                        (email,),
                    )
                    columns = [description[0] for description in cursor.description]
                    rows = cursor.fetchall()
                    return [self._build_pereval_response(cursor, row, columns) for row in rows]
                except psycopg2.Error as exc:
                    raise DatabaseReadError(f"Ошибка при получении данных: {exc}") from exc

    def update_pereval(self, pereval_id: int, payload: PerevalIn) -> tuple[int, str | None]:
        self._ensure_schema()
        data = payload.model_dump(mode="json")

        with self.database.get_connection() as connection:
            with connection.cursor() as cursor:
                try:
                    cursor.execute(
                        """
                        SELECT
                            p.id,
                            p.status,
                            p.coords_id,
                            u.email,
                            u.fam,
                            u.name,
                            u.otc,
                            u.phone
                        FROM pereval_added AS p
                        JOIN users AS u ON u.id = p.user_id
                        WHERE p.id = %s
                        FOR UPDATE;
                        """,
                        (pereval_id,),
                    )
                    row = cursor.fetchone()
                    if row is None:
                        return 0, f"Запись с id={pereval_id} не найдена"

                    current = self._row_to_dict(
                        cursor,
                        row,
                        ["id", "status", "coords_id", "email", "fam", "name", "otc", "phone"],
                    )

                    if current["status"] != "new":
                        return 0, (
                            "Редактирование невозможно: "
                            f"статус записи '{current['status']}', а должен быть 'new'"
                        )

                    protected_error = self._check_protected_user_fields(current, data["user"])
                    if protected_error:
                        return 0, protected_error

                    self._update_coords(cursor, current["coords_id"], data["coords"])
                    self._update_pereval(cursor, pereval_id, data)
                    self._upsert_level(cursor, pereval_id, data["level"])

                    cursor.execute("DELETE FROM pereval_images WHERE pereval_id = %s;", (pereval_id,))
                    self._insert_images(cursor, pereval_id, data["images"])

                    return 1, None
                except DatabaseInsertError as exc:
                    connection.rollback()
                    raise DatabaseUpdateError(f"Ошибка при обновлении изображений: {exc}") from exc
                except psycopg2.Error as exc:
                    connection.rollback()
                    raise DatabaseUpdateError(f"Ошибка при обновлении данных: {exc}") from exc

    @staticmethod
    def _upsert_user(cursor, user: dict[str, Any]) -> int:
        cursor.execute(
            """
            INSERT INTO users (email, fam, name, otc, phone)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (email)
            DO UPDATE SET
                fam = EXCLUDED.fam,
                name = EXCLUDED.name,
                otc = EXCLUDED.otc,
                phone = EXCLUDED.phone
            RETURNING id;
            """,
            (user["email"], user["fam"], user["name"], user["otc"], user["phone"]),
        )
        return cursor.fetchone()[0]

    @staticmethod
    def _insert_coords(cursor, coords: dict[str, Any]) -> int:
        cursor.execute(
            """
            INSERT INTO coords (latitude, longitude, height)
            VALUES (%s, %s, %s)
            RETURNING id;
            """,
            (coords["latitude"], coords["longitude"], coords["height"]),
        )
        return cursor.fetchone()[0]

    @staticmethod
    def _insert_pereval(
        cursor,
        payload: dict[str, Any],
        user_id: int,
        coords_id: int,
    ) -> int:
        raw_payload = json.loads(json.dumps(payload, ensure_ascii=False))
        cursor.execute(
            """
            INSERT INTO pereval_added (
                beauty_title,
                title,
                other_titles,
                connect,
                add_time,
                user_id,
                coords_id,
                status,
                raw_data
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'new', %s)
            RETURNING id;
            """,
            (
                payload["beauty_title"],
                payload["title"],
                payload["other_titles"],
                payload["connect"],
                payload["add_time"],
                user_id,
                coords_id,
                Json(raw_payload),
            ),
        )
        return cursor.fetchone()[0]

    @staticmethod
    def _update_pereval(cursor, pereval_id: int, payload: dict[str, Any]) -> None:
        raw_payload = json.loads(json.dumps(payload, ensure_ascii=False))
        cursor.execute(
            """
            UPDATE pereval_added
            SET
                beauty_title = %s,
                title = %s,
                other_titles = %s,
                connect = %s,
                add_time = %s,
                raw_data = %s
            WHERE id = %s;
            """,
            (
                payload["beauty_title"],
                payload["title"],
                payload["other_titles"],
                payload["connect"],
                payload["add_time"],
                Json(raw_payload),
                pereval_id,
            ),
        )

    @staticmethod
    def _update_coords(cursor, coords_id: int, coords: dict[str, Any]) -> None:
        cursor.execute(
            """
            UPDATE coords
            SET latitude = %s, longitude = %s, height = %s
            WHERE id = %s;
            """,
            (coords["latitude"], coords["longitude"], coords["height"], coords_id),
        )

    @staticmethod
    def _upsert_level(cursor, pereval_id: int, level: dict[str, Any]) -> None:
        cursor.execute(
            """
            INSERT INTO pereval_levels (pereval_id, winter, summer, autumn, spring)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (pereval_id)
            DO UPDATE SET
                winter = EXCLUDED.winter,
                summer = EXCLUDED.summer,
                autumn = EXCLUDED.autumn,
                spring = EXCLUDED.spring;
            """,
            (
                pereval_id,
                level["winter"],
                level["summer"],
                level["autumn"],
                level["spring"],
            ),
        )

    def _insert_images(self, cursor, pereval_id: int, images: list[dict[str, Any]]) -> None:
        for image in images:
            binary_data = self._decode_image(image["data"])
            cursor.execute(
                """
                INSERT INTO pereval_images (pereval_id, title, img)
                VALUES (%s, %s, %s);
                """,
                (pereval_id, image["title"], psycopg2.Binary(binary_data)),
            )

    @staticmethod
    def _decode_image(data: str) -> bytes:
        prepared = data
        if "," in data and data.startswith("data:"):
            prepared = data.split(",", 1)[1]

        try:
            return base64.b64decode(prepared)
        except Exception as exc:
            raise DatabaseInsertError(f"Некорректные данные изображения: {exc}") from exc

    @staticmethod
    def _row_to_dict(cursor, row: tuple[Any, ...], columns: list[str] | None = None) -> dict[str, Any]:
        if columns is None:
            columns = [description[0] for description in cursor.description]
        return dict(zip(columns, row))

    @staticmethod
    def _to_json_value(value: Any) -> Any:
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        return value

    def _select_pereval_row(self, cursor, pereval_id: int) -> tuple[Any, ...] | None:
        cursor.execute(
            """
            SELECT
                p.id,
                p.beauty_title,
                p.title,
                p.other_titles,
                p.connect,
                p.add_time,
                p.status,
                u.email,
                u.fam,
                u.name,
                u.otc,
                u.phone,
                c.latitude,
                c.longitude,
                c.height,
                l.winter,
                l.summer,
                l.autumn,
                l.spring
            FROM pereval_added AS p
            JOIN users AS u ON u.id = p.user_id
            JOIN coords AS c ON c.id = p.coords_id
            LEFT JOIN pereval_levels AS l ON l.pereval_id = p.id
            WHERE p.id = %s;
            """,
            (pereval_id,),
        )
        return cursor.fetchone()

    def _build_pereval_response(
        self,
        cursor,
        row: tuple[Any, ...],
        columns: list[str],
    ) -> dict[str, Any]:
        data = self._row_to_dict(cursor, row, columns)
        pereval_id = data["id"]

        cursor.execute(
            """
            SELECT title, img
            FROM pereval_images
            WHERE pereval_id = %s
            ORDER BY id;
            """,
            (pereval_id,),
        )
        images = []
        for title, img in cursor.fetchall():
            image_bytes = bytes(img)
            images.append(
                {
                    "title": title,
                    "data": base64.b64encode(image_bytes).decode("ascii"),
                }
            )

        return {
            "id": data["id"],
            "status": data["status"],
            "beauty_title": data["beauty_title"],
            "title": data["title"],
            "other_titles": data["other_titles"],
            "connect": data["connect"],
            "add_time": self._to_json_value(data["add_time"]),
            "user": {
                "email": data["email"],
                "fam": data["fam"],
                "name": data["name"],
                "otc": data["otc"] or "",
                "phone": data["phone"],
            },
            "coords": {
                "latitude": self._to_json_value(data["latitude"]),
                "longitude": self._to_json_value(data["longitude"]),
                "height": data["height"],
            },
            "level": {
                "winter": data["winter"] or "",
                "summer": data["summer"] or "",
                "autumn": data["autumn"] or "",
                "spring": data["spring"] or "",
            },
            "images": images,
        }

    @staticmethod
    def _check_protected_user_fields(
        current_user: dict[str, Any],
        new_user: dict[str, Any],
    ) -> str | None:
        protected_fields = {
            "email": "email",
            "fam": "фамилию",
            "name": "имя",
            "otc": "отчество",
            "phone": "номер телефона",
        }

        for field, title in protected_fields.items():
            current_value = current_user.get(field) or ""
            new_value = new_user.get(field) or ""
            if str(current_value) != str(new_value):
                return f"Нельзя изменять {title} пользователя"

        return None
