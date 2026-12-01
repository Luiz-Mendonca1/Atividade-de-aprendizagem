import os
import sqlite3
import hmac
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

import database
import repository


RESULT_GIFS = {"verygood.gif", "67.gif", "mid.gif", "bad.gif", "verybad.gif"}


def result_gif_for_score(score):
    if score >= 8:
        return "verygood.gif"
    if score >= 6:
        return "67.gif"
    if score == 5:
        return "mid.gif"
    if score == 4:
        return "bad.gif"
    return "verybad.gif"


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("QUIZ_SECRET_KEY", "change-this-development-key"),
        DATABASE=os.environ.get(
            "QUIZ_DATABASE", str(Path(app.instance_path) / "quiz.sqlite3")
        ),
        # Chave solicitada: padrão 0000. Em produção, substitua por variável de ambiente.
        TEACHER_REGISTRATION_KEY=os.environ.get("QUIZ_TEACHER_REGISTRATION_KEY", "0000"),
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    database.init_db(app.config["DATABASE"])

    def auth_db():
        connection = sqlite3.connect(app.config["DATABASE"])
        connection.row_factory = sqlite3.Row
        return connection

    def init_auth_db():
        with auth_db() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('aluno', 'professor'))
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS submission_owners (
                    submission_id INTEGER PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(id)
                )
            """)

    init_auth_db()

    def current_user():
        user_id = session.get("user_id")
        if not user_id:
            return None
        with auth_db() as conn:
            row = conn.execute(
                "SELECT id, username, role FROM users WHERE id = ?", (user_id,)
            ).fetchone()
        if row is None:
            session.clear()
            return None
        return dict(row)

    def login_required(role=None):
        def decorator(view):
            @wraps(view)
            def wrapped(*args, **kwargs):
                user = current_user()
                if user is None:
                    return redirect(url_for("login", next=request.path))
                if role and user["role"] != role:
                    abort(403)
                return view(*args, **kwargs)
            return wrapped
        return decorator

    @app.context_processor
    def inject_user():
        user = current_user()
        return {
            "logged_user": user,
            "is_student": bool(user and user["role"] == "aluno"),
            "is_teacher": bool(user and user["role"] == "professor"),
        }

    @app.get("/")
    def index():
        user = current_user()
        if user:
            return redirect(
                url_for("teacher_dashboard" if user["role"] == "professor" else "quiz")
            )
        return redirect(url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user():
            user = current_user()
            return redirect(
                url_for("teacher_dashboard" if user["role"] == "professor" else "quiz")
            )

        error = None
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            with auth_db() as conn:
                user = conn.execute(
                    "SELECT id, username, password_hash, role FROM users WHERE username = ?",
                    (username,),
                ).fetchone()

            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                destination = (
                    "teacher_dashboard" if user["role"] == "professor" else "quiz"
                )
                return redirect(url_for(destination))
            error = "Usuário ou senha inválidos."

        return render_template("login.html", error=error)

    @app.route("/cadastro", methods=["GET", "POST"])
    def register():
        if current_user():
            return redirect(url_for("index"))

        error = None
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")
            role = request.form.get("role", "aluno")
            teacher_key = request.form.get("teacher_key", "")

            if not username or len(username) > 80:
                error = "Informe um usuário com até 80 caracteres."
            elif role not in ("aluno", "professor"):
                error = "Tipo de usuário inválido."
            elif len(password) < 8:
                error = "A senha deve ter pelo menos 8 caracteres."
            elif password != confirm:
                error = "As senhas não coincidem."
            elif role == "professor" and not hmac.compare_digest(
                teacher_key, str(app.config["TEACHER_REGISTRATION_KEY"])
            ):
                error = "Chave de cadastro de professor incorreta."
            else:
                try:
                    with auth_db() as conn:
                        conn.execute(
                            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                            (username, generate_password_hash(password), role),
                        )
                    role_label = "professor" if role == "professor" else "aluno"
                    flash(
                        f"Cadastro de {role_label} realizado. Faça login para continuar.",
                        "success",
                    )
                    return redirect(url_for("login"))
                except sqlite3.IntegrityError:
                    error = "Esse nome de usuário já está em uso."

        return render_template("register.html", error=error)

    @app.post("/logout")
    @login_required()
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.get("/gifs/<filename>")
    def result_gif(filename):
        if filename not in RESULT_GIFS:
            abort(404)
        return send_from_directory(Path(__file__).with_name("gifs"), filename)

    @app.get("/quiz")
    @login_required("aluno")
    def quiz():
        user = current_user()
        questions = repository.get_questions(app.config["DATABASE"])
        return render_template(
            "quiz.html", student_name=user["username"], questions=questions
        )

    @app.post("/quiz/responder")
    @login_required("aluno")
    def submit_quiz():
        user = current_user()
        questions = repository.get_questions(app.config["DATABASE"])
        answers = {}
        for question in questions:
            value = request.form.get("question_{}".format(question["id"]), "")
            try:
                answers[question["id"]] = int(value)
            except (TypeError, ValueError):
                return render_template(
                    "quiz.html",
                    student_name=user["username"],
                    questions=questions,
                    error="Responda todas as perguntas antes de enviar.",
                ), 400

        try:
            submission_id = repository.save_submission(
                app.config["DATABASE"], user["username"], answers
            )
        except ValueError:
            return render_template(
                "quiz.html",
                student_name=user["username"],
                questions=questions,
                error="Uma ou mais alternativas são inválidas. Confira suas respostas.",
            ), 400

        with auth_db() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO submission_owners (submission_id, user_id) VALUES (?, ?)",
                (submission_id, user["id"]),
            )
        return redirect(url_for("result", submission_id=submission_id))

    @app.get("/resultado/<int:submission_id>")
    @login_required()
    def result(submission_id):
        submission = repository.get_submission(app.config["DATABASE"], submission_id)
        if submission is None:
            abort(404)

        user = current_user()
        if user["role"] == "aluno":
            with auth_db() as conn:
                owner = conn.execute(
                    "SELECT user_id FROM submission_owners WHERE submission_id = ?",
                    (submission_id,),
                ).fetchone()
            if owner is None or owner["user_id"] != user["id"]:
                abort(403)

        return render_template(
            "result.html",
            submission=submission,
            result_gif=result_gif_for_score(submission["score"]),
        )

    @app.get("/professor")
    @login_required("professor")
    def teacher_dashboard():
        dashboard = repository.get_dashboard(app.config["DATABASE"])
        return render_template("professor.html", dashboard=dashboard)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
