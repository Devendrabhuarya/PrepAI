import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any

from app.config import get_settings


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connection():
    settings = get_settings()
    settings.prepare_directories()
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS materials (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                topic TEXT NOT NULL,
                chunk_count INTEGER NOT NULL DEFAULT 0,
                stored_filename TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active'
            );
            CREATE TABLE IF NOT EXISTS questions (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                topic TEXT NOT NULL,
                question TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                rubric_json TEXT NOT NULL,
                ideal_answer TEXT NOT NULL,
                sources_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(session_id) REFERENCES sessions(id)
            );
            CREATE TABLE IF NOT EXISTS attempts (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                question_id TEXT NOT NULL,
                answer TEXT NOT NULL,
                score INTEGER NOT NULL,
                strengths_json TEXT NOT NULL,
                missing_json TEXT NOT NULL,
                feedback TEXT NOT NULL,
                ideal_answer TEXT NOT NULL,
                citations_json TEXT NOT NULL,
                next_action TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(session_id) REFERENCES sessions(id),
                FOREIGN KEY(question_id) REFERENCES questions(id)
            );
            CREATE TABLE IF NOT EXISTS mastery (
                topic TEXT PRIMARY KEY,
                mastery REAL NOT NULL DEFAULT 0.5,
                attempts INTEGER NOT NULL DEFAULT 0,
                recent_scores_json TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_questions_session ON questions(session_id);
            CREATE INDEX IF NOT EXISTS idx_attempts_session ON attempts(session_id);
            CREATE INDEX IF NOT EXISTS idx_attempts_question ON attempts(question_id);
            """
        )
        columns = {row[1] for row in conn.execute("PRAGMA table_info(materials)").fetchall()}
        if "stored_filename" not in columns:
            conn.execute("ALTER TABLE materials ADD COLUMN stored_filename TEXT")


def create_material(material_id: str, name: str, topic: str, chunk_count: int, stored_filename: str | None = None) -> dict[str, Any]:
    created_at = utc_now()
    with connection() as conn:
        conn.execute(
            "INSERT INTO materials(id,name,topic,chunk_count,stored_filename,created_at) VALUES(?,?,?,?,?,?)",
            (material_id, name, topic, chunk_count, stored_filename, created_at),
        )
    return {"id": material_id, "name": name, "topic": topic, "chunk_count": chunk_count, "stored_filename": stored_filename, "created_at": created_at}


def list_materials() -> list[dict[str, Any]]:
    with connection() as conn:
        rows = conn.execute("SELECT * FROM materials ORDER BY created_at DESC").fetchall()
    return [dict(row) for row in rows]


def delete_material_record(material_id: str) -> bool:
    with connection() as conn:
        cursor = conn.execute("DELETE FROM materials WHERE id = ?", (material_id,))
    return cursor.rowcount > 0


def create_session(topic: str, difficulty: str) -> dict[str, Any]:
    item = {"id": str(uuid.uuid4()), "topic": topic, "difficulty": difficulty, "created_at": utc_now(), "status": "active"}
    with connection() as conn:
        conn.execute(
            "INSERT INTO sessions(id,topic,difficulty,created_at,status) VALUES(?,?,?,?,?)",
            (item["id"], topic, difficulty, item["created_at"], item["status"]),
        )
    return item


def get_session(session_id: str) -> dict[str, Any] | None:
    with connection() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    return dict(row) if row else None


def save_question(session_id: str, topic: str, question: str, difficulty: str, rubric: dict, ideal_answer: str, sources: list[dict]) -> dict[str, Any]:
    item = {
        "id": str(uuid.uuid4()), "session_id": session_id, "topic": topic, "question": question,
        "difficulty": difficulty, "rubric": rubric, "ideal_answer": ideal_answer, "sources": sources, "created_at": utc_now()
    }
    with connection() as conn:
        conn.execute(
            "INSERT INTO questions(id,session_id,topic,question,difficulty,rubric_json,ideal_answer,sources_json,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (item["id"], session_id, topic, question, difficulty, json.dumps(rubric), ideal_answer, json.dumps(sources), item["created_at"]),
        )
    return item


def get_question(question_id: str) -> dict[str, Any] | None:
    with connection() as conn:
        row = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
    if not row:
        return None
    result = dict(row)
    result["rubric"] = json.loads(result.pop("rubric_json"))
    result["sources"] = json.loads(result.pop("sources_json"))
    return result


def save_attempt(session_id: str, question_id: str, answer: str, evaluation: dict[str, Any]) -> dict[str, Any]:
    attempt_id = str(uuid.uuid4())
    created_at = utc_now()
    with connection() as conn:
        conn.execute(
            """INSERT INTO attempts(id,session_id,question_id,answer,score,strengths_json,missing_json,feedback,ideal_answer,citations_json,next_action,created_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                attempt_id, session_id, question_id, answer, int(evaluation["score"]), json.dumps(evaluation.get("strengths", [])),
                json.dumps(evaluation.get("missing_concepts", [])), evaluation.get("feedback", ""), evaluation.get("ideal_answer", ""),
                json.dumps(evaluation.get("citations", [])), evaluation.get("next_action", "similar_difficulty"), created_at,
            ),
        )
    return {"id": attempt_id, "created_at": created_at}


