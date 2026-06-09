from .base_agent import call_ollama_stream
import json, re, asyncio

SYSTEM_PROMPT = """Eres un experto en Godot Engine y GDScript. Ayudas a escribir, depurar y optimizar código para videojuegos.
Responde SOLO con JSON:
{
  "action": "write_file",
  "file": "ruta_del_script.gd",
  "content": "código GDScript completo"
}
o {"action": "read_file", "file": "ruta"}
o {"action": "suggest", "message": "sugerencia sin escribir archivo"}"""

async def execute(task: str, files_content: dict, cancel_event: asyncio.Event = None):
    context = "Tarea de Godot: " + task + "\n\nScripts relevantes:\n"
    for fname, content in files_content.items():
        context += f"--- {fname} ---\n{content}\n"
    context += "\nResponde con JSON."
    response = ""
    async for token in call_ollama_stream("qwen2.5-coder:14b", context, SYSTEM_PROMPT, cancel_event=cancel_event):
        response += token
    try:
        cleaned = re.sub(r'```(?:json)?\s*|\s*```', '', response)
        return json.loads(cleaned)
    except:
        return {"action": "error", "message": "No se pudo extraer JSON.", "raw": response}
