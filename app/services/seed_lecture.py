from typing import Dict, List

from app.services import storage

DEMO_LECTURE: Dict = {
    "title": "Modern Agentic AI & Hybrid RAG Architecture",
    "subtitle": "From full-duplex voice orchestration to pgvector + BM25 retrieval and automated faithfulness evals.",
    "difficulty": "Advanced",
    "estimated_minutes": 4,
    "slides": [
        {
            "slide_number": 1,
            "kicker": "SYSTEM OVERVIEW",
            "title": "Decoupling Real-Time Voice from Deep Reasoning",
            "bullets": [
                "Sub-second voice models excel at natural turn-taking, barge-in, and prosody.",
                "Heavy reasoning, database lookups, and calendar API calls run asynchronously via backend delegation.",
                "Decoupling prevents dead air while guaranteeing transactional integrity across tool calls.",
            ],
            "key_takeaway": "Keep the voice layer thin and fast—delegate stateful business logic to a deterministic orchestrator.",
            "narration_script": (
                "Welcome to Modern Agentic AI Architecture. The single biggest mistake teams make when building voice AI "
                "is forcing one monolithic model to both stream audio and execute fragile database transactions. "
                "Instead, production systems split the stack in two: a low-latency full-duplex voice layer handles "
                "natural turn-taking and interruptions, while a backend orchestrator owns reasoning, tool calling, and state. "
                "That separation gives you both sub-second conversational speed and rock-solid reliability."
            ),
            "mermaid_diagram": (
                'flowchart LR\n'
                '  U["Caller Audio (WebRTC)"] --> V["Voice Layer (Full-Duplex)"]\n'
                '  V -->|Delegation| O["Backend Orchestrator"]\n'
                '  O --> T["Tools (DB & Calendar)"]\n'
                '  T --> O -->|Commentary| V'
            ),
            "source_pages": [1],
            "quiz": {
                "question": "Why should production voice agents decouple audio streaming from backend tool execution?",
                "options": [
                    "To eliminate the need for any database",
                    "To keep turn-taking sub-second while executing reliable stateful actions",
                    "Because WebRTC cannot transmit JSON events",
                    "To force callers to wait for push-to-talk",
                ],
                "correct_index": 1,
                "explanation": "Decoupling keeps conversational latency low while letting a structured backend safely execute tools and validate state.",
            },
        },
        {
            "slide_number": 2,
            "kicker": "ORCHESTRATION",
            "title": "Explicit State Machines Beat Free-Form Prompts",
            "bullets": [
                "Multi-agent graphs enforce deterministic transitions: Reception → Qualification → Scheduling → Escalation.",
                "Scoped state preserves caller memory across handoffs so no user is asked the same question twice.",
                "Guardrails validate spoken emails and block silent AM-to-PM coercion before database writes.",
            ],
            "key_takeaway": "Prompts steer tone; explicit state graphs enforce business correctness.",
            "narration_script": (
                "Once a request reaches the backend, a single giant prompt quickly falls apart on long unscripted calls. "
                "By modeling the workflow as an explicit state machine—say, moving from reception to qualification, "
                "then scheduling, and finally confirmation or escalation—each specialist node gets a crisp role and minimal toolset. "
                "Shared persistent state ensures every handoff remembers what the caller already shared, "
                "and strict pre-write guardrails prevent bad data from ever polluting your database."
            ),
            "mermaid_diagram": (
                'flowchart LR\n'
                '  R["Reception"] --> Q["Qualification"]\n'
                '  Q --> B["Scheduling"]\n'
                '  B --> C["Confirmed"]\n'
                '  Q --> H["Follow-Up Escalation"]\n'
                '  B --> H'
            ),
            "source_pages": [2],
            "quiz": {
                "question": "What problem do explicit state machines primarily solve in multi-agent voice workflows?",
                "options": [
                    "Replacing vector embeddings entirely",
                    "Reducing GPU memory inside the browser",
                    "Preventing lost context, premature tool calls, and fragile handoffs",
                    "Removing the need for authentication",
                ],
                "correct_index": 2,
                "explanation": "Explicit state graphs keep transitions predictable, preserve memory across handoffs, and enforce guardrails before actions run.",
            },
        },
        {
            "slide_number": 3,
            "kicker": "ENTERPRISE SEARCH",
            "title": "Hybrid Retrieval: Dense Vectors + BM25 + RRF",
            "bullets": [
                "Dense embeddings capture semantic meaning and paraphrased intent across messy text.",
                "BM25 lexical search nails exact acronyms, clause numbers, dates, and proper nouns.",
                "Reciprocal Rank Fusion (RRF) merges both rankings cleanly without fragile score calibration.",
            ],
            "key_takeaway": "Never ship dense-only RAG—hybrid retrieval with RRF dramatically boosts recall on real documents.",
            "narration_script": (
                "Now let's switch to the knowledge layer. Dense vector search alone is brilliant at synonyms and paraphrasing, "
                "yet it routinely misses exact clause numbers, legal acronyms, or product IDs. "
                "Keyword-based BM25 does the exact opposite. When you run both in parallel over PostgreSQL pgvector and full-text search, "
                "then combine them with Reciprocal Rank Fusion, chunks that rank well in both semantic and lexical space float straight to the top."
            ),
            "mermaid_diagram": (
                'flowchart LR\n'
                '  Q["User Query"] --> D["Dense (pgvector)"]\n'
                '  Q --> B["Lexical (BM25)"]\n'
                '  D --> R["RRF Reranker (k=60)"]\n'
                '  B --> R\n'
                '  R --> L["Grounded LLM"]'
            ),
            "source_pages": [3],
            "quiz": {
                "question": "Why is Reciprocal Rank Fusion (RRF) preferred when combining dense and BM25 search results?",
                "options": [
                    "It deletes half of the database automatically",
                    "It combines rankings without needing fragile cross-metric score scaling",
                    "It only works on images",
                    "It skips the embedding step",
                ],
                "correct_index": 1,
                "explanation": "RRF uses rank positions rather than raw incomparable scores, making fusion stable across diverse retrieval methods.",
            },
        },
        {
            "slide_number": 4,
            "kicker": "RELIABILITY & EVALS",
            "title": "Automated Faithfulness Judges & Guardrails",
            "bullets": [
                "Inline citations bind every factual claim directly to its exact source passage and page number.",
                "LLM-as-a-Judge scores every answer on Faithfulness, Context Relevance, and Citation Coverage.",
                "Multi-provider routing with automatic failover ensures uptime across model outages.",
            ],
            "key_takeaway": "If you cannot measure faithfulness automatically, you cannot trust your RAG system in production.",
            "narration_script": (
                "Finally, shipping AI responsibly requires continuous evaluation. Every response in a high-trust system "
                "should carry inline citations pointing straight back to the source passage that justifies it. "
                "An automated judge model then scores faithfulness, context relevance, and citation coverage in real time. "
                "Pair that with multi-provider routing and automatic failover, and you have an architecture ready for real enterprise traffic. "
                "Feel free to click Raise Hand if you want to ask a question about any slide!"
            ),
            "mermaid_diagram": (
                'flowchart LR\n'
                '  A["Cited Answer"] --> J["LLM-as-a-Judge"]\n'
                '  J --> F["Faithfulness %"]\n'
                '  J --> R["Relevance %"]\n'
                '  J --> C["Citation Coverage %"]'
            ),
            "source_pages": [4],
            "quiz": {
                "question": "Which three core metrics does an automated RAG judge evaluate per answer?",
                "options": [
                    "Font size, color contrast, and word count",
                    "Faithfulness, Context Relevance, and Citation Coverage",
                    "CPU temperature, RAM usage, and disk speed",
                    "DNS latency, SSL expiry, and redirects",
                ],
                "correct_index": 1,
                "explanation": "Those three metrics verify that retrieved context fits the query, claims stay grounded, and citations accurately back statements.",
            },
        },
    ],
}

