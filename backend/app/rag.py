from __future__ import annotations

import csv
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    record: dict
    score: float


class IPLAuctionRAG:
    def __init__(self) -> None:
        self.embedding_model = SentenceTransformer(settings.embedding_model_name)
        self.index: faiss.Index | None = None
        self.records: list[dict] = []
        self._embedding_dim: int | None = None

    @staticmethod
    def _normalize_row(raw_row: dict) -> dict:
        clean_row: dict[str, str] = {}
        for key, value in raw_row.items():
            clean_key = str(key).replace("\ufeff", "").strip()
            clean_row[clean_key] = "" if value is None else str(value).strip()
        return clean_row

    @staticmethod
    def _is_metadata_valid(records: list[dict]) -> bool:
        if not records:
            return False

        sample_size = min(50, len(records))
        non_empty_names = sum(1 for item in records[:sample_size] if str(item.get("player", "")).strip())
        return non_empty_names >= max(1, sample_size // 2)

    @staticmethod
    def _extract_years(query: str) -> set[int]:
        return {int(year) for year in re.findall(r"\b(?:19|20)\d{2}\b", query)}

    @staticmethod
    def _parse_amount(value: str) -> int:
        # Keep only digits so values like "1,50,00,000" are parsed correctly.
        digits_only = re.sub(r"[^0-9]", "", value)
        if not digits_only:
            return 0
        return int(digits_only)

    @staticmethod
    def _format_crore(amount: int) -> str:
        crores = amount / 10_000_000
        text = f"{crores:.2f}".rstrip("0").rstrip(".")
        return f"{text} Crores"

    @staticmethod
    def _boost_score(query_lower: str, years: set[int], record: dict, base_score: float) -> float:
        boosted = base_score

        player_name = str(record.get("player", "")).strip().lower()
        team_name = str(record.get("team", "")).strip().lower()
        record_year = int(record.get("year", 0) or 0)

        if player_name and player_name in query_lower:
            boosted += 0.75
        if team_name and team_name in query_lower:
            boosted += 0.25
        if years and record_year in years:
            boosted += 0.35

        return boosted

    @property
    def index_path(self) -> Path:
        return settings.index_dir / "ipl_auction.faiss"

    @property
    def metadata_path(self) -> Path:
        return settings.index_dir / "metadata.json"

    def build_or_load_index(self, force_rebuild: bool = False) -> None:
        settings.index_dir.mkdir(parents=True, exist_ok=True)

        if not force_rebuild and self.index_path.exists() and self.metadata_path.exists():
            logger.info("Loading FAISS index from %s", self.index_path)
            loaded_index = faiss.read_index(str(self.index_path))
            loaded_records = json.loads(self.metadata_path.read_text(encoding="utf-8"))

            if self._is_metadata_valid(loaded_records):
                self.index = loaded_index
                self.records = loaded_records
                self._embedding_dim = self.index.d
                logger.info("Loaded index with %d records", len(self.records))
                return

            logger.warning("Cached metadata appears invalid (missing player names). Rebuilding index.")

        records: list[dict] = []
        corpus: list[str] = []

        logger.info("Building FAISS index from dataset: %s", settings.dataset_path)
        with settings.dataset_path.open(mode="r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            for raw_row in reader:
                row = self._normalize_row(raw_row)

                amount_raw = row.get("Amount", "")
                year_raw = row.get("Year", "")

                amount_value = self._parse_amount(amount_raw)
                year_value = int(year_raw) if year_raw else 0

                record = {
                    "player": row.get("Player", ""),
                    "role": row.get("Role", ""),
                    "amount": amount_value,
                    "team": row.get("Team", ""),
                    "year": year_value,
                    "player_origin": row.get("Player Origin", ""),
                }

                text = (
                    f"Player {record['player']} is a {record['player_origin']} {record['role']} "
                    f"bought by {record['team']} in {record['year']} for {self._format_crore(record['amount'])} "
                    f"(INR {record['amount']})."
                )

                records.append(record)
                corpus.append(text)

        embeddings = self.embedding_model.encode(corpus, normalize_embeddings=True)
        embeddings_np = np.asarray(embeddings, dtype=np.float32)

        self._embedding_dim = embeddings_np.shape[1]
        index = faiss.IndexFlatIP(self._embedding_dim)
        index.add(embeddings_np)

        faiss.write_index(index, str(self.index_path))
        self.metadata_path.write_text(json.dumps(records, indent=2), encoding="utf-8")

        self.index = index
        self.records = records
        logger.info("Built new index with %d records", len(self.records))

    def search(self, query: str, top_k: int | None = None) -> list[SearchResult]:
        if self.index is None:
            raise RuntimeError("Index has not been initialized.")

        k = top_k or settings.top_k
        k = min(k, len(self.records))

        query_embedding = self.embedding_model.encode([query], normalize_embeddings=True)
        query_np = np.asarray(query_embedding, dtype=np.float32)

        # Over-fetch and rerank so exact player/year mentions are prioritized.
        fetch_k = min(max(k * 6, 20), len(self.records))
        scores, indices = self.index.search(query_np, fetch_k)

        query_lower = query.lower()
        years = self._extract_years(query)

        ranked: list[tuple[float, SearchResult]] = []
        for score, idx in zip(scores[0], indices[0], strict=False):
            if idx < 0:
                continue
            base_score = float(score)
            record = self.records[idx]
            boosted = self._boost_score(query_lower=query_lower, years=years, record=record, base_score=base_score)
            ranked.append((boosted, SearchResult(record=record, score=boosted)))

        ranked.sort(key=lambda item: item[0], reverse=True)
        results = [result for _, result in ranked[:k]]

        logger.info(
            "Search query=%r top_k=%d candidates=%d top_players=%s",
            query,
            k,
            len(ranked),
            [item.record.get("player", "") for item in results[:3]],
        )

        return results
