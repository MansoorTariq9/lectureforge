import time
from collections import defaultdict
from typing import Dict, List

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse, Response

from app.core.config import settings
from app.schemas.api import LectureTextRequest, RaiseHandRequest, TTSRequest
from app.services import chunker, lecture_generator, seed_lecture, storage, tts

router = APIRouter()

_GEN_LIMIT = 15
_WINDOW_SEC = 3600
_ip_hits: Dict[str, List[float]] = defaultdict(list)


def _enforce_rate_limit(ip: str, limit: int = _GEN_LIMIT) -> None:
    now = time.time()
    recent = [t for t in _ip_hits[ip] if now - t < _WINDOW_SEC]
    if len(recent) >= limit:
        raise HTTPException(status_code=429, detail="Rate limit reached. Please retry later.")
    recent.append(now)
    _ip_hits[ip] = recent


@router.get("/")
async def index():
    return FileResponse(settings.static_dir / "index.html")


@router.get("/health")
async def health():
    db_error = None
    lecture_count = 0
    try:
        storage.init_db()
        lecture_count = len(storage.list_lectures())
    except Exception as exc:
        db_error = str(exc)
    return {
        "status": "ok" if not db_error else "degraded",
        "store": storage.get_store_mode(),
        "db_url_configured": bool(settings.database_url),
        "lectures": lecture_count,
        "tts_enabled": bool(settings.openai_api_key),
        "db_error": db_error,
    }


@router.get("/api/lectures")
async def list_lectures():
    storage.init_db()
    seed_lecture.ensure_demo_lecture()
    return {"lectures": storage.list_lectures()}


@router.get("/api/lectures/{lecture_id}")
async def get_lecture(lecture_id: int):
    lecture = storage.get_lecture(lecture_id)
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found.")
    return lecture


@router.delete("/api/lectures/{lecture_id}")
async def delete_lecture(lecture_id: int):
    lecture = storage.get_lecture(lecture_id)
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found.")
    if lecture.get("is_demo"):
        raise HTTPException(status_code=400, detail="Pre-built demo lecture cannot be deleted.")
    return storage.delete_lecture(lecture_id)


@router.post("/api/lectures/generate-pdf")
async def generate_from_pdf(
    request: Request,
    file: UploadFile = File(...),
    slide_count: int = Form(6),
    depth: str = Form("standard"),
):
    _enforce_rate_limit(request.client.host if request.client else "unknown")
    raw = await file.read()
    if len(raw) > 8 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File exceeds 8 MB limit.")

    filename = file.filename or "uploaded_document.pdf"
    chunk_records: List[Dict] = []

    if filename.lower().endswith(".pdf"):
        pages = chunker.extract_pdf_pages(raw)
        for p in pages:
            for c in chunker.chunk_text(str(p["text"])):
                chunk_records.append({"page": p["page"], "content": c})
    else:
        text = raw.decode("utf-8", errors="ignore")
        for c in chunker.chunk_text(text):
            chunk_records.append({"page": 1, "content": c})

    if not chunk_records:
        raise HTTPException(status_code=400, detail="Could not extract readable text from file.")

    clamped_slides = max(3, min(10, slide_count))
    lecture_data = lecture_generator.generate_curriculum(
        title_hint=filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " "),
        chunk_records=chunk_records,
        slide_count=clamped_slides,
        depth=depth,
    )
    saved = storage.save_lecture(lecture_data, source_name=filename, chunk_records=chunk_records)
    return saved


@router.post("/api/lectures/generate-text")
async def generate_from_text(req: LectureTextRequest, request: Request):
    _enforce_rate_limit(request.client.host if request.client else "unknown")
    chunks = chunker.chunk_text(req.content)
    chunk_records = [{"page": 1, "content": c} for c in chunks]
    lecture_data = lecture_generator.generate_curriculum(
        title_hint=req.title,
        chunk_records=chunk_records,
        slide_count=req.slide_count,
        depth=req.depth,
    )
    saved = storage.save_lecture(lecture_data, source_name=req.title, chunk_records=chunk_records)
    return saved


@router.post("/api/lectures/{lecture_id}/raise-hand")
async def raise_hand(lecture_id: int, req: RaiseHandRequest):
    lecture = storage.get_lecture(lecture_id)
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found.")
    return lecture_generator.answer_raise_hand(
        lecture=lecture,
        question=req.question,
        current_slide_index=req.current_slide_index,
        current_sentence=req.current_sentence,
        history=req.history,
    )


@router.get("/api/lectures/{lecture_id}/export")
async def export_lecture_markdown(lecture_id: int):
    lecture = storage.get_lecture(lecture_id)
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found.")
    lines = [
        f"# {lecture['title']}",
        f"*{lecture.get('subtitle', '')}*",
        "",
        f"**Difficulty:** {lecture.get('difficulty', 'Intermediate')} | **Source:** {lecture.get('source_name', '')}",
        "",
    ]
    for s in lecture.get("slides", []):
        lines.append(f"## Slide {s['slide_number']}: {s['title']}")
        for b in s.get("bullets", []):
            lines.append(f"- {b}")
        if s.get("key_takeaway"):
            lines.append(f"\n> **Key Takeaway:** {s['key_takeaway']}")
        if s.get("mermaid_diagram"):
            lines.append(f"\n```mermaid\n{s['mermaid_diagram']}\n```")
        if s.get("narration_script"):
            lines.append(f"\n**Speaker Notes:** {s['narration_script']}")
        lines.append("")

    return PlainTextResponse(
        "\n".join(lines),
        headers={"Content-Disposition": f'attachment; filename="lecture-{lecture_id}.md"'},
    )


@router.post("/api/tts")
async def synthesize_tts(req: TTSRequest):
    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="TTS API key not configured.")
    audio_bytes = tts.synthesize_speech_mp3(req.text, voice=req.voice)
    return Response(content=audio_bytes, media_type="audio/mpeg")
