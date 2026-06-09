import os, httpx, json, asyncio
from gpu_lock import gpu_lock

OLLAMA_URL = "http://localhost:11434/api/generate"
WORKSPACE = os.path.expanduser("~/MegaProyecto/agent_workspace")

async def call_ollama_stream(model: str, prompt: str, system: str = "", cancel_event: asyncio.Event = None):
    payload = {
        "model": model,
        "prompt": prompt,
        "system": system,
        "stream": True,
        "options": {"num_predict": 1024, "temperature": 0.1}
    }
    async with gpu_lock:
        async with httpx.AsyncClient() as client:
            async with client.stream("POST", OLLAMA_URL, json=payload, timeout=120.0) as resp:
                async for line in resp.aiter_lines():
                    if line:
                        if cancel_event and cancel_event.is_set():
                            break
                        try:
                            data = json.loads(line)
                            if "response" in data:
                                yield data["response"]
                            if data.get("done"):
                                break
                        except json.JSONDecodeError:
                            continue

def safe_path(relative_path: str) -> str:
    full = os.path.realpath(os.path.join(WORKSPACE, relative_path))
    if not full.startswith(os.path.realpath(WORKSPACE) + os.sep):
        raise ValueError("Acceso fuera del workspace prohibido")
    return full

def read_file(relative_path: str) -> str:
    path = safe_path(relative_path)
    if os.path.exists(path):
        with open(path, "r") as f:
            return f.read()
    return ""

def write_file(relative_path: str, content: str):
    path = safe_path(relative_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
