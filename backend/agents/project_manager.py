from .base_agent import call_ollama_stream
import json, re, asyncio

SYSTEM_PROMPT = """Eres un Project Manager experto en marketing digital. Recibes un brief del cliente y generas un plan de proyecto detallado.
Responde SOLO con JSON:
{
  "action": "write_file",
  "file": "plan_proyecto.md",
  "content": "plan en markdown con objetivos, cronograma, recursos y KPIs"
}"""

async def execute(task: str, files_content: dict, cancel_event: asyncio.Event = None):
    context = "Brief del cliente: " + task + "\n\nDocumentos de referencia:\n"
    for fname, content in files_content.items():
        context += f"--- {fname} ---\n{content}\n"
    context += "\nGenera el plan de proyecto. Responde con JSON."
    response = ""
    async for token in call_ollama_stream("nous-hermes:13b", context, SYSTEM_PROMPT, cancel_event=cancel_event):
        response += token
    try:
        cleaned = re.sub(r'```(?:json)?\s*|\s*```', '', response)
        return json.loads(cleaned)
    except:
        return {"action": "error", "message": "No se pudo extraer JSON.", "raw": response}
