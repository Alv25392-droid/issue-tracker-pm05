from flask import Blueprint, flash, redirect, render_template, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from forms import LoginForm
from models import User, db

auth = Blueprint("auth", __name__)
dummy_hash = generate_password_hash("unavailable-account")

@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("panel.index"))
    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.scalar(db.select(User).where(User.username == form.username.data.lower()))
        valid_password = check_password_hash(user.password_hash if user else dummy_hash, form.password.data)
        if user and valid_password:
            session.clear()
            login_user(user)
            return redirect(url_for("panel.index"))
        flash("Проверьте имя пользователя и пароль.", "error")
        return render_template("login.html", form=form), 401
    return render_template("login.html", form=form)

@auth.post("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    return redirect(url_for("auth.login"))
