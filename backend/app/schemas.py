from pydantic import BaseModel, Field


class TopicInfo(BaseModel):
    name: str
    description: str


class SourceReference(BaseModel):
    source: str
    page: int | None = None
    snippet: str = ""


class MaterialInfo(BaseModel):
    id: str
    name: str
    topic: str
    chunk_count: int
    created_at: str


class StartSessionRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=100)
    difficulty: str = Field(default="intermediate", pattern="^(beginner|intermediate|advanced)$")


class QuestionResponse(BaseModel):
    id: str
    session_id: str
    topic: str
    question: str
    difficulty: str
    sources: list[SourceReference] = []


class AnswerRequest(BaseModel):
    question_id: str
    answer: str = Field(min_length=1, max_length=12000)


class EvaluationResponse(BaseModel):
    attempt_id: str
    question_id: str
    score: int = Field(ge=0, le=10)
    strengths: list[str]
    missing_concepts: list[str]
    feedback: str
    ideal_answer: str
    citations: list[SourceReference]
    next_action: str
    topic_mastery: float


class TopicProgress(BaseModel):
    topic: str
    mastery: float
    attempts: int
    recent_scores: list[int] = []


class ProgressResponse(BaseModel):
    total_attempts: int
    average_score: float
    topics: list[TopicProgress]


class SessionHistoryItem(BaseModel):
    question_id: str
    question: str
    difficulty: str
    answer: str
    score: int
    feedback: str
    created_at: str


class SessionResponse(BaseModel):
    id: str
    topic: str
    difficulty: str
    created_at: str
    history: list[SessionHistoryItem] = []
