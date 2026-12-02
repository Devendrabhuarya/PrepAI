import logging
from pathlib import Path
from typing import Any
import uuid

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app import database
from app.adaptive import next_difficulty
from app.config import get_settings
from app.knowledge import get_vectorstore, ingest_upload
from app.llm import llm_enabled
from app.questions import generate_question
from app.schemas import (
    AnswerRequest,
    EvaluationResponse,
    MaterialInfo,
    ProgressResponse,
    QuestionResponse,
    SessionResponse,
    SourceReference,
    StartSessionRequest,
    TopicInfo,
)
from app.topics import TOPICS
from app.workflow import evaluation_graph

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("preppilot")
settings = get_settings()

app = FastAPI(
    title="PrepPilot AI API",
    description="Adaptive technical interview practice using RAG, LangChain, and LangGraph.",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    settings.prepare_directories()
    database.init_db()


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "app": settings.app_name, "llm_provider": "openai" if llm_enabled() else "mock"}


@app.get("/api/topics", response_model=list[TopicInfo])
def get_topics():
    return TOPICS


@app.get("/api/materials", response_model=list[MaterialInfo])
def get_materials():
    return database.list_materials()


@app.post("/api/materials/upload", response_model=MaterialInfo)
async def upload_material(file: UploadFile = File(...), topic: str = Form(...)):
    allowed_topics = {item["name"] for item in TOPICS}
    if topic not in allowed_topics:
        raise HTTPException(status_code=400, detail="Choose a supported topic.")
    filename = Path((file.filename or "study-material.txt").replace("\\", "/")).name
    if Path(filename).suffix.lower() not in {".pdf", ".txt", ".md", ".markdown"}:
        raise HTTPException(status_code=400, detail="Upload a PDF, TXT, or Markdown file.")
    max_bytes = settings.max_upload_mb * 1024 * 1024
    chunks: list[bytes] = []
    size = 0
    while True:
        part = await file.read(min(1024 * 1024, max_bytes + 1 - size))
        if not part:
            break
        chunks.append(part)
        size += len(part)
        if size > max_bytes:
            raise HTTPException(status_code=413, detail=f"Maximum file size is {settings.max_upload_mb} MB.")
    raw = b"".join(chunks)
    if not raw:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    stored_name = f"{uuid.uuid4().hex}_{filename}"
    (settings.upload_path / stored_name).write_bytes(raw)
    try:
        result = ingest_upload(filename, raw, topic, stored_name)
        logger.info("Indexed material %s with %s chunks", filename, result["chunk_count"])
        return result
    except ValueError as exc:
        (settings.upload_path / stored_name).unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        (settings.upload_path / stored_name).unlink(missing_ok=True)
        logger.exception("Material indexing failed")
        raise HTTPException(status_code=500, detail="Material indexing failed. Check the backend logs and embedding model setup.") from exc


def _question_payload(session_id: str, topic: str, difficulty: str) -> dict[str, Any]:
    try:
        generated, sources = generate_question(topic, difficulty)
    except Exception as exc:
        logger.exception("Question generation / retrieval failed")
        raise HTTPException(status_code=503, detail="Could not retrieve study material. Check the embedding model and backend logs.") from exc
    rubric = dict(generated.rubric)
    rubric["expected_concepts"] = generated.expected_concepts
    saved = database.save_question(
        session_id=session_id,
        topic=topic,
        question=generated.question,
        difficulty=difficulty,
        rubric=rubric,
        ideal_answer=generated.ideal_answer,
        sources=sources,
    )
    return {
        "id": saved["id"],
        "session_id": session_id,
        "topic": topic,
        "question": generated.question,
        "difficulty": difficulty,
        "sources": sources,
    }


@app.post("/api/sessions/start", response_model=QuestionResponse)
def start_session(request: StartSessionRequest):
    if request.topic not in {item["name"] for item in TOPICS}:
        raise HTTPException(status_code=400, detail="Choose a supported topic.")
    session = database.create_session(request.topic, request.difficulty)
    return _question_payload(session["id"], request.topic, request.difficulty)


@app.post("/api/sessions/{session_id}/next", response_model=QuestionResponse)
def next_question(session_id: str):
    session = database.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    mastery = database.get_mastery(session["topic"])
    last_score = database.last_score_for_topic(session["topic"])
    difficulty = next_difficulty(last_score, mastery["mastery"], session["difficulty"])
    database.update_session_difficulty(session_id, difficulty)
    return _question_payload(session_id, session["topic"], difficulty)


@app.post("/api/sessions/{session_id}/answer", response_model=EvaluationResponse)
def submit_answer(session_id: str, request: AnswerRequest):
    session = database.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    question = database.get_question(request.question_id)
    if not question or question["session_id"] != session_id:
        raise HTTPException(status_code=404, detail="Question not found in this session.")
    if not request.answer.strip():
        raise HTTPException(status_code=400, detail="Answer cannot be empty.")
    current_mastery = database.get_mastery(session["topic"])["mastery"]
    graph_state = {
        "topic": question["topic"],
        "question": question["question"],
        "answer": request.answer.strip(),
        "rubric": question["rubric"],
        "expected_concepts": question["rubric"].get("expected_concepts", []),
        "ideal_answer": question["ideal_answer"],
        "difficulty": question["difficulty"],
        "mastery": current_mastery,
    }
    try:
        outcome = evaluation_graph.invoke(graph_state)
    except Exception as exc:
        logger.exception("Answer evaluation workflow failed")
        raise HTTPException(status_code=502, detail="The evaluation workflow failed. Check the LLM configuration and backend logs.") from exc
    evaluation = dict(outcome["evaluation"])
    evaluation["citations"] = outcome.get("citations", [])
    evaluation["next_action"] = outcome.get("next_action", "similar_difficulty")
    saved = database.save_attempt(session_id, request.question_id, request.answer.strip(), evaluation)
    mastery = database.update_mastery(session["topic"], int(evaluation["score"]))
    return {
        "attempt_id": saved["id"],
        "question_id": request.question_id,
        "score": int(evaluation["score"]),
        "strengths": evaluation.get("strengths", []),
        "missing_concepts": evaluation.get("missing_concepts", []),
        "feedback": evaluation.get("feedback", ""),
        "ideal_answer": evaluation.get("ideal_answer", question["ideal_answer"]),
        "citations": outcome.get("citations", []),
        "next_action": outcome.get("next_action", "similar_difficulty"),
        "topic_mastery": round(mastery, 3),
    }


@app.get("/api/progress", response_model=ProgressResponse)
def get_progress():
    return database.progress_summary()


@app.get("/api/sessions/{session_id}", response_model=SessionResponse)
def get_session(session_id: str):
    session = database.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return {**session, "history": database.session_history(session_id)}


@app.delete("/api/materials/{material_id}")
def delete_material(material_id: str):
    items = database.list_materials()
    item = next((m for m in items if m["id"] == material_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Uploaded material not found.")
    try:
        store = get_vectorstore()
        store.delete(where={"material_id": material_id})
        database.delete_material_record(material_id)
        stored_filename = item.get("stored_filename")
        if stored_filename:
            (settings.upload_path / Path(stored_filename).name).unlink(missing_ok=True)
        return {"deleted": True, "id": material_id}
    except Exception as exc:
        logger.exception("Material deletion failed")
        raise HTTPException(status_code=500, detail="Could not delete the material from the index.") from exc
