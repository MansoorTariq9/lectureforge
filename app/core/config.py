import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


def _clean_env(name: str, default: str = "") -> str:
    val = os.getenv(name, default).strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        val = val[1:-1].strip()
    return val


@dataclass(frozen=True)
class Settings:
    openai_api_key: str = _clean_env("OPENAI_API_KEY")
    database_url: str = _clean_env("DATABASE_URL")
    lecture_model: str = _clean_env("LECTURE_MODEL", "gpt-4o-mini")
    embedding_model: str = _clean_env("EMBEDDING_MODEL", "text-embedding-3-small")
    tts_model: str = _clean_env("TTS_MODEL", "gpt-4o-mini-tts")
    tts_voice: str = _clean_env("TTS_VOICE", "coral")
    embedding_dim: int = 1536
    base_dir: Path = BASE_DIR
    static_dir: Path = BASE_DIR / "static"
    db_path: Path = BASE_DIR / "lectureforge.db"


settings = Settings()
