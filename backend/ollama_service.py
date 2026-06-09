import json
import httpx
from gpu_lock import gpu_lock

OLLAMA_URL = "http://localhost:11434/api/generate"

async def generate_stream(prompt: str, system_prompt: str = "", model_name: str = "mistral-nemo:12b", params: dict = {}):
    """
    Genera respuesta por streaming, usando parámetros del personaje si se proporcionan.
    """
    temperature = params.get("temperature", 0.7)
    top_p = params.get("top_p", 0.9)
    repetition_penalty = params.get("repetition_penalty", 1.1)
    num_predict = params.get("num_predict", 512)

    payload = {
        "model": model_name,
        "prompt": prompt,
        "system": system_prompt,
        "stream": True,
        "options": {
            "num_predict": num_predict,
            "temperature": temperature,
            "top_p": top_p,
            "repeat_penalty": repetition_penalty
        }
    }
    async with gpu_lock:
        async with httpx.AsyncClient() as client:
            async with client.stream("POST", OLLAMA_URL, json=payload, timeout=120.0) as response:
                async for line in response.aiter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            if "response" in data:
                                yield data["response"]
                            if data.get("done", False):
                                break
                        except json.JSONDecodeError:
                            continue
