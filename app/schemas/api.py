from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class LectureTextRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=40, max_length=60000)
    depth: Literal["concise", "standard", "deep"] = "standard"
    slide_count: int = Field(default=6, ge=3, le=10)


class RaiseHandRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1500)
    current_slide_index: int = Field(default=0, ge=0)
    current_sentence: str = ""
    history: List[dict] = Field(default_factory=list)


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=3500)
    voice: Optional[str] = None
