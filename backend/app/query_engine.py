from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


@dataclass
class QueryAnswer:
    answer: str
    records: list[dict]


def format_crores(amount: int) -> str:
    crores = amount / 10_000_000
    text = f"{crores:.2f}".rstrip("0").rstrip(".")
    return f"{text} Crores"


class QueryEngine:
    def __init__(self, records: list[dict]) -> None:
        self.records = records

    @staticmethod
    def _normalize(text: str) -> str:
        return re.sub(r"[^a-z0-9 ]+", " ", text.lower()).strip()

    @staticmethod
    def _name_similarity(query_name: str, candidate_name: str) -> float:
        q_norm = QueryEngine._normalize(query_name)
        c_norm = QueryEngine._normalize(candidate_name)
        if not q_norm or not c_norm:
            return 0.0

        score = SequenceMatcher(a=q_norm, b=c_norm).ratio()
        q_tokens = set(q_norm.split())
        c_tokens = set(c_norm.split())
        overlap = len(q_tokens & c_tokens)

        if overlap > 0:
            score += min(0.3, overlap * 0.12)
        return min(score, 1.0)

    def _find_best_player_name(self, player_query: str) -> str | None:
        best_name = None
        best_score = 0.0

        unique_names = {str(record.get("player", "")).strip() for record in self.records if record.get("player")}
        for name in unique_names:
            score = self._name_similarity(player_query, name)
            if score > best_score:
                best_score = score
                best_name = name

        logger.info("Player match query=%r best=%r score=%.3f", player_query, best_name, best_score)
        if best_score < 0.55:
            return None
        return best_name

    def _records_for_player(self, player_query: str, year: int | None = None) -> list[dict]:
        best_name = self._find_best_player_name(player_query)
        if not best_name:
            return []

        records = [record for record in self.records if str(record.get("player", "")).strip() == best_name]
        if year is not None:
            records = [record for record in records if int(record.get("year", 0) or 0) == year]

        records.sort(key=lambda row: int(row.get("year", 0) or 0), reverse=True)
        return records

    def _handle_team_bought(self, question: str) -> QueryAnswer | None:
        match = re.search(r"(?:which|what)\s+team\s+bought\s+(.+?)(?:\s+in\s+(\d{4}))?[\?\.]*$", question, re.IGNORECASE)
        if not match:
            return None

        player_query = match.group(1).strip()
        year = int(match.group(2)) if match.group(2) else None
        rows = self._records_for_player(player_query=player_query, year=year)
        if not rows:
            return QueryAnswer(answer="I do not have that information.", records=[])

        if year is not None:
            row = rows[0]
            answer = (
                f"{row['player']} was bought by {row['team']} in {row['year']} for {format_crores(int(row['amount']))}."
            )
            return QueryAnswer(answer=answer, records=rows[:5])

        latest = rows[0]
        answer = (
            f"{latest['player']} has multiple auction entries. Latest listed purchase: "
            f"{latest['team']} in {latest['year']} for {format_crores(int(latest['amount']))}."
        )
        return QueryAnswer(answer=answer, records=rows[:5])

    def _handle_most_expensive_each_year(self) -> QueryAnswer:
        by_year: dict[int, list[dict]] = {}
        for record in self.records:
            year = int(record.get("year", 0) or 0)
            if year <= 0:
                continue
            by_year.setdefault(year, []).append(record)

        winners: list[dict] = []
        for year in sorted(by_year.keys()):
            candidates = by_year[year]
            max_amount = max(int(item.get("amount", 0) or 0) for item in candidates)
            year_winners = [item for item in candidates if int(item.get("amount", 0) or 0) == max_amount]
            year_winners.sort(key=lambda item: str(item.get("player", "")))
            winners.append(year_winners[0])

        lines = [
            f"- {item['year']}: {item['player']} ({format_crores(int(item['amount']))})"
            for item in winners
        ]
        answer = "Most expensive players by year:\n" + "\n".join(lines)
        return QueryAnswer(answer=answer, records=winners)

    def _handle_most_expensive_single_year(self, question: str) -> QueryAnswer | None:
        match = re.search(r"(?:most expensive|highest paid).+?(\d{4})", question, re.IGNORECASE)
        if not match:
            return None

        year = int(match.group(1))
        rows = [record for record in self.records if int(record.get("year", 0) or 0) == year]
        if not rows:
            return QueryAnswer(answer=f"I could not find auction records for {year}.", records=[])

        max_amount = max(int(item.get("amount", 0) or 0) for item in rows)
        winners = [item for item in rows if int(item.get("amount", 0) or 0) == max_amount]
        winners.sort(key=lambda item: str(item.get("player", "")))

        if len(winners) == 1:
            item = winners[0]
            answer = (
                f"The most expensive player in {year} was {item['player']} at "
                f"{format_crores(int(item['amount']))}, bought by {item['team']}."
            )
        else:
            names = ", ".join(str(item["player"]) for item in winners)
            answer = (
                f"The highest price in {year} was {format_crores(int(max_amount))}. "
                f"Players at that price: {names}."
            )

        return QueryAnswer(answer=answer, records=winners)

    def try_answer(self, question: str) -> QueryAnswer | None:
        q_norm = self._normalize(question)

        if "most expensive" in q_norm and "each year" in q_norm:
            logger.info("QueryEngine matched: most_expensive_each_year")
            return self._handle_most_expensive_each_year()

        single_year = self._handle_most_expensive_single_year(question)
        if single_year is not None:
            logger.info("QueryEngine matched: most_expensive_single_year")
            return single_year

        team_bought = self._handle_team_bought(question)
        if team_bought is not None:
            logger.info("QueryEngine matched: team_bought")
            return team_bought

        return None
