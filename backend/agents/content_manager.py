from .base_agent import call_ollama_stream
from .formatter import format_code
import json, re, asyncio

SYSTEM_PROMPT = """Eres un Content Manager experto. Creas copys, guiones y contenido para redes sociales.
NO te preocupes por el formato JSON. Solo escribe el contenido."""

async def execute(task: str, files_content: dict, cancel_event: asyncio.Event = None):
    context = "Tarea: " + task + "\n\nContenido de referencia:\n"
    for fname, content in files_content.items():
        context += f"--- {fname} ---\n{content}\n"
    context += "\nEscribe solo el contenido solicitado."
    
    response = ""
    async for token in call_ollama_stream("nous-hermes:13b", context, SYSTEM_PROMPT, cancel_event=cancel_event):
        response += token
    
    # Formatear como JSON usando el Formatter
    formatted = await format_code(task, response, "contenido.md")
    if formatted.get("action") == "write_file":
        from .base_agent import write_file
        write_file(formatted["file"], formatted["content"])
        return formatted
    
    return {"action": "error", "message": "Formatter falló.", "raw": response}
