from datetime import datetime, timedelta

from database import connect
import random


def format_brasilia_datetime(value):
    """Converte o horário UTC salvo pelo SQLite para Brasília (UTC-3)."""
    if not value:
        return value

    try:
        utc_datetime = datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S")
        return (utc_datetime - timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return value


# ==========================================================
# COMEÇO DA ALTERAÇÃO 1
# Nova função para organizar perguntas e alternativas.
# ==========================================================

def _organize_questions(rows):
    questions = []

    for row in rows:
        if not questions or questions[-1]["id"] != row["question_id"]:
            questions.append(
                {
                    "id": row["question_id"],
                    "prompt": row["prompt"],
                    "choices": [],
                }
            )

        questions[-1]["choices"].append(
            {
                "id": row["choice_id"],
                "text": row["text"],
            }
        )

    return questions


def _shuffle_questions(questions):
    random.shuffle(questions)

    for question in questions:
        random.shuffle(question["choices"])

    return questions

# FIM DA ALTERAÇÃO 1
# ==========================================================


# ==========================================================
# COMEÇO DA ALTERAÇÃO 2
# Adaptação do quiz tradicional e criação do personalizado.
# ==========================================================

def get_questions(database_path):
    """Busca somente as perguntas do quiz tradicional."""

    with connect(database_path) as connection:
        rows = connection.execute(
            """
            SELECT q.id AS question_id, q.prompt,
                   c.id AS choice_id, c.text
            FROM questions AS q
            JOIN choices AS c ON c.question_id = q.id
            WHERE q.subject IS NULL
              AND q.difficulty IS NULL
            ORDER BY q.id, c.id
            """
        ).fetchall()

    questions = _organize_questions(rows)
    return _shuffle_questions(questions)


def get_personalized_questions(database_path, subject, difficulty, limit=10):
    """Busca perguntas aleatórias conforme matéria e dificuldade."""

    if limit <= 0:
        raise ValueError("O limite de perguntas deve ser positivo.")

    with connect(database_path) as connection:
        rows = connection.execute(
            """
            SELECT selected.question_id, selected.prompt,
                   c.id AS choice_id, c.text
            FROM (
                SELECT id AS question_id, prompt
                FROM questions
                WHERE subject = ? AND difficulty = ?
                ORDER BY RANDOM()
                LIMIT ?
            ) AS selected
            JOIN choices AS c ON c.question_id = selected.question_id
            ORDER BY selected.question_id, c.id
            """,
            (subject, difficulty, limit),
        ).fetchall()

    questions = _organize_questions(rows)

    if len(questions) < limit:
        raise ValueError(
            "Não existem perguntas suficientes para essa seleção."
        )

    return _shuffle_questions(questions)

# FIM DA ALTERAÇÃO 2
# ==========================================================


# ==========================================================
# COMEÇO DA ALTERAÇÃO 3
# Adaptação da gravação e correção das tentativas.
# Agora aceita quiz tradicional e personalizado.
# ==========================================================

def save_submission(
    database_path,
    student_name,
    answers,
    question_ids=None,
    quiz_type="tradicional",
    subject=None,
    difficulty=None,
):
    """
    Corrige e registra uma tentativa.

    Mantém compatibilidade com a chamada antiga do quiz tradicional.
    """

    if quiz_type not in ("tradicional", "personalizado"):
        raise ValueError("Tipo de quiz inválido.")

    if quiz_type == "personalizado":
        if not subject or not difficulty or question_ids is None:
            raise ValueError("Informe matéria, dificuldade e perguntas.")

    elif subject is not None or difficulty is not None:
        raise ValueError("O quiz tradicional não utiliza matéria ou dificuldade.")

    if question_ids is None:
        with connect(database_path) as connection:
            rows = connection.execute(
                """
                SELECT id
                FROM questions
                WHERE subject IS NULL
                  AND difficulty IS NULL
                """
            ).fetchall()

        selected_ids = {row["id"] for row in rows}

    else:
        try:
            selected_ids = {int(question_id) for question_id in question_ids}
        except (TypeError, ValueError):
            raise ValueError("Identificadores de perguntas inválidos.")

    if not selected_ids:
        raise ValueError("Nenhuma pergunta foi selecionada.")

    try:
        normalized_answers = {
            int(question_id): int(choice_id)
            for question_id, choice_id in answers.items()
        }
    except (TypeError, ValueError, AttributeError):
        raise ValueError("As respostas informadas são inválidas.")

    with connect(database_path) as connection:

        placeholders = ",".join("?" for _ in selected_ids)
        parameters = list(selected_ids)

        query = f"""
            SELECT q.id, c.id AS choice_id, c.is_correct
            FROM questions AS q
            JOIN choices AS c ON c.question_id = q.id
            WHERE q.id IN ({placeholders})
        """

        if quiz_type == "tradicional":
            query += """
                AND q.subject IS NULL
                AND q.difficulty IS NULL
            """
        else:
            query += """
                AND q.subject = ?
                AND q.difficulty = ?
            """
            parameters.extend([subject, difficulty])

        rows = connection.execute(query, parameters).fetchall()

        valid_choices = {}

        for row in rows:
            valid_choices.setdefault(row["id"], {})[
                row["choice_id"]
            ] = row["is_correct"]

        if set(valid_choices) != selected_ids:
            raise ValueError(
                "Uma ou mais perguntas não pertencem a essa seleção."
            )

        if set(normalized_answers) != selected_ids:
            raise ValueError(
                "Responda exatamente às perguntas apresentadas."
            )

        if any(
            choice_id not in valid_choices[question_id]
            for question_id, choice_id in normalized_answers.items()
        ):
            raise ValueError(
                "Uma alternativa selecionada não pertence à pergunta."
            )

        score = sum(
            valid_choices[question_id][choice_id]
            for question_id, choice_id in normalized_answers.items()
        )

        cursor = connection.execute(
            """
            INSERT INTO submissions
                (student_name, score, total, quiz_type, subject, difficulty)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                student_name,
                score,
                len(selected_ids),
                quiz_type,
                subject,
                difficulty,
            ),
        )

        submission_id = cursor.lastrowid

        connection.executemany(
            """
            INSERT INTO answers
                (submission_id, question_id, choice_id, is_correct)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    submission_id,
                    question_id,
                    choice_id,
                    valid_choices[question_id][choice_id],
                )
                for question_id, choice_id in normalized_answers.items()
            ],
        )

        return submission_id

