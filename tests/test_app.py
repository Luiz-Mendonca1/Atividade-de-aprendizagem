import tempfile
import unittest
import gc
from pathlib import Path

from app import create_app, result_gif_for_score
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
        self._register_and_login("Ana", "senha123", "aluno")

    def tearDown(self):
        gc.collect()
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
        response = self.client.post(
            "/quiz/responder",
            data={
                "question_{}".format(question_id): choice_id
                for question_id, choice_id in answers.items()
            },
        )

        self.assertEqual(response.status_code, 302)
        result_response = self.client.get(response.headers["Location"])
        self.assertIn(b"10 de 10 acertos", result_response.data)
        self.assertIn(b"/gifs/verygood.gif", result_response.data)
        gif_response = self.client.get("/gifs/verygood.gif")
        self.assertEqual(gif_response.status_code, 200)
        self.assertEqual(gif_response.mimetype, "image/gif")
        gif_response.close()
        self._register_and_login("Professor", "senha123", "professor")
        dashboard = self.client.get("/professor")
        self.assertIn(b"Ana", dashboard.data)
        self.assertIn(b"100%", dashboard.data)

    def test_result_gif_matches_score_ranges(self):
        expected_gifs = {
            10: "verygood.gif",
            9: "verygood.gif",
            8: "verygood.gif",
            7: "67.gif",
            6: "67.gif",
            5: "mid.gif",
            4: "bad.gif",
            3: "verybad.gif",
            0: "verybad.gif",
        }

        for score, expected_gif in expected_gifs.items():
            with self.subTest(score=score):
                self.assertEqual(result_gif_for_score(score), expected_gif)

    def test_quiz_requires_every_answer(self):
        response = self.client.post("/quiz/responder", data={})

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Responda todas as perguntas", response.data)

    def test_quiz_has_ten_questions(self):
        response = self.client.get("/quiz")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(repository.get_questions(self.database_path)), 10)
        self.assertEqual(response.data.count(b'data-question'), 10)

    def test_login_has_brand_and_custom_input_errors(self):
        self.client.post("/logout")
        response = self.client.get("/login")

        self.assertIn(b"<title>Entrar | QuizEscola</title>", response.data)
        self.assertIn(b'<div class="brand-mark" aria-hidden="true">QuizEscola</div>', response.data)
        self.assertIn(b'<p class="eyebrow">PLATAFORMA DE APRENDIZAGEM</p>', response.data)
        self.assertIn(b'id="username-error" role="alert" hidden', response.data)
        self.assertIn(b'id="password-error" role="alert" hidden', response.data)

    def test_invalid_choice_is_rejected(self):
        questions = repository.get_questions(self.database_path)
        answers = {
            question["id"]: question["choices"][0]["id"] for question in questions
        }
        answers[questions[0]["id"]] = 99999

        with self.assertRaises(ValueError):
            repository.save_submission(self.database_path, "Ana", answers)




    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 1
    # Testa o funcionamento completo do quiz personalizado.
    # ==========================================================

    def test_personalized_quiz_records_score_and_selection(self):
        response = self.client.post(
            "/quiz/personalizado",
            data={
                "subject": "Matemática",
                "difficulty": "Fácil",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.count(b"data-question"), 10)

        # Recupera os IDs das perguntas selecionadas na sessão.
        with self.client.session_transaction() as session_data:
            quiz_data = session_data["personalized_quiz"]

        question_ids = quiz_data["question_ids"]

        # Busca as alternativas corretas no banco de teste.
        from database import connect

        answers = {}

        with connect(self.database_path) as connection:
            for question_id in question_ids:
                choice = connection.execute(
                    """
                    SELECT id FROM choices
                    WHERE question_id = ? AND is_correct = 1
                    """,
                    (question_id,),
                ).fetchone()

                answers[question_id] = choice["id"]

        # Envia as dez respostas corretas.
        submission_response = self.client.post(
            "/quiz/personalizado/responder",
            data={
                "question_{}".format(question_id): choice_id
                for question_id, choice_id in answers.items()
            },
        )

        self.assertEqual(submission_response.status_code, 302)

        result_response = self.client.get(
            submission_response.headers["Location"]
        )

        self.assertIn(b"10 de 10 acertos", result_response.data)

        # Confere se a tentativa foi registrada corretamente.
        submission_id = int(
            submission_response.headers["Location"].rsplit("/", 1)[1]
        )

        submission = repository.get_submission(
            self.database_path, submission_id
        )

        self.assertEqual(submission["quiz_type"], "personalizado")
        self.assertEqual(submission["subject"], "Matemática")
        self.assertEqual(submission["difficulty"], "Fácil")
        self.assertEqual(submission["score"], 10)
        self.assertEqual(submission["total"], 10)

    # FIM DA ALTERAÇÃO 1
    # ==========================================================



    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 2
    # Testa se o sistema rejeita matérias inválidas.
    # ==========================================================

    def test_personalized_quiz_rejects_invalid_subject(self):
        response = self.client.post(
            "/quiz/personalizado",
            data={
                "subject": "Física",
                "difficulty": "Fácil",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(
            "Selecione uma matéria".encode(),
            response.data,
        )

    # FIM DA ALTERAÇÃO 2
    # ==========================================================


    # ==========================================================
    # COMEÇO DA ALTERAÇÃO 3
    # Testa se o sistema exige todas as respostas.
    # ==========================================================

    def test_personalized_quiz_requires_every_answer(self):
        self.client.post(
            "/quiz/personalizado",
            data={
                "subject": "Matemática",
                "difficulty": "Fácil",
            },
        )

        response = self.client.post(
            "/quiz/personalizado/responder",
            data={},
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn(
            "/quiz/personalizado",
            response.headers["Location"],
        )

    # FIM DA ALTERAÇÃO 3
    # ==========================================================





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

    def _register_and_login(self, username, password, role):
        self.client.post("/logout")
        data = {
            "username": username,
            "password": password,
            "confirm_password": password,
            "role": role,
        }
        if role == "professor":
            data["teacher_key"] = "0000"
        self.client.post("/cadastro", data=data)
        self.client.post("/login", data={"username": username, "password": password})


if __name__ == "__main__":
    unittest.main()
