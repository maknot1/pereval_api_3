from __future__ import annotations

import os
from pathlib import Path


def read_text_with_fallback(path: Path) -> str:
    """Читает текстовый файл, даже если он сохранён не в UTF-8."""
    for encoding in ("utf-8", "utf-8-sig", "cp1251", "latin-1"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue

    return path.read_text(encoding="utf-8", errors="ignore")


def load_dotenv(path: str = ".env") -> None:
    """Простая загрузка .env без внешних зависимостей."""
    env_path = Path(path)
    if not env_path.exists():
        return

    for line in read_text_with_fallback(env_path).splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ[key] = value


load_dotenv()


class Settings:
    db_host: str = os.getenv("FSTR_DB_HOST", "localhost")
    db_port: int = int(os.getenv("FSTR_DB_PORT", "5432"))
    db_login: str = os.getenv("FSTR_LOGIN", os.getenv("FSTR_DB_LOGIN", "postgres"))
    db_pass: str = os.getenv("FSTR_PASS", os.getenv("FSTR_DB_PASS", "postgres"))
    db_name: str = os.getenv("FSTR_DB_NAME", "pereval")


settings = Settings()
