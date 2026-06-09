from .base_agent import call_ollama_stream
import json, re, asyncio

SYSTEM_PROMPT = """Eres un Curador de Conocimiento. Tu tarea es analizar el resultado de una ejecución (éxito o fallo) y extraer una "lección aprendida" concisa.
Para un ÉXITO: {"type": "success_lesson", "task_summary": "...", "what_worked": "...", "lesson": "..."}
Para un FALLO: {"type": "failure_lesson", "error_summary": "...", "root_cause": "...", "lesson": "..."}
Responde SOLO con el JSON. Sin markdown."""

async def curate_success(task: str, code_summary: str, plan: str):
    prompt = f"""Analiza el siguiente ÉXITO:
Tarea: {task}
Resumen del código: {code_summary[:300]}
Plan: {plan[:300]}
Extrae la lección aprendida."""
    response = ""
    async for token in call_ollama_stream("nous-hermes:13b", prompt, SYSTEM_PROMPT):
        response += token
    try:
        cleaned = re.sub(r'```(?:json)?\s*|\s*```', '', response)
        return json.loads(cleaned)
    except:
        return {"type": "success_lesson", "lesson": response[:200]}

async def curate_failure(task: str, error: str, code: str):
    prompt = f"""Analiza el siguiente FALLO:
Tarea: {task}
Error: {error}
Código: {code[:300]}
Extrae la lección aprendida."""
    response = ""
    async for token in call_ollama_stream("nous-hermes:13b", prompt, SYSTEM_PROMPT):
        response += token
    try:
        cleaned = re.sub(r'```(?:json)?\s*|\s*```', '', response)
        return json.loads(cleaned)
    except:
        return {"type": "failure_lesson", "lesson": response[:200]}
