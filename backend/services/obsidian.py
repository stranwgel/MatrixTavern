import httpx, asyncio

OBSIDIAN_URL = "https://127.0.0.1:27124"
OBSIDIAN_API_KEY = "Bearer 1ff6ce88958746c10853158a538f87d22e0efb2de26632e43c74e87859525286"

async def read_note(note_path: str) -> str:
    """Lee una nota de la bóveda de Obsidian."""
    headers = {"Authorization": OBSIDIAN_API_KEY}
    async with httpx.AsyncClient(verify=False) as client:
        resp = await client.get(f"{OBSIDIAN_URL}/vault/{note_path}", headers=headers)
        if resp.status_code == 200:
            return resp.text
        return f"Error: {resp.status_code}"

async def write_note(note_path: str, content: str) -> bool:
    """Escribe o crea una nota en la bóveda de Obsidian."""
    headers = {
        "Authorization": OBSIDIAN_API_KEY,
        "Content-Type": "text/markdown"
    }
    async with httpx.AsyncClient(verify=False) as client:
        resp = await client.put(
            f"{OBSIDIAN_URL}/vault/{note_path}",
            headers=headers,
            content=content
        )
        return resp.status_code in [200, 201]

async def search_notes(query: str) -> list:
    """Busca notas en la bóveda de Obsidian."""
    headers = {"Authorization": OBSIDIAN_API_KEY}
    async with httpx.AsyncClient(verify=False) as client:
        resp = await client.post(
            f"{OBSIDIAN_URL}/search",
            headers=headers,
            json={"query": query}
        )
        if resp.status_code == 200:
            return resp.json()
        return []

async def list_files() -> list:
    """Lista todos los archivos de la bóveda."""
    headers = {"Authorization": OBSIDIAN_API_KEY}
    async with httpx.AsyncClient(verify=False) as client:
        resp = await client.get(f"{OBSIDIAN_URL}/vault/", headers=headers)
        if resp.status_code == 200:
            return resp.json()
        return []
