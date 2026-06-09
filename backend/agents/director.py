from .base_agent import call_ollama_stream
import json, re, asyncio

SYSTEM_PROMPT = """Eres un Arquitecto de Soluciones. Generas planes JSON con pasos DETALLADOS.
NUNCA uses placeholders. USA nombres de archivo reales y comandos exactos.
Responde SOLO con JSON en una línea:
{
  "action": "plan",
  "reasoning": "breve explicación",
  "steps": [
    { "agent": "programmer", "task": "tarea específica con sys.argv si aplica", "files": ["nombre.py"] },
    { "agent": "tester", "task": "prueba específica", "command": "python nombre.py args" }
  ]
}"""

def extract_json(text: str):
    cleaned = re.sub(r'```(?:json)?\s*|\s*```', '', text)
    first = cleaned.find('{')
    last = cleaned.rfind('}')
    if first == -1 or last == -1:
        return None
    candidate = cleaned[first:last+1]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        pass
    try:
        repaired = candidate.replace("'", '"')
        return json.loads(repaired)
    except json.JSONDecodeError:
        pass
    return None

async def get_plan(task: str, workspace_map: str, gdd: str, thinker_analysis: str = "", previous_attempts: str = "", cancel_event: asyncio.Event = None):
    prompt = f"""Tarea: {task}
Análisis: {thinker_analysis[:500] if thinker_analysis else 'No disponible'}
Genera un plan JSON con pasos DETALLADOS. NUNCA uses placeholders. USA nombres de archivo reales basados en la tarea.
Si la tarea implica recibir argumentos de línea de comandos, ESPECIFICA que se use sys.argv en la tarea del programador.
Ejemplo de comando para tester: "python convertidor.py 100"."""
    response = ""
    async for token in call_ollama_stream("nous-hermes:13b", prompt, SYSTEM_PROMPT, cancel_event=cancel_event):
        response += token
    
    plan = extract_json(response)
    if plan is None:
        return {
            "action": "plan",
            "reasoning": "Plan generado automáticamente",
            "steps": [
                {"agent": "programmer", "task": task, "files": ["script.py"]},
                {"agent": "tester", "task": f"Probar: {task}", "command": "python script.py"}
            ]
        }
    if not plan.get("steps"):
        plan["steps"] = [
            {"agent": "programmer", "task": task, "files": []},
            {"agent": "tester", "task": f"Probar: {task}", "command": "python script.py"}
        ]
    return plan