# FIM DA ALTERAÇÃO 3
# ==========================================================


# ==========================================================
# COMEÇO DA ALTERAÇÃO 4
# Agora o resultado também identifica o tipo de quiz,
# a matéria e a dificuldade da tentativa.
# ==========================================================

def get_submission(database_path, submission_id):
    with connect(database_path) as connection:
        submission = connection.execute(
            """
            SELECT id, student_name, score, total, submitted_at,
                   quiz_type, subject, difficulty
            FROM submissions
            WHERE id = ?
            """,
            (submission_id,),
        ).fetchone()

        if submission is None:
            return None

        answers = connection.execute(
            """
            SELECT q.prompt,
                   selected.text AS selected_text,
                   a.is_correct,
                   correct.text AS correct_text
            FROM answers AS a
            JOIN questions AS q ON q.id = a.question_id
            JOIN choices AS selected ON selected.id = a.choice_id
            JOIN choices AS correct
              ON correct.question_id = q.id
             AND correct.is_correct = 1
            WHERE a.submission_id = ?
            ORDER BY q.id
            """,
            (submission_id,),
        ).fetchall()

    result = dict(submission)

    result["percentage"] = (
        round(result["score"] * 100 / result["total"])
        if result["total"]
        else 0
    )

    result["submitted_at"] = format_brasilia_datetime(result["submitted_at"])

    result["answers"] = [dict(answer) for answer in answers]

    return result

# FIM DA ALTERAÇÃO 4
# ==========================================================


# ==========================================================
# COMEÇO DA ALTERAÇÃO 5
# O painel do professor também recebe informações
# sobre o tipo de quiz, a matéria e a dificuldade.
# ==========================================================

def get_dashboard(database_path):
    with connect(database_path) as connection:
        summary = connection.execute(
            """
            SELECT COUNT(*) AS attempts,
                   COALESCE(
                       ROUND(
                           AVG(score * 100.0 / NULLIF(total, 0))
                       ),
                       0
                   ) AS average_percentage
            FROM submissions
            """
        ).fetchone()

        submissions = connection.execute(
            """
            SELECT id, student_name, score, total, submitted_at,
                   quiz_type, subject, difficulty,
                   ROUND(score * 100.0 / NULLIF(total, 0)) AS percentage
            FROM submissions
            ORDER BY submitted_at DESC, id DESC
            """
        ).fetchall()

    return {
        "attempts": summary["attempts"],
        "average_percentage": int(summary["average_percentage"]),
        "submissions": [
            {
                **dict(submission),
                "submitted_at": format_brasilia_datetime(submission["submitted_at"]),
                "percentage": int(submission["percentage"] or 0),
            }
            for submission in submissions
        ],
    }

# FIM DA ALTERAÇÃO 5
# ==========================================================


# ==========================================================
# COMEÇO DA ALTERAÇÃO 6
# Adicionada operação segura para apagar todas as tentativas
# e respostas relacionadas.
# ==========================================================

def clear_submissions(database_path):
    """Remove todas as tentativas realizadas e seus dados relacionados."""
    with connect(database_path) as connection:
        connection.execute("DELETE FROM submission_owners")
        connection.execute("DELETE FROM answers")
        connection.execute("DELETE FROM submissions")

# FIM DA ALTERAÇÃO 6
# ==========================================================
