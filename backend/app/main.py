from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.llm import OpenRouterClient
from app.query_engine import QueryEngine
from app.rag import IPLAuctionRAG
from app.schemas import ChatRequest, ChatResponse, RetrievedRecord

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

rag = IPLAuctionRAG()
llm_client = OpenRouterClient()


@app.on_event("startup")
def startup_event() -> None:
    logger.info("Starting %s", settings.app_name)
    rag.build_or_load_index(force_rebuild=False)
    logger.info("Startup indexing complete. records=%d", len(rag.records))


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": settings.app_name}


@app.post("/api/reindex")
def reindex() -> dict:
    logger.info("Manual reindex requested")
    rag.build_or_load_index(force_rebuild=True)
    logger.info("Manual reindex complete. records=%d", len(rag.records))
    return {"status": "ok", "message": "Index rebuilt successfully."}


@app.post("/api/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    logger.info("Chat request received. question=%r", question)

    # Deterministic query engine handles analytical and exact-intent questions.
    engine = QueryEngine(rag.records)
    structured = engine.try_answer(question)
    if structured is not None:
        logger.info("Answered by QueryEngine. records=%d", len(structured.records))
        records = [
            RetrievedRecord(
                player=item["player"],
                role=item["role"],
                amount=int(item["amount"]),
                team=item["team"],
                year=int(item["year"]),
                player_origin=item["player_origin"],
                score=round(max(0.1, 1.0 - idx * 0.03), 4),
            )
            for idx, item in enumerate(structured.records[:20])
        ]
        return ChatResponse(answer=structured.answer, retrieved_records=records)

    retrieved = rag.search(question, top_k=payload.top_k)
    if not retrieved:
        logger.warning("No retrieval hits for question=%r", question)
        return ChatResponse(
            answer="I do not have enough IPL auction context to answer this.",
            retrieved_records=[],
        )

    context_rows = [item.record for item in retrieved]

    try:
        answer = llm_client.generate_answer(question=question, context_rows=context_rows)
    except Exception as exc:  # noqa: BLE001
        logger.exception("LLM request failed for question=%r", question)
        raise HTTPException(status_code=502, detail=f"LLM request failed: {exc}") from exc

    logger.info("LLM answer generated. retrieved_records=%d", len(retrieved))

    records = [
        RetrievedRecord(
            player=item.record["player"],
            role=item.record["role"],
            amount=item.record["amount"],
            team=item.record["team"],
            year=item.record["year"],
            player_origin=item.record["player_origin"],
            score=round(item.score, 4),
        )
        for item in retrieved
    ]

    return ChatResponse(answer=answer, retrieved_records=records)
