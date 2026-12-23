"""Gestionnaire de taches : application de demonstration du PFA DevSecOps."""
import os

from flask import (Flask, abort, flash, jsonify, redirect, render_template,
                   request, session, url_for)
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash

SECURITY_HEADERS = {
    # Seules les ressources de notre site sont chargees, jamais dans un cadre.
    "Content-Security-Policy": (
        "default-src 'self'; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'"),
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
    "Permissions-Policy": "camera=(), geolocation=(), microphone=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Embedder-Policy": "require-corp",
    "Cross-Origin-Resource-Policy": "same-origin",
}

db = SQLAlchemy()
csrf = CSRFProtect()


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)


class Task(db.Model):
    __tablename__ = "tasks"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    done = db.Column(db.Boolean, default=False, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)


def create_app(config=None):
    app = Flask(__name__)
    if config:
        app.config.update(config)
    else:
        # Aucun secret dans le code : tout vient de l'environnement.
        app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
        app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    db.init_app(app)
    csrf.init_app(app)
    with app.app_context():
        db.create_all()
    register_routes(app)
    return app


def register_routes(app):
    def user_tasks():
        query = db.select(Task).filter_by(user_id=session["user_id"])
        return db.session.scalars(query.order_by(Task.id)).all()

    def get_own_task(task_id):
        task = db.session.get(Task, task_id)
        if task is None or task.user_id != session["user_id"]:
            abort(404)
        return task

    @app.before_request
    def require_login():
        public = {"login", "register", "health", "static"}
        if request.endpoint in public or "user_id" in session:
            return None
        if request.path.startswith("/api/"):
            return jsonify(error="authentification requise"), 401
        return redirect(url_for("login"))

    @app.after_request
    def add_security_headers(response):
        response.headers.update(SECURITY_HEADERS)
        if request.endpoint != "static":
            # Pages personnelles : ne pas les garder en cache.
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            query = db.select(User).filter_by(username=username)
            if not 3 <= len(username) <= 50 or len(password) < 8:
                flash("Nom : 3 à 50 caractères. Mot de passe : 8 minimum.")
            elif db.session.scalar(query):
                flash("Ce nom est déjà utilisé.")
            else:
                db.session.add(User(
                    username=username,
                    password_hash=generate_password_hash(password)))
                db.session.commit()
                flash("Compte créé, connectez-vous.")
                return redirect(url_for("login"))
        return render_template("auth.html", title="Créer un compte")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            query = db.select(User).filter_by(
                username=request.form.get("username", "").strip())
            user = db.session.scalar(query)
            password = request.form.get("password", "")
            if user and check_password_hash(user.password_hash, password):
                session.clear()
                session["user_id"] = user.id
                return redirect(url_for("index"))
            flash("Identifiants incorrects.")
        return render_template("auth.html", title="Connexion")

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.get("/")
    def index():
        return render_template("tasks.html", tasks=user_tasks())

    @app.post("/tasks")
    def add_task():
        title = request.form.get("title", "").strip()
        if 1 <= len(title) <= 200:
            db.session.add(Task(title=title, user_id=session["user_id"]))
            db.session.commit()
        else:
            flash("Le titre doit contenir 1 à 200 caractères.")
        return redirect(url_for("index"))

    @app.post("/tasks/<int:task_id>/toggle")
    def toggle_task(task_id):
        task = get_own_task(task_id)
        task.done = not task.done
        db.session.commit()
        return redirect(url_for("index"))

    @app.post("/tasks/<int:task_id>/delete")
    def delete_task(task_id):
        db.session.delete(get_own_task(task_id))
        db.session.commit()
        return redirect(url_for("index"))

    @app.get("/api/tasks")
    def api_tasks():
        return jsonify([{"id": t.id, "title": t.title, "done": t.done}
                        for t in user_tasks()])

    @app.get("/api/search")
    def api_search():
        word = request.args.get("q", "")
        query = db.select(Task).filter_by(user_id=session["user_id"]).where(
            Task.title.contains(word, autoescape=True)).order_by(Task.id)
        return jsonify([{"id": t.id, "title": t.title}
                        for t in db.session.scalars(query)])
