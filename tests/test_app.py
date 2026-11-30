import tempfile
import unittest
from pathlib import Path

from app import create_app
import repository


class QuizAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = str(Path(self.temp_dir.name) / "test.sqlite3")
        self.app = create_app(
            {"TESTING": True, "DATABASE": database_path, "SECRET_KEY": "test-key"}
        )
        self.client = self.app.test_client()
        self.database_path = database_path

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_complete_quiz_records_score_and_dashboard(self):
        questions = repository.get_questions(self.database_path)
        answers = {}
        for question in questions:
            correct_choice = next(
                choice
                for choice in question["choices"]
                if self._is_correct(question["id"], choice["id"])
            )
            answers[question["id"]] = correct_choice["id"]

        with self.client.session_transaction() as browser_session:
            browser_session["student_name"] = "Ana"
        response = self.client.post(
            "/quiz/responder",
            data={
                "question_{}".format(question_id): choice_id
                for question_id, choice_id in answers.items()
            },
        )

        self.assertEqual(response.status_code, 302)
        result_response = self.client.get(response.headers["Location"])
        self.assertIn(b"5 de 5 acertos", result_response.data)
        dashboard = self.client.get("/professor")
        self.assertIn(b"Ana", dashboard.data)
        self.assertIn(b"100%", dashboard.data)

    def test_quiz_requires_every_answer(self):
        with self.client.session_transaction() as browser_session:
            browser_session["student_name"] = "Ana"

        response = self.client.post("/quiz/responder", data={})

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Responda todas as perguntas", response.data)

    def test_invalid_choice_is_rejected(self):
        questions = repository.get_questions(self.database_path)
        answers = {
            question["id"]: question["choices"][0]["id"] for question in questions
        }
        answers[questions[0]["id"]] = 99999

        with self.assertRaises(ValueError):
            repository.save_submission(self.database_path, "Ana", answers)

    def _is_correct(self, question_id, choice_id):
        from database import connect

        with connect(self.database_path) as connection:
            row = connection.execute(
                """
                SELECT is_correct FROM choices
                WHERE question_id = ? AND id = ?
                """,
                (question_id, choice_id),
            ).fetchone()
        return bool(row["is_correct"])


if __name__ == "__main__":
    unittest.main()
