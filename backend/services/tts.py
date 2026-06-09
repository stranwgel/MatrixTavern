import httpx, asyncio

XTTS_URL = "http://localhost:8010"

async def generate_audio(text: str, voice_sample: str = "", language: str = "es") -> bytes:
    payload = {
        "text": text,
        "voice": voice_sample or "default",
        "language": language
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{XTTS_URL}/tts_to_audio", json=payload, timeout=60.0)
        if resp.status_code == 200:
            return resp.content
        return None

async def list_voices() -> list:
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{XTTS_URL}/voices")
        if resp.status_code == 200:
            return resp.json()
        return []
