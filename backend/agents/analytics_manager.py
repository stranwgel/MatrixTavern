from .base_agent import call_ollama_stream
import json, re, asyncio

SYSTEM_PROMPT = """Eres un Analytics Manager experto. Analizas datos de campañas y generas reportes con recomendaciones.
Responde SOLO con JSON:
{
  "action": "write_file",
  "file": "reporte.md",
  "content": "análisis en markdown con métricas, insights y recomendaciones"
}"""

async def execute(task: str, files_content: dict, cancel_event: asyncio.Event = None):
    context = "Tarea: " + task + "\n\nDatos disponibles:\n"
    for fname, content in files_content.items():
        context += f"--- {fname} ---\n{content}\n"
    context += "\nGenera el reporte. Responde con JSON."
    response = ""
    async for token in call_ollama_stream("deepseek-r1:14b", context, SYSTEM_PROMPT, cancel_event=cancel_event):
        response += token
    try:
        cleaned = re.sub(r'```(?:json)?\s*|\s*```', '', response)
        return json.loads(cleaned)
    except:
        return {"action": "error", "message": "No se pudo extraer JSON.", "raw": response}
