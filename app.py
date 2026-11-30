import os
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, session, url_for

import database
import repository


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("QUIZ_SECRET_KEY", "change-this-development-key"),
        DATABASE=os.environ.get(
            "QUIZ_DATABASE", str(Path(app.instance_path) / "quiz.sqlite3")
        ),
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    database.init_db(app.config["DATABASE"])

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/quiz")
    def start_quiz():
        student_name = request.form.get("student_name", "").strip()
        if not student_name or len(student_name) > 80:
            return render_template(
                "index.html",
                error="Informe seu nome (até 80 caracteres) para começar.",
            ), 400

        session["student_name"] = student_name
        return redirect(url_for("quiz"))

    @app.get("/quiz")
    def quiz():
        student_name = session.get("student_name")
        if not student_name:
            return redirect(url_for("index"))
        questions = repository.get_questions(app.config["DATABASE"])
        return render_template("quiz.html", student_name=student_name, questions=questions)

    @app.post("/quiz/responder")
    def submit_quiz():
        student_name = session.get("student_name")
        if not student_name:
            return redirect(url_for("index"))

        questions = repository.get_questions(app.config["DATABASE"])
        answers = {}
        for question in questions:
            value = request.form.get("question_{}".format(question["id"]), "")
            try:
                answers[question["id"]] = int(value)
            except (TypeError, ValueError):
                return render_template(
                    "quiz.html",
                    student_name=student_name,
                    questions=questions,
                    error="Responda todas as perguntas antes de enviar.",
                ), 400

        try:
            submission_id = repository.save_submission(
                app.config["DATABASE"], student_name, answers
            )
        except ValueError:
            return render_template(
                "quiz.html",
                student_name=student_name,
                questions=questions,
                error="Uma ou mais alternativas são inválidas. Confira suas respostas.",
            ), 400

        session.pop("student_name", None)
        return redirect(url_for("result", submission_id=submission_id))

    @app.get("/resultado/<int:submission_id>")
    def result(submission_id):
        submission = repository.get_submission(app.config["DATABASE"], submission_id)
        if submission is None:
            abort(404)
        return render_template("result.html", submission=submission)

    @app.get("/professor")
    def teacher_dashboard():
        dashboard = repository.get_dashboard(app.config["DATABASE"])
        return render_template("professor.html", dashboard=dashboard)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
