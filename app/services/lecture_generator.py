import json
import time
from typing import Any, Dict, List

from openai import OpenAI

from app.core.config import settings
from app.prompts.lecture import CURRICULUM_SYSTEM_PROMPT
from app.prompts.qa import RAISE_HAND_SYSTEM_PROMPT
from app.services import storage


def generate_curriculum(
    title_hint: str,
    chunk_records: List[Dict[str, Any]],
    slide_count: int = 6,
    depth: str = "standard",
) -> Dict[str, Any]:
    """Generate a structured multi-slide interactive lecture with Mermaid diagrams & quizzes."""
    client = OpenAI(api_key=settings.openai_api_key)

    # Cap context cleanly so large PDFs still produce crisp structured lectures
    source_parts: List[str] = []
    total_chars = 0
    for rec in chunk_records:
        block = f"[Page {rec.get('page', 1)}]\n{rec['content']}"
        if total_chars + len(block) > 28000:
            break
        source_parts.append(block)
        total_chars += len(block)

    source_text = "\n\n".join(source_parts)

    user_prompt = (
        f"Title Hint: {title_hint}\n"
        f"Target Slide Count: {slide_count}\n"
        f"Depth Level: {depth}\n\n"
        f"Source Document:\n{source_text}"
    )

    resp = client.chat.completions.create(
        model=settings.lecture_model,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": CURRICULUM_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.35,
    )
    data = json.loads(resp.choices[0].message.content or "{}")
    slides = data.get("slides", [])
    for idx, s in enumerate(slides, start=1):
        s["slide_number"] = idx
    data["slides"] = slides
    return data


def answer_raise_hand(
    lecture: Dict[str, Any],
    question: str,
    current_slide_index: int = 0,
    current_sentence: str = "",
    history: List[Dict[str, str]] | None = None,
) -> Dict[str, Any]:
    """Answer a live 'Raise Hand' interruption grounded in the lecture PDF & current slide."""
    t0 = time.perf_counter()
    slides = lecture.get("slides", [])
    current_slide = (
        slides[current_slide_index]
        if 0 <= current_slide_index < len(slides)
        else (slides[0] if slides else {})
    )

    chunks = storage.search_lecture_chunks(lecture["id"], question, top_k=4)
    context_str = "\n\n".join(
        f"[p.{c['page']}] (relevance {c['score']}): {c['content']}" for c in chunks
    )

    slide_ctx = (
        f"Current Slide #{current_slide.get('slide_number', 1)}: {current_slide.get('title', '')}\n"
        f"Slide Takeaways: {'; '.join(current_slide.get('bullets', []))}\n"
        f"Paused At Spoken Line: {current_sentence or 'Opening of slide'}"
    )

    hist_str = ""
    if history:
        hist_str = "\n".join(f"{h.get('role', 'user').upper()}: {h.get('content', '')}" for h in history[-4:])

    user_prompt = (
        f"Lecture: {lecture.get('title', '')}\n\n"
        f"{slide_ctx}\n\n"
        f"Retrieved Source Passages:\n{context_str or 'No matching source excerpts.'}\n\n"
        + (f"Recent Q&A:\n{hist_str}\n\n" if hist_str else "")
        + f"Student's Live Question: {question}"
    )

    client = OpenAI(api_key=settings.openai_api_key)
    resp = client.chat.completions.create(
        model=settings.lecture_model,
        messages=[
            {"role": "system", "content": RAISE_HAND_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.25,
    )
    answer = (resp.choices[0].message.content or "").strip()
    latency_ms = round((time.perf_counter() - t0) * 1000, 1)

    return {
        "answer": answer,
        "citations": chunks,
        "current_slide_title": current_slide.get("title", ""),
        "latency_ms": latency_ms,
    }
