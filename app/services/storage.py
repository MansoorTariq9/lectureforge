import json
import math
import re
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from openai import OpenAI

from app.core.config import settings

DATABASE_URL: str = settings.database_url
_MEM_LECTURES: Dict[int, Dict[str, Any]] = {}
_MEM_CHUNKS: List[Dict[str, Any]] = []
_MEM_SEQ = 1


def _use_postgres() -> bool:
    return bool(DATABASE_URL)


def get_store_mode() -> str:
    return "pgvector_postgres" if _use_postgres() else "memory_local"


@contextmanager
def _get_conn():
    import psycopg
    from psycopg.rows import dict_row

    conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def embed_texts(texts: List[str]) -> List[List[float]]:
    if not texts:
        return []
    client = OpenAI(api_key=settings.openai_api_key)
    resp = client.embeddings.create(model=settings.embedding_model, input=texts)
    return [item.embedding for item in resp.data]


def _vec_literal(vec: List[float]) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in vec) + "]"


_DB_INITIALIZED = False


def init_db() -> None:
    global _DB_INITIALIZED
    if not _use_postgres() or _DB_INITIALIZED:
        return
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS lectures (
                    id SERIAL PRIMARY KEY,
                    title TEXT NOT NULL,
                    subtitle TEXT DEFAULT '',
                    difficulty TEXT DEFAULT 'Intermediate',
                    estimated_minutes INTEGER DEFAULT 5,
                    slide_count INTEGER DEFAULT 0,
                    source_name TEXT DEFAULT '',
                    is_demo BOOLEAN DEFAULT FALSE,
                    slides_json JSONB NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS lecture_chunks (
                    id SERIAL PRIMARY KEY,
                    lecture_id INTEGER NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
                    page INTEGER DEFAULT 1,
                    chunk_index INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    embedding vector({settings.embedding_dim}) NOT NULL
                );
                """
            )
    _DB_INITIALIZED = True


def list_lectures() -> List[Dict[str, Any]]:
    if not _use_postgres():
        items = sorted(_MEM_LECTURES.values(), key=lambda x: x["id"], reverse=True)
        return [
            {k: v for k, v in item.items() if k != "slides"}
            for item in items
        ]
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, title, subtitle, difficulty, estimated_minutes,
                   slide_count, source_name, is_demo, created_at
            FROM lectures
            ORDER BY is_demo DESC, id DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def get_lecture(lecture_id: int) -> Optional[Dict[str, Any]]:
    if not _use_postgres():
        return _MEM_LECTURES.get(lecture_id)
    with _get_conn() as conn:
        row = conn.execute("SELECT * FROM lectures WHERE id = %s", (lecture_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    slides = d.pop("slides_json", [])
    d["slides"] = slides if isinstance(slides, list) else json.loads(slides or "[]")
    return d


def delete_lecture(lecture_id: int) -> Dict[str, Any]:
    if not _use_postgres():
        removed = _MEM_LECTURES.pop(lecture_id, None)
        _MEM_CHUNKS[:] = [c for c in _MEM_CHUNKS if c["lecture_id"] != lecture_id]
        return {"ok": bool(removed), "deleted_id": lecture_id}
    with _get_conn() as conn:
        cur = conn.execute("DELETE FROM lectures WHERE id = %s", (lecture_id,))
        return {"ok": cur.rowcount > 0, "deleted_id": lecture_id}


def save_lecture(
    lecture_data: Dict[str, Any],
    source_name: str,
    chunk_records: List[Dict[str, Any]],
    is_demo: bool = False,
    embeddings: Optional[List[List[float]]] = None,
) -> Dict[str, Any]:
    global _MEM_SEQ
    now = datetime.now(timezone.utc).isoformat()
    slides = lecture_data.get("slides", [])
    vecs = embeddings if embeddings is not None else embed_texts([c["content"] for c in chunk_records])

    if not _use_postgres():
        lid = _MEM_SEQ
        _MEM_SEQ += 1
        record = {
            "id": lid,
            "title": lecture_data.get("title", "Untitled Lecture"),
            "subtitle": lecture_data.get("subtitle", ""),
            "difficulty": lecture_data.get("difficulty", "Intermediate"),
            "estimated_minutes": int(lecture_data.get("estimated_minutes", len(slides))),
            "slide_count": len(slides),
            "source_name": source_name,
            "is_demo": is_demo,
            "slides": slides,
            "created_at": now,
        }
        _MEM_LECTURES[lid] = record
        for idx, (c, vec) in enumerate(zip(chunk_records, vecs)):
            _MEM_CHUNKS.append(
                {
                    "id": len(_MEM_CHUNKS) + 1,
                    "lecture_id": lid,
                    "page": int(c.get("page", 1)),
                    "chunk_index": idx,
                    "content": c["content"],
                    "embedding": vec,
                }
            )
        return record

    with _get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO lectures
            (title, subtitle, difficulty, estimated_minutes, slide_count, source_name, is_demo, slides_json, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)
            RETURNING id
            """,
            (
                lecture_data.get("title", "Untitled Lecture"),
                lecture_data.get("subtitle", ""),
                lecture_data.get("difficulty", "Intermediate"),
                int(lecture_data.get("estimated_minutes", len(slides))),
                len(slides),
                source_name,
                is_demo,
                json.dumps(slides),
                now,
            ),
        ).fetchone()
        lid = row["id"]

        for idx, (c, vec) in enumerate(zip(chunk_records, vecs)):
            conn.execute(
                """
                INSERT INTO lecture_chunks (lecture_id, page, chunk_index, content, embedding)
                VALUES (%s, %s, %s, %s, %s::vector)
                """,
                (lid, int(c.get("page", 1)), idx, c["content"], _vec_literal(vec)),
            )

    return get_lecture(lid) or {"id": lid, "title": lecture_data.get("title", ""), "slides": slides}


def _cosine(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1e-9
    nb = math.sqrt(sum(y * y for y in b)) or 1e-9
    return dot / (na * nb)


def _keyword_score(query: str, text: str) -> float:
    q = {t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 2}
    if not q:
        return 0.0
    counts = Counter(re.findall(r"[a-z0-9]+", text.lower()))
    hits = sum(1 for tok in q if tok in counts)
    return round(hits / len(q), 4)


def search_lecture_chunks(
    lecture_id: int,
    question: str,
    top_k: int = 4,
    query_embedding: Optional[List[float]] = None,
) -> List[Dict[str, Any]]:
    q_vec = query_embedding if query_embedding is not None else embed_texts([question])[0]

    if not _use_postgres():
        pool = [c for c in _MEM_CHUNKS if c["lecture_id"] == lecture_id]
        scored = [
            {
                "id": c["id"],
                "page": c["page"],
                "content": c["content"],
                "score": round(_cosine(q_vec, c["embedding"]) + 0.25 * _keyword_score(question, c["content"]), 4),
            }
            for c in pool
        ]
        return sorted(scored, key=lambda x: x["score"], reverse=True)[:top_k]

    vec_str = _vec_literal(q_vec)
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, page, content,
                   1 - (embedding <=> %s::vector) AS score
            FROM lecture_chunks
            WHERE lecture_id = %s
            ORDER BY embedding <=> %s::vector
            LIMIT %s
            """,
            (vec_str, lecture_id, vec_str, top_k),
        ).fetchall()
    return [
        {"id": r["id"], "page": r["page"], "content": r["content"], "score": round(float(r["score"]), 4)}
        for r in rows
    ]
