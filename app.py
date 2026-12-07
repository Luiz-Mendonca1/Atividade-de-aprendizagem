import os
import sqlite3
import hmac
from contextlib import contextmanager
from functools import wraps
from pathlib import Path
import csv
import io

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
    Response,
)
from werkzeug.security import check_password_hash, generate_password_hash

import database
import repository


RESULT_GIFS = {"verygood.gif", "67.gif", "mid.gif", "bad.gif", "verybad.gif"}


# ==========================================================
# COMEÇO DA ALTERAÇÃO 1
# Define as matérias e dificuldades do quiz personalizado.
# ==========================================================

SUBJECTS = [
    "Matemática",
    "Geografia",
    "Português",
    "Ciências",
    "História",
]

DIFFICULTIES = [
    "Fácil",
    "Médio",
    "Difícil",
]

# FIM DA ALTERAÇÃO 1
# ==========================================================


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
        SECRET_KEY=os.environ.get(
            "QUIZ_SECRET_KEY", "change-this-development-key"
        ),
        DATABASE=os.environ.get(
            "QUIZ_DATABASE", str(Path(app.instance_path) / "quiz.sqlite3")
        ),
        TEACHER_REGISTRATION_KEY=os.environ.get(
            "QUIZ_TEACHER_REGISTRATION_KEY", "0000"
        ),
    )

    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    database.init_db(app.config["DATABASE"])


    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 2
    # Garante que as conexões de autenticação sejam fechadas.
    # ==========================================================

    @contextmanager
    def auth_db():
        connection = sqlite3.connect(app.config["DATABASE"])
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        try:
            with connection:
                yield connection
        finally:
            connection.close()

    # FIM DA ALTERAÇÃO 2
    # ==========================================================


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
                "SELECT id, username, role FROM users WHERE id = ?",
                (user_id,),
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


    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 3
    # Após o login, o aluno será direcionado à escolha do quiz.
    # ==========================================================

    @app.get("/")
    def index():
        user = current_user()

        if user:
            destination = (
                "teacher_dashboard"
                if user["role"] == "professor"
                else "quiz_options"
            )

            return redirect(url_for(destination))

        return redirect(url_for("login"))

    # FIM DA ALTERAÇÃO 3
    # ==========================================================


    @app.route("/login", methods=["GET", "POST"])
    def login():
        user = current_user()

        if user:
            destination = (
                "teacher_dashboard"
                if user["role"] == "professor"
                else "quiz_options"
            )

            return redirect(url_for(destination))

        error = None

        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")

            with auth_db() as conn:
                user = conn.execute(
                    """
                    SELECT id, username, password_hash, role
                    FROM users
                    WHERE username = ?
                    """,
                    (username,),
                ).fetchone()

            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]

                destination = (
                    "teacher_dashboard"
                    if user["role"] == "professor"
                    else "quiz_options"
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
                            """
                            INSERT INTO users
                                (username, password_hash, role)
                            VALUES (?, ?, ?)
                            """,
                            (
                                username,
                                generate_password_hash(password),
                                role,
                            ),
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

        return send_from_directory(
            Path(__file__).with_name("gifs"), filename
        )


    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 4
    # Cria a tela de escolha entre tradicional e personalizado.
    # ==========================================================

    @app.get("/escolher-quiz")
    @login_required("aluno")
    def quiz_options():
        user = current_user()

        return render_template(
            "quiz_options.html",
            student_name=user["username"],
        )

    # FIM DA ALTERAÇÃO 4
    # ==========================================================


    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 5
    # Mantém o quiz tradicional e sua rota de respostas.
    # ==========================================================

    @app.get("/quiz")
    @login_required("aluno")
    def quiz():
        user = current_user()
        questions = repository.get_questions(app.config["DATABASE"])

        return render_template(
            "quiz.html",
            student_name=user["username"],
            questions=questions,
            submit_endpoint="submit_quiz",
            quiz_type="tradicional",
            subject=None,
            difficulty=None,
        )


    @app.post("/quiz/responder")
    @login_required("aluno")
    def submit_quiz():
        user = current_user()
        questions = repository.get_questions(app.config["DATABASE"])
        answers = {}

        for question in questions:
            value = request.form.get(
                "question_{}".format(question["id"]), ""
            )

            try:
                answers[question["id"]] = int(value)

            except (TypeError, ValueError):
                return render_template(
                    "quiz.html",
                    student_name=user["username"],
                    questions=questions,
                    submit_endpoint="submit_quiz",
                    quiz_type="tradicional",
                    subject=None,
                    difficulty=None,
                    error="Responda todas as perguntas antes de enviar.",
                ), 400

        try:
            submission_id = repository.save_submission(
                app.config["DATABASE"],
                user["username"],
                answers,
                quiz_type="tradicional",
            )

        except ValueError:
            return render_template(
                "quiz.html",
                student_name=user["username"],
                questions=questions,
                submit_endpoint="submit_quiz",
                quiz_type="tradicional",
                subject=None,
                difficulty=None,
                error="Uma ou mais alternativas são inválidas. Confira suas respostas.",
            ), 400

        with auth_db() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO submission_owners
                    (submission_id, user_id)
                VALUES (?, ?)
                """,
                (submission_id, user["id"]),
            )

        return redirect(url_for("result", submission_id=submission_id))

    # FIM DA ALTERAÇÃO 5
    # ==========================================================


    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 6
    # Recebe a matéria e a dificuldade escolhidas pelo aluno.
    # ==========================================================

    @app.route("/quiz/personalizado", methods=["GET", "POST"])
    @login_required("aluno")
    def personalized_quiz():
        user = current_user()

        if request.method == "GET":
            # Limpa uma seleção anterior ao iniciar uma nova tentativa.
            session.pop("personalized_quiz", None)

            return render_template(
                "personalized_setup.html",
                subjects=SUBJECTS,
                difficulties=DIFFICULTIES,
                error=None,
            )

        subject = request.form.get("subject", "").strip()
        difficulty = request.form.get("difficulty", "").strip()

        if subject not in SUBJECTS or difficulty not in DIFFICULTIES:
            return render_template(
                "personalized_setup.html",
                subjects=SUBJECTS,
                difficulties=DIFFICULTIES,
                error="Selecione uma matéria e uma dificuldade válidas.",
            ), 400

        try:
            questions = repository.get_personalized_questions(
                app.config["DATABASE"],
                subject,
                difficulty,
                limit=10,
            )

        except ValueError as error:
            return render_template(
                "personalized_setup.html",
                subjects=SUBJECTS,
                difficulties=DIFFICULTIES,
                error=str(error),
            ), 400

        session["personalized_quiz"] = {
            "question_ids": [question["id"] for question in questions],
            "subject": subject,
            "difficulty": difficulty,
        }

        return render_template(
            "quiz.html",
            student_name=user["username"],
            questions=questions,
            submit_endpoint="submit_personalized_quiz",
            quiz_type="personalizado",
            subject=subject,
            difficulty=difficulty,
        )

    # FIM DA ALTERAÇÃO 6
    # ==========================================================


    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 7
    # Corrige e registra as respostas do quiz personalizado.
    # ==========================================================

    @app.post("/quiz/personalizado/responder")
    @login_required("aluno")
    def submit_personalized_quiz():
        user = current_user()
        selected_quiz = session.get("personalized_quiz")

        if not selected_quiz:
            return redirect(url_for("personalized_quiz"))

        question_ids = selected_quiz["question_ids"]
        subject = selected_quiz["subject"]
        difficulty = selected_quiz["difficulty"]

        answers = {}

        for question_id in question_ids:
            value = request.form.get(
                "question_{}".format(question_id), ""
            )

            try:
                answers[question_id] = int(value)

            except (TypeError, ValueError):
                flash(
                    "Responda todas as perguntas. Inicie novamente o quiz.",
                    "error",
                )
                return redirect(url_for("personalized_quiz"))

        try:
            submission_id = repository.save_submission(
                app.config["DATABASE"],
                user["username"],
                answers,
                question_ids=question_ids,
                quiz_type="personalizado",
                subject=subject,
                difficulty=difficulty,
            )

        except ValueError as error:
            flash(str(error), "error")
            return redirect(url_for("personalized_quiz"))

        with auth_db() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO submission_owners
                    (submission_id, user_id)
                VALUES (?, ?)
                """,
                (submission_id, user["id"]),
            )

        session.pop("personalized_quiz", None)

        return redirect(url_for("result", submission_id=submission_id))

    # FIM DA ALTERAÇÃO 7
    # ==========================================================


    @app.get("/resultado/<int:submission_id>")
    @login_required()
    def result(submission_id):
        submission = repository.get_submission(
            app.config["DATABASE"], submission_id
        )

        if submission is None:
            abort(404)

        user = current_user()

        if user["role"] == "aluno":
            with auth_db() as conn:
                owner = conn.execute(
                    """
                    SELECT user_id
                    FROM submission_owners
                    WHERE submission_id = ?
                    """,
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

        return render_template(
            "professor.html",
            dashboard=dashboard,
        )


    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 8
    # Permite que apenas professores apaguem todas as tentativas.
    # ==========================================================

    @app.post("/professor/apagar-tentativas")
    @login_required("professor")
    def clear_submissions():
        if request.form.get("confirmacao") != "EXCLUIR":
            flash("Confirmação incorreta. Nenhum registro foi apagado.", "error")
            return redirect(url_for("teacher_dashboard"))

        repository.clear_submissions(app.config["DATABASE"])
        flash("Todos os registros de testes realizados foram apagados.")
        return redirect(url_for("teacher_dashboard"))

    # FIM DA ALTERAÇÃO 8
    # ==========================================================


    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 9
    # Gera e disponibiliza o resultado do quiz como arquivo TXT.
    # ==========================================================

    @app.get("/resultado/<int:submission_id>/download")
    @login_required()
    def download_result(submission_id):
        submission = repository.get_submission(
            app.config["DATABASE"], submission_id
        )

        if submission is None:
            abort(404)

        user = current_user()

        if user["role"] == "aluno":
            with auth_db() as conn:
                owner = conn.execute(
                    """
                    SELECT user_id
                    FROM submission_owners
                    WHERE submission_id = ?
                    """,
                    (submission_id,),
                ).fetchone()

            if owner is None or owner["user_id"] != user["id"]:
                abort(403)

        lines = [
            "RESULTADO DO QUIZ",
            "=" * 30,
            f"Aluno: {submission['student_name']}",
            f"Tipo: {submission['quiz_type']}",
        ]

        if submission["subject"]:
            lines.append(f"Matéria: {submission['subject']}")
        if submission["difficulty"]:
            lines.append(f"Dificuldade: {submission['difficulty']}")

        lines.extend([
            f"Acertos: {submission['score']} de {submission['total']}",
            f"Desempenho: {submission['percentage']}%",
            f"Data: {submission['submitted_at']} (Brasília, UTC-3)",
            "",
            "RESPOSTAS",
            "=" * 30,
        ])

        for index, answer in enumerate(submission["answers"], start=1):
            lines.append(f"{index}. {answer['prompt']}")
            if answer["is_correct"]:
                lines.append(f"Resposta: {answer['selected_text']} — correta!")
            else:
                lines.append(f"Sua resposta: {answer['selected_text']}")
                lines.append(f"Resposta correta: {answer['correct_text']}")
            lines.append("")

        content = "\n".join(lines)
        safe_name = "".join(
            character if character.isalnum() or character in "-_ " else "_"
            for character in submission["student_name"]
        ).strip().replace(" ", "_")
        filename = f"resultado_quiz_{safe_name or 'aluno'}_{submission_id}.txt"

        return Response(
            content,
            mimetype="text/plain; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    # FIM DA ALTERAÇÃO 9
    # ==========================================================


    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 10
    # Gera e disponibiliza o resultado do quiz como arquivo CSV.
    # ==========================================================

    @app.get("/resultado/<int:submission_id>/download-csv")
    @login_required()
    def download_result_csv(submission_id):
        submission = repository.get_submission(
            app.config["DATABASE"], submission_id
        )

        if submission is None:
            abort(404)

        user = current_user()

        if user["role"] == "aluno":
            with auth_db() as conn:
                owner = conn.execute(
                    """
                    SELECT user_id
                    FROM submission_owners
                    WHERE submission_id = ?
                    """,
                    (submission_id,),
                ).fetchone()

            if owner is None or owner["user_id"] != user["id"]:
                abort(403)

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL, delimiter=";")

        # Cabeçalho
        writer.writerow(["RESULTADO DO QUIZ"])
        writer.writerow([""])
        writer.writerow(["Aluno", submission["student_name"]])
        writer.writerow(["Tipo", submission["quiz_type"]])
        if submission["subject"]:
            writer.writerow(["Matéria", submission["subject"]])
        if submission["difficulty"]:
            writer.writerow(["Dificuldade", submission["difficulty"]])
        writer.writerow(["Acertos", f"{submission['score']} de {submission['total']}"])
        writer.writerow(["Desempenho", f"{submission['percentage']}%"])
        writer.writerow(["Data (Brasília, UTC-3)", submission["submitted_at"]])
        writer.writerow([""])
        writer.writerow(["RESPOSTAS"])

        # Respostas
        for index, answer in enumerate(submission["answers"], start=1):
            writer.writerow([f"{index}. {answer['prompt']}"])
            if answer["is_correct"]:
                writer.writerow([f"Resposta: {answer['selected_text']} — correta!"])
            else:
                writer.writerow([f"Sua resposta: {answer['selected_text']}"])
                writer.writerow([f"Resposta correta: {answer['correct_text']}"])
            writer.writerow([""])

        content = output.getvalue()
        output.close()
        safe_name = "".join(
            character if character.isalnum() or character in "-_ " else "_"
            for character in submission["student_name"]
        ).strip().replace(" ", "_")
        filename = f"resultado_quiz_{safe_name or 'aluno'}_{submission_id}.csv"

        return Response(
            content,
            mimetype="text/csv; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    # FIM DA ALTERAÇÃO 10
    # ==========================================================


    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 11
    # Permite que professores exportem todos os resultados em uma planilha.
    # ==========================================================

    @app.get("/professor/exportar-resultados")
    @login_required("professor")
    def export_all_results():
        dashboard = repository.get_dashboard(app.config["DATABASE"])

        output = io.StringIO()
        output.write("\ufeff")
        writer = csv.writer(output, delimiter=";", lineterminator="\r\n")
        writer.writerow([
            "Aluno",
            "Tipo de quiz",
            "Matéria",
            "Dificuldade",
            "Acertos",
            "Total",
            "Desempenho (%)",
            "Data e hora (Brasília, UTC-3)",
        ])

        for submission in dashboard["submissions"]:
            writer.writerow([
                submission["student_name"],
                submission["quiz_type"],
                submission["subject"] or "",
                submission["difficulty"] or "",
                submission["score"],
                submission["total"],
                submission["percentage"],
                submission["submitted_at"],
            ])

        return Response(
            output.getvalue(),
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": "attachment; filename=resultados_quiz.csv"
            },
        )

    # FIM DA ALTERAÇÃO 11
    # ==========================================================


    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 12
    # Adiciona o easter egg protegido do painel que redireciona para uma página contendo somente o QR code.
    # ==========================================================

    @app.route("/professor/easter-egg")
    @login_required("professor")
    def professor_easter_egg():
        return render_template("easter_egg.html")

    @app.get("/professor/easter-egg/qr.png")
    @login_required("professor")
    def professor_easter_egg_qr():
        import qrcode

        meme_url = "https://imgur.com/a/homi-deixe-isso-pra-l-fQv4U7K"
        qr = qrcode.QRCode(version=None, box_size=10, border=4)
        qr.add_data(meme_url)
        qr.make(fit=True)

        image = qr.make_image(fill_color="black", back_color="white")
        output = io.BytesIO()
        image.save(output, format="PNG")
        output.seek(0)

        return Response(output.getvalue(), mimetype="image/png")

    # FIM DA ALTERAÇÃO 12
    # ==========================================================


    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
