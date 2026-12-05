from urllib.parse import urlsplit
from flask_wtf import FlaskForm
from wtforms import PasswordField, SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional, Regexp, ValidationError

STATUSES = {"new": "Новая", "progress": "В работе", "review": "На проверке", "closed": "Закрыта"}
PRIORITIES = {"low": "Низкий", "normal": "Обычный", "high": "Высокий"}
ROLES = {"admin": "Администратор", "viewer": "Наблюдатель"}

def trim(value):
    return value.strip() if value else value

def external_url(form, field):
    try:
        parts = urlsplit(field.data)
        if (parts.scheme != "https" or not parts.hostname or parts.username or parts.password
                or any(c.isspace() for c in field.data)):
            raise ValueError
    except ValueError as exc:
        raise ValidationError("Введите обычную ссылку HTTPS.") from exc

class LoginForm(FlaskForm):
    username = StringField("Имя пользователя", [DataRequired(), Length(max=40)], filters=[trim])
    password = PasswordField("Пароль", [DataRequired(), Length(max=128)])

class IssueForm(FlaskForm):
    title = StringField("Название", [DataRequired(), Length(min=3, max=140)], filters=[trim])
    description = TextAreaField("Описание", [DataRequired(), Length(max=4000)], filters=[trim])
    status = SelectField("Статус", choices=list(STATUSES.items()))
    priority = SelectField("Приоритет", choices=list(PRIORITIES.items()), default="normal")
    project_id = SelectField("Проект", coerce=int)
    category_id = SelectField("Категория", coerce=int)

class CategoryForm(FlaskForm):
    name = StringField("Название", [DataRequired(), Length(min=2, max=70)], filters=[trim])

class ProjectForm(FlaskForm):
    name = StringField("Название", [DataRequired(), Length(min=2, max=100)], filters=[trim])
    repository = StringField("Ссылка на репозиторий", [Optional(), Length(max=255), external_url], filters=[trim])
    pipeline = StringField("Ссылка на результаты CI", [Optional(), Length(max=255), external_url], filters=[trim])

class AccountForm(FlaskForm):
    username = StringField("Имя пользователя", [DataRequired(), Length(min=3, max=40),
        Regexp(r"^[A-Za-z0-9_.-]+$", message="Используйте латинские буквы, цифры, точку, дефис или подчёркивание.")],
        filters=[trim])
    password = PasswordField("Пароль", [Length(min=12, max=128)])
    role = SelectField("Роль", choices=list(ROLES.items()), default="viewer")

class ActionForm(FlaskForm):
    pass