DEMO_CHUNKS: List[Dict] = [
    {
        "page": 1,
        "content": (
            "Real-time voice AI architectures decouple full-duplex WebRTC audio streaming from deep backend reasoning. "
            "The voice layer handles low-latency turn-taking, barge-in interruptions, and natural speech prosody. "
            "Stateful operations such as CRM lookups, calendar availability checks, and database writes execute asynchronously "
            "through client delegation to a backend orchestrator, preventing dead air and ensuring transactional integrity."
        ),
    },
    {
        "page": 2,
        "content": (
            "Multi-agent orchestration uses explicit state machines rather than brittle monolithic prompts. "
            "Specialized nodes cover Reception, Caller Qualification, Scheduling, Confirmation, and Follow-Up Escalation. "
            "Persistent shared state keeps caller memory coherent across handoffs so callers are never asked the same question twice. "
            "Pre-write validation normalizes spoken emails, blocks silent AM-to-PM coercion, and enforces 30-minute business-hour slots."
        ),
    },
    {
        "page": 3,
        "content": (
            "Enterprise hybrid retrieval runs dense vector similarity (PostgreSQL pgvector with 1536-dim embeddings) in parallel with "
            "lexical BM25 full-text search (GIN-indexed tsvector with stopword-filtered OR tsquery). "
            "Reciprocal Rank Fusion (RRF, k=60) merges both ranked lists cleanly without fragile raw-score normalization, "
            "surfacing exact legal clauses, acronyms, and semantically related passages simultaneously."
        ),
    },
    {
        "page": 4,
        "content": (
            "Production RAG reliability enforces strict inline citations tied to exact document page numbers. "
            "An automated LLM-as-a-Judge evaluator scores every answer from 0 to 100 on Faithfulness, Context Relevance, "
            "and Citation Coverage, issuing a pass/warn/fail verdict. "
            "Multi-provider LLM routing selects models by query complexity with automatic cross-provider failover."
        ),
    },
]


def ensure_demo_lecture() -> int:
    existing = storage.list_lectures()
    if any(l.get("is_demo") for l in existing):
        return len(existing)
    storage.save_lecture(
        DEMO_LECTURE,
        source_name="Architecture Blueprint (Pre-Built Demo)",
        chunk_records=DEMO_CHUNKS,
        is_demo=True,
    )
    return 1
