from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash
from wtforms.validators import DataRequired, Optional

from forms import ActionForm, CategoryForm, IssueForm, PRIORITIES, ProjectForm, ROLES, STATUSES, AccountForm
from models import Audit, Category, Issue, Project, User, db

panel = Blueprint("panel", __name__)

def admin_required(view):
    @wraps(view)
    @login_required
    def restricted(*args, **kwargs):
        if current_user.role != "admin":
            abort(403)
        return view(*args, **kwargs)
    return restricted

def save_change(action, entity, item, title):
    try:
        db.session.flush()
        db.session.add(Audit(actor=current_user.username, action=action, entity=entity,
                             entity_id=item.id, title=title))
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return False
    return True

@panel.get("/")
@login_required
def index():
    search = request.args.get("q", "").strip()[:140]
    status = request.args.get("status", "")
    priority = request.args.get("priority", "")
    query = db.select(Issue)
    if search:
        query = query.where(Issue.title.contains(search, autoescape=True))
    if status in STATUSES:
        query = query.where(Issue.status == status)
    if priority in PRIORITIES:
        query = query.where(Issue.priority == priority)
    page = db.paginate(query.order_by(Issue.id.desc()), per_page=6)
    counts = dict(db.session.execute(db.select(Issue.status, db.func.count(Issue.id)).group_by(Issue.status)).all())
    return render_template("index.html", page=page, search=search, status=status, priority=priority,
                           counts=counts)

@panel.get("/issues/<int:issue_id>")
@login_required
def detail(issue_id):
    return render_template("detail.html", issue=db.get_or_404(Issue, issue_id), form=ActionForm())

@panel.route("/issues/new", methods=["GET", "POST"])
@panel.route("/issues/<int:issue_id>/edit", methods=["GET", "POST"])
@admin_required
def issue_form(issue_id=None):
    item = db.get_or_404(Issue, issue_id) if issue_id is not None else Issue()
    form = IssueForm(obj=item)
    form.project_id.choices = [(x.id, x.name) for x in db.session.scalars(db.select(Project).order_by(Project.name))]
    form.category_id.choices = [(x.id, x.name) for x in db.session.scalars(db.select(Category).order_by(Category.name))]
    if form.validate_on_submit():
        form.populate_obj(item)
        if issue_id is None:
            db.session.add(item)
        if save_change("Создание" if issue_id is None else "Изменение", "Заявка", item, item.title):
            flash("Заявка сохранена.", "success")
            return redirect(url_for("panel.detail", issue_id=item.id))
        flash("Проверьте, что проект и категория ещё существуют.", "error")
    return render_template("edit.html", form=form, title="Редактирование заявки" if issue_id else "Новая заявка")

@panel.post("/issues/<int:issue_id>/delete")
@admin_required
def delete_issue(issue_id):
    item = db.get_or_404(Issue, issue_id)
    db.session.delete(item)
    if not save_change("Удаление", "Заявка", item, item.title):
        flash("Удаление не выполнено.", "error")
        return redirect(url_for("panel.detail", issue_id=issue_id))
    flash("Заявка удалена.", "success")
    return redirect(url_for("panel.index"))

directories = {"projects": (Project, ProjectForm, "Проекты", "Проект"),
               "categories": (Category, CategoryForm, "Категории", "Категория"),
               "accounts": (User, AccountForm, "Пользователи", "Пользователь")}

def directory(kind):
    if kind not in directories:
        abort(404)
    return directories[kind]

@panel.get("/directories/<kind>")
@admin_required
def list_directory(kind):
    model, _, title, _ = directory(kind)
    items = db.session.scalars(db.select(model).order_by(model.id)).all()
    return render_template("directory.html", items=items, kind=kind, title=title, form=ActionForm())

@panel.route("/directories/<kind>/new", methods=["GET", "POST"])
@panel.route("/directories/<kind>/<int:record_id>/edit", methods=["GET", "POST"])
@admin_required
def directory_form(kind, record_id=None):
    model, form_class, _, entity = directory(kind)
    item = db.get_or_404(model, record_id) if record_id is not None else model()
    form = form_class(obj=item)
    if model is User:
        # Keep the bootstrap administrator available even when other accounts change.
        password_requirement = Optional() if record_id is not None else DataRequired()
        form.password.validators = [password_requirement, *form.password.validators]
        if record_id == current_user.id:
            form.role.render_kw = {"disabled": True}
            form.role.data = current_user.role
    if form.validate_on_submit():
        if model is User:
            item.username = form.username.data.lower()
            item.role = form.role.data
            if form.password.data:
                item.password_hash = generate_password_hash(form.password.data)
            label = item.username
        else:
            form.populate_obj(item)
            label = item.name
        if record_id is None:
            db.session.add(item)
        if save_change("Создание" if record_id is None else "Изменение", entity, item, label):
            flash("Запись справочника сохранена.", "success")
            return redirect(url_for("panel.list_directory", kind=kind))
        flash("Запись с таким именем уже существует.", "error")
    return render_template("edit.html", form=form,
                           title=("Изменение" if record_id else "Новая запись") + " · " + entity)

@panel.post("/directories/<kind>/<int:record_id>/delete")
@admin_required
def delete_directory(kind, record_id):
    model, _, _, entity = directory(kind)
    item = db.get_or_404(model, record_id)
    if model is User and item.id == current_user.id:
        abort(403)
    label = item.username if model is User else item.name
    db.session.delete(item)
    if not save_change("Удаление", entity, item, label):
        flash("Запись используется в заявках. Сначала перенесите связанные заявки.", "error")
    else:
        flash("Запись удалена.", "success")
    return redirect(url_for("panel.list_directory", kind=kind))

@panel.get("/audit")
@admin_required
def journal():
    page = db.paginate(db.select(Audit).order_by(Audit.id.desc()), per_page=16)
    return render_template("audit.html", page=page)
