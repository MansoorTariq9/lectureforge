from app.services import chunker, seed_lecture, storage


def setup_function():
    storage.DATABASE_URL = ""
    storage._MEM_LECTURES.clear()
    storage._MEM_CHUNKS.clear()
    storage._MEM_SEQ = 1


def test_chunker_preserves_paragraphs_and_overlap():
    text = ("Paragraph one explains self-attention thoroughly. " * 20) + "\n\n" + (
        "Paragraph two describes positional encoding details. " * 20
    )
    chunks = chunker.chunk_text(text, chunk_size=400, overlap=80)
    assert len(chunks) >= 4
    assert all(len(c) <= 420 for c in chunks)


def test_save_list_and_search_lecture_chunks():
    saved = storage.save_lecture(
        seed_lecture.DEMO_LECTURE,
        source_name="demo.pdf",
        chunk_records=seed_lecture.DEMO_CHUNKS,
        is_demo=True,
        embeddings=[
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
            [0.2, 0.2, 0.6],
        ],
    )
    assert saved["id"] == 1
    assert len(storage.list_lectures()) == 1

    hits = storage.search_lecture_chunks(
        1,
        "How does RRF hybrid retrieval work with pgvector?",
        top_k=2,
        query_embedding=[0.0, 0.0, 1.0],
    )
    assert len(hits) == 2
    assert hits[0]["page"] == 3
    assert "RRF" in hits[0]["content"]


def test_delete_lecture_removes_chunks():
    saved = storage.save_lecture(
        {"title": "Temp", "slides": []},
        source_name="temp.txt",
        chunk_records=[{"page": 1, "content": "Temporary content"}],
        embeddings=[[1.0, 0.0]],
    )
    res = storage.delete_lecture(saved["id"])
    assert res["ok"] is True
    assert storage.get_lecture(saved["id"]) is None
    assert storage.list_lectures() == []
