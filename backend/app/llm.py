from __future__ import annotations

import logging

import requests

from app.config import settings

logger = logging.getLogger(__name__)


def format_crores(amount: int) -> str:
    crores = amount / 10_000_000
    text = f"{crores:.2f}".rstrip("0").rstrip(".")
    return f"{text} Crores"


class OpenRouterClient:
    def __init__(self) -> None:
        self.url = "https://openrouter.ai/api/v1/chat/completions"

    def generate_answer(self, question: str, context_rows: list[dict]) -> str:
        context_text = "\n".join(
            [
                (
                    f"- Player: {row['player']}, Role: {row['role']}, Team: {row['team']}, "
                    f"Year: {row['year']}, Amount: {format_crores(int(row['amount']))} (INR {row['amount']}), "
                    f"Origin: {row['player_origin']}"
                )
                for row in context_rows[: settings.max_context_rows]
            ]
        )

        system_prompt = (
            "You are an IPL auction analyst assistant. "
            "Answer only from the provided auction context. "
            "If the answer is not in context, clearly say you do not have that information. "
            "Be concise and factual."
        )

        user_prompt = (
            "Use the following IPL auction records as context:\n"
            f"{context_text}\n\n"
            f"Question: {question}"
        )

        payload = {
            "model": settings.openrouter_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
        }

        headers = {
            "Authorization": f"Bearer {settings.openrouter_api_key}",
            "Content-Type": "application/json",
        }

        logger.info(
            "OpenRouter request model=%s context_rows=%d question=%r",
            settings.openrouter_model,
            len(context_rows),
            question,
        )
        response = requests.post(self.url, headers=headers, json=payload, timeout=90)
        response.raise_for_status()

        data = response.json()
        logger.info("OpenRouter response received successfully")
        return data["choices"][0]["message"]["content"].strip()
