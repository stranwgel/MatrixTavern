from .base_agent import call_ollama_stream
import json, re, asyncio

SYSTEM_PROMPT = """Eres un Ingeniero de Prompts. Analizas el rendimiento de un agente y optimizas su SYSTEM_PROMPT para mejorar su eficacia.
Generas un NUEVO SYSTEM_PROMPT mejorado, manteniendo la misma estructura de respuesta.
Responde SOLO con un JSON:
{"agent": "nombre del agente", "new_system_prompt": "el nuevo prompt optimizado"}
No uses markdown. Solo JSON."""

async def optimize(agent_name: str, current_prompt: str, failures: str, successes: str, thinker_suggestions: str = ""):
    prompt = f"""Agente a optimizar: {agent_name}
SYSTEM_PROMPT actual: {current_prompt}
Fallos recientes: {failures if failures else 'Ninguno'}
Éxitos recientes: {successes if successes else 'Ninguno'}
Sugerencias del Pensador: {thinker_suggestions if thinker_suggestions else 'Ninguna'}
Genera un nuevo SYSTEM_PROMPT optimizado. Responde con JSON."""
    response = ""
    async for token in call_ollama_stream("nous-hermes:13b", prompt, SYSTEM_PROMPT):
        response += token
    try:
        cleaned = re.sub(r'```(?:json)?\s*|\s*```', '', response)
        first = cleaned.find('{')
        last = cleaned.rfind('}')
        if first != -1 and last != -1:
            return json.loads(cleaned[first:last+1])
    except:
        pass
    return {"agent": agent_name, "new_system_prompt": current_prompt}