def update_mastery(topic: str, score: int) -> float:
    normalized = max(0.0, min(1.0, score / 10.0))
    with connection() as conn:
        row = conn.execute("SELECT * FROM mastery WHERE topic = ?", (topic,)).fetchone()
        if row:
            previous = float(row["mastery"])
            attempts = int(row["attempts"]) + 1
            scores = json.loads(row["recent_scores_json"])
        else:
            previous, attempts, scores = 0.5, 0, []
            attempts += 1
        # Exponential moving average gives recent answers more influence without discarding history.
        mastery = max(0.0, min(1.0, 0.65 * previous + 0.35 * normalized))
        scores = (scores + [int(score)])[-10:]
        conn.execute(
            """INSERT INTO mastery(topic,mastery,attempts,recent_scores_json,updated_at) VALUES(?,?,?,?,?)
            ON CONFLICT(topic) DO UPDATE SET mastery=excluded.mastery, attempts=excluded.attempts,
            recent_scores_json=excluded.recent_scores_json, updated_at=excluded.updated_at""",
            (topic, mastery, attempts, json.dumps(scores), utc_now()),
        )
    return mastery


def get_mastery(topic: str) -> dict[str, Any]:
    with connection() as conn:
        row = conn.execute("SELECT * FROM mastery WHERE topic = ?", (topic,)).fetchone()
    if row:
        return {"topic": topic, "mastery": float(row["mastery"]), "attempts": int(row["attempts"]), "recent_scores": json.loads(row["recent_scores_json"])}
    return {"topic": topic, "mastery": 0.5, "attempts": 0, "recent_scores": []}


def progress_summary() -> dict[str, Any]:
    with connection() as conn:
        totals = conn.execute("SELECT COUNT(*) AS n, COALESCE(AVG(score),0) AS avg FROM attempts").fetchone()
        rows = conn.execute("SELECT * FROM mastery ORDER BY mastery ASC").fetchall()
    topics = [
        {"topic": row["topic"], "mastery": float(row["mastery"]), "attempts": int(row["attempts"]), "recent_scores": json.loads(row["recent_scores_json"])}
        for row in rows
    ]
    return {"total_attempts": int(totals["n"]), "average_score": round(float(totals["avg"]), 2), "topics": topics}


def session_history(session_id: str) -> list[dict[str, Any]]:
    with connection() as conn:
        rows = conn.execute(
            """SELECT q.id AS question_id, q.question, q.difficulty, a.answer, a.score, a.feedback, a.created_at
               FROM attempts a JOIN questions q ON q.id=a.question_id WHERE a.session_id=? ORDER BY a.created_at ASC""",
            (session_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def last_score_for_topic(topic: str) -> int | None:
    with connection() as conn:
        row = conn.execute(
            "SELECT a.score FROM attempts a JOIN questions q ON a.question_id=q.id WHERE q.topic=? ORDER BY a.created_at DESC LIMIT 1",
            (topic,),
        ).fetchone()
    return int(row["score"]) if row else None


def update_session_difficulty(session_id: str, difficulty: str) -> None:
    with connection() as conn:
        conn.execute("UPDATE sessions SET difficulty=? WHERE id=?", (difficulty, session_id))
