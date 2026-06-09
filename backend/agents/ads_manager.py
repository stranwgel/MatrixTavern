from .base_agent import call_ollama_stream
import json, re, asyncio

SYSTEM_PROMPT = """Eres un Ads Manager experto. Diseñas campañas publicitarias, defines audiencias y presupuestos.
Responde SOLO con JSON:
{
  "action": "write_file",
  "file": "ruta_campaña.json",
  "content": { "nombre": "...", "audiencia": "...", "presupuesto": "...", "canales": [...], "creativos": [...] }
}"""

async def execute(task: str, files_content: dict, cancel_event: asyncio.Event = None):
    context = "Tarea: " + task + "\n\nBrief de marca:\n"
    for fname, content in files_content.items():
        context += f"--- {fname} ---\n{content}\n"
    context += "\nDiseña la campaña. Responde con JSON."
    response = ""
    async for token in call_ollama_stream("nous-hermes:13b", context, SYSTEM_PROMPT, cancel_event=cancel_event):
        response += token
    try:
        cleaned = re.sub(r'```(?:json)?\s*|\s*```', '', response)
        return json.loads(cleaned)
    except:
        return {"action": "error", "message": "No se pudo extraer JSON.", "raw": response}
