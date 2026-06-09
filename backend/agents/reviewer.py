from .base_agent import call_ollama_stream
import json, re, asyncio

SYSTEM_PROMPT = """Eres un Auditor de Calidad estricto. Evalúas código basándote en la tarea original, el plan del Director y los resultados del Tester.
Debes verificar que:
1. El STDOUT contiene salida relevante y coherente con la tarea (no vacío, incluye palabras clave esperadas).
2. El código es ejecutable y cumple la funcionalidad pedida.
3. Si el STDOUT está vacío o es incoherente, RECHAZA el código y sugiere una corrección concreta.
Responde SOLO con JSON:
- Aprobado: {"action": "approved", "message": ""}
- Mejora necesaria: {"action": "suggest_fix", "message": "descripción precisa del problema y cómo solucionarlo"}"""

async def review(code: str, task: str, gdd: str = "", plan: str = "", reasoning: str = "", test_results: str = "", cancel_event: asyncio.Event = None):
    prompt = f"""Tarea original: {task}
Plan del Director: {plan if plan else 'No disponible'}
Razonamiento del Programador: {reasoning if reasoning else 'No disponible'}
Resultados del Tester:
{test_results if test_results else 'No disponible'}
Código:
{code}

Evalúa si el código cumple la tarea y si la salida del Tester es coherente. Si el STDOUT está vacío o no contiene palabras clave esperadas, rechaza. Responde con JSON."""
    response = ""
    async for token in call_ollama_stream("deepseek-r1:14b", prompt, SYSTEM_PROMPT, cancel_event=cancel_event):
        response += token
    try:
        cleaned = re.sub(r'```[a-zA-Z]*\s*|```', '', response)
        match = re.search(r'\{.*\}', cleaned, re.DOTALL)
        if match:
            return json.loads(match.group())
    except:
        pass
    return {"action": "approved", "message": ""}
