from contextlib import contextmanager
import sqlite3
from pathlib import Path


@contextmanager
def connect(database_path):
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def init_db(database_path):
    Path(database_path).parent.mkdir(parents=True, exist_ok=True)
    schema_path = Path(__file__).with_name("schema.sql")

    with connect(database_path) as connection:
        connection.executescript(schema_path.read_text(encoding="utf-8"))
        question_count = connection.execute(
            "SELECT COUNT(*) FROM questions"
        ).fetchone()[0]
        if question_count == 0:
            _seed_questions(connection)


def _seed_questions(connection):
    questions = [
        (
            "Qual é o planeta conhecido como Planeta Vermelho?",
            ["Vênus", "Marte", "Júpiter", "Mercúrio"],
            1,
        ),
        (
            "Qual é o resultado de 7 × 8?",
            ["54", "56", "64", "48"],
            1,
        ),
        (
            "Qual destes animais é um mamífero?",
            ["Tubarão", "Sapo", "Golfinho", "Tartaruga"],
            2,
        ),
        (
            "Em qual estado físico a água normalmente se encontra a 100 °C, ao nível do mar?",
            ["Sólido", "Líquido", "Gasoso", "Plasma"],
            2,
        ),
        (
            "Qual é a principal estrela do nosso sistema solar?",
            ["Sirius", "Sol", "Lua", "Polaris"],
            1,
        ),
    ]

    for prompt, choices, correct_index in questions:
        cursor = connection.execute(
            "INSERT INTO questions (prompt) VALUES (?)", (prompt,)
        )
        question_id = cursor.lastrowid
        connection.executemany(
            """
            INSERT INTO choices (question_id, text, is_correct)
            VALUES (?, ?, ?)
            """,
            [
                (question_id, choice, int(index == correct_index))
                for index, choice in enumerate(choices)
            ],
        )
