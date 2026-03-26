from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    top_k: int | None = Field(default=None, ge=1, le=20)


class RetrievedRecord(BaseModel):
    player: str
    role: str
    amount: int
    team: str
    year: int
    player_origin: str
    score: float


class ChatResponse(BaseModel):
    answer: str
    retrieved_records: list[RetrievedRecord]
