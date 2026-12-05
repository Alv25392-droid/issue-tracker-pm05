import os
from sqlalchemy.engine import make_url

def load_config():
    secret = os.environ.get("SECRET_KEY", "")
    database = os.environ.get("DATABASE_URL", "")
    if len(secret) < 32:
        raise RuntimeError("Укажите SECRET_KEY длиной от 32 символов.")
    if not database or make_url(database).drivername not in {"mysql+pymysql", "mariadb+pymysql"}:
        raise RuntimeError("DATABASE_URL должна указывать на MySQL или MariaDB через PyMySQL.")
    return {
        "SECRET_KEY": secret,
        "SQLALCHEMY_DATABASE_URI": database,
        "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True},
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": os.environ.get("COOKIE_SECURE") == "1",
        "MAX_CONTENT_LENGTH": 65536,
    }
