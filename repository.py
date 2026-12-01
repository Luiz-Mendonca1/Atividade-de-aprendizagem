from database import connect
import random


def get_questions(database_path):
    with connect(database_path) as connection:
        rows = connection.execute(
            """
            SELECT q.id AS question_id, q.prompt, c.id AS choice_id, c.text
            FROM questions AS q
            JOIN choices AS c ON c.question_id = q.id
            ORDER BY q.id, c.id
            """
        ).fetchall()

    questions = []
    for row in rows:
        if not questions or questions[-1]["id"] != row["question_id"]:
            questions.append(
                {"id": row["question_id"], "prompt": row["prompt"], "choices": []}
            )
        questions[-1]["choices"].append({"id": row["choice_id"], "text": row["text"]})

    random.shuffle(questions)
    for question in questions:
        random.shuffle(question["choices"])
    return questions


def save_submission(database_path, student_name, answers):
    with connect(database_path) as connection:
        questions = connection.execute(
            """
            SELECT q.id, c.id AS choice_id, c.is_correct
            FROM questions AS q
            JOIN choices AS c ON c.question_id = q.id
            """
        ).fetchall()
        valid_choices = {}
        for row in questions:
            valid_choices.setdefault(row["id"], {})[row["choice_id"]] = row["is_correct"]

        question_ids = set(valid_choices)
        if set(answers) != question_ids:
            raise ValueError("Answers must include exactly one choice per question.")
        if any(
            choice_id not in valid_choices[question_id]
            for question_id, choice_id in answers.items()
        ):
            raise ValueError("A selected choice does not belong to its question.")

        score = sum(
            valid_choices[question_id][choice_id]
            for question_id, choice_id in answers.items()
        )
        cursor = connection.execute(
            """
            INSERT INTO submissions (student_name, score, total)
            VALUES (?, ?, ?)
            """,
            (student_name, score, len(question_ids)),
        )
        submission_id = cursor.lastrowid
        connection.executemany(
            """
            INSERT INTO answers (submission_id, question_id, choice_id, is_correct)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    submission_id,
                    question_id,
                    choice_id,
                    valid_choices[question_id][choice_id],
                )
                for question_id, choice_id in answers.items()
            ],
        )
        return submission_id


def get_submission(database_path, submission_id):
    with connect(database_path) as connection:
        submission = connection.execute(
            """
            SELECT id, student_name, score, total, submitted_at
            FROM submissions
            WHERE id = ?
            """,
            (submission_id,),
        ).fetchone()
        if submission is None:
            return None

        answers = connection.execute(
            """
            SELECT q.prompt, selected.text AS selected_text, a.is_correct,
                   correct.text AS correct_text
            FROM answers AS a
            JOIN questions AS q ON q.id = a.question_id
            JOIN choices AS selected ON selected.id = a.choice_id
            JOIN choices AS correct
              ON correct.question_id = q.id AND correct.is_correct = 1
            WHERE a.submission_id = ?
            ORDER BY q.id
            """,
            (submission_id,),
        ).fetchall()

    result = dict(submission)
    result["percentage"] = round(result["score"] * 100 / result["total"]) if result["total"] else 0
    result["answers"] = [dict(answer) for answer in answers]
    return result


def get_dashboard(database_path):
    with connect(database_path) as connection:
        summary = connection.execute(
            """
            SELECT COUNT(*) AS attempts,
                   COALESCE(ROUND(AVG(score * 100.0 / NULLIF(total, 0))), 0)
                       AS average_percentage
            FROM submissions
            """
        ).fetchone()
        submissions = connection.execute(
            """
            SELECT id, student_name, score, total, submitted_at,
                   ROUND(score * 100.0 / NULLIF(total, 0)) AS percentage
            FROM submissions
            ORDER BY submitted_at DESC, id DESC
            """
        ).fetchall()

    return {
        "attempts": summary["attempts"],
        "average_percentage": int(summary["average_percentage"]),
        "submissions": [
            {**dict(submission), "percentage": int(submission["percentage"] or 0)}
            for submission in submissions
        ],
    }
