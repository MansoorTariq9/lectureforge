from openai import OpenAI

from app.core.config import settings


def synthesize_speech_mp3(text: str, voice: str | None = None) -> bytes:
    """Synthesize natural spoken lecture audio as MP3 bytes via OpenAI TTS."""
    client = OpenAI(api_key=settings.openai_api_key)
    resp = client.audio.speech.create(
        model=settings.tts_model,
        voice=voice or settings.tts_voice,
        input=text[:3500],
        response_format="mp3",
    )
    return resp.read()
