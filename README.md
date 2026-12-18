# LectureForge — Interactive AI Lecture Studio

Upload any PDF or set of notes and transform it into a **narrated, multi-slide interactive lecture** featuring **auto-generated Mermaid architecture diagrams**, **real-time OpenAI TTS voice narration**, **live "Raise Hand" voice/text Q&A** grounded in exact PDF pages, and **per-slide interactive quizzes**.

## Architecture

```mermaid
flowchart LR
    User["PDF / Notes Upload"] --> Parser["Page-Aware Chunker (pypdf)"]
    Parser --> Gen["Curriculum Generator (Structured JSON)"]
    Gen --> Slides["Slides + Mermaid Diagrams + Quizzes + Voice Scripts"]
    Parser --> Emb["1536-dim Embeddings"]
    Emb --> DB["PostgreSQL (pgvector) / Local Fallback"]
    Slides --> UI["3-Pane Lecture Studio UI"]
    UI -->|Play| TTS["OpenAI TTS (MP3) + Browser Fallback"]
    UI -->|Raise Hand| QA["Grounded RAG Q&A (Slide + PDF Page Citations)"]
    DB --> QA
```

## Key Features
* **Multi-Stage Curriculum Pipeline:** Turns PDFs/notes into structured slide decks with bullets, key takeaways, speaker narration scripts, Mermaid concept diagrams, source page numbers, and comprehension quizzes.
* **Live "Raise Hand" Interruption:** Pause the lecture mid-slide, ask a question via **text or microphone**, receive a spoken answer grounded in the exact PDF pages (`[p.2]`), and seamlessly **Resume Lecture** right where you paused.
* **Voice Narration & Controls:** OpenAI TTS (`gpt-4o-mini-tts`) with client-side caching, playback speed selector (`0.9x–1.4x`), animated waveform, auto-advance toggle, and automatic Web Speech API fallback.
* **Pre-Built Demo Lecture:** Includes a ready-to-play flagship lecture (*Modern Agentic AI & Hybrid RAG Architecture*) so visitors can test immediately with zero setup.
* **Markdown Export:** Download the complete lecture (slides, diagrams, speaker notes) as a `.md` study guide.

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add OPENAI_API_KEY (+ optional DATABASE_URL)
uvicorn app.main:app --reload --port 8004
```

Open `http://localhost:8004`, hit **Play**, and try clicking **✋ Raise Hand**!

## Tests
```bash
pytest -v
```
