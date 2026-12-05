import re

import click
from dotenv import load_dotenv
from flask import Flask, render_template
from flask_login import LoginManager
from flask_wtf import CSRFProtect
from werkzeug.security import generate_password_hash

from config import load_config
from forms import ActionForm, PRIORITIES, ROLES, STATUSES
from models import User, db
from routes.auth import auth
from routes.panel import panel

def create_app():
    load_dotenv()
    app = Flask(__name__)
    app.config.from_mapping(load_config())
    db.init_app(app)
    CSRFProtect(app)
    manager = LoginManager(app)
    manager.login_view = "auth.login"
    manager.login_message = None

    @manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.context_processor
    def shared():
        return {"statuses": STATUSES, "priorities": PRIORITIES, "roles": ROLES,
                "action_form": ActionForm()}

    def render_error(error):
        if error.code == 500:
            db.session.rollback()
        messages = {400: ("Проверьте форму", "Обновите страницу и повторите действие."),
                    403: ("Доступ ограничен", "Для этого действия нужна роль администратора."),
                    404: ("Страница не найдена", "Проверьте адрес или вернитесь к заявкам."),
                    500: ("Сервис временно недоступен", "Повторите действие позже.")}
        title, detail = messages[error.code]
        return render_template("error.html", code=error.code, title=title, detail=detail), error.code

    for code in (400, 403, 404, 500):
        app.register_error_handler(code, render_error)

    @app.cli.command("create-user")
    @click.option("--username", prompt=True)
    @click.option("--role", type=click.Choice(["admin", "viewer"]), default="viewer")
    @click.password_option()
    def create_user(username, role, password):
        """Create an initial user in an imported database."""
        username = username.strip().lower()
        if not re.fullmatch(r"[a-z0-9_.-]{3,40}", username) or not 12 <= len(password) <= 128:
            raise click.ClickException("Проверьте имя (3–40 символов) и пароль (12–128 символов).")
        if db.session.scalar(db.select(User.id).where(User.username == username)):
            raise click.ClickException("Пользователь с таким именем уже существует.")
        db.session.add(User(username=username, password_hash=generate_password_hash(password), role=role))
        db.session.commit()
        click.echo("Учётная запись создана.")

    app.register_blueprint(auth)
    app.register_blueprint(panel)
    return app
