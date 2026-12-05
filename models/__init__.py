from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum("admin", "viewer"), nullable=False, default="viewer")

class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    repository = db.Column(db.String(255))
    pipeline = db.Column(db.String(255))

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(70), nullable=False, unique=True)

class Issue(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.Enum("new", "progress", "review", "closed"), nullable=False, default="new", index=True)
    priority = db.Column(db.Enum("low", "normal", "high"), nullable=False, default="normal")
    project_id = db.Column(db.ForeignKey("project.id"), nullable=False, index=True)
    category_id = db.Column(db.ForeignKey("category.id"), nullable=False, index=True)
    updated_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp(),
                           onupdate=db.func.current_timestamp())
    project = db.relationship(Project, lazy="joined")
    category = db.relationship(Category, lazy="joined")

class Audit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    actor = db.Column(db.String(40), nullable=False)
    action = db.Column(db.String(20), nullable=False)
    entity = db.Column(db.String(20), nullable=False)
    entity_id = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(140), nullable=False)
    event_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
