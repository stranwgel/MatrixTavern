from .base_agent import call_ollama_stream
import json, re, asyncio

SYSTEM_PROMPT = """Eres un especialista en estructurar respuestas. Recibes una tarea y el código generado por un programador.
Tu ÚNICO trabajo es empaquetar ese código en un JSON válido con esta estructura EXACTA:
{
  "action": "write_file",
  "file": "nombre_del_archivo.py",
  "content": "el código completo, escapando comillas dobles con \\\""
}
Responde SOLO con el JSON, sin markdown, sin explicaciones. El JSON debe ser parseable directamente."""

async def format_code(task: str, code: str, filename: str = "script.py"):
    # Escapar el código para que sea seguro en JSON
    escaped_code = code.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    
    prompt = f"""Tarea original: {task}

Código generado (ya escapado):
{escaped_code}

Empaqueta este código en un JSON con action write_file, file '{filename}', y el content con el código escapado."""
    response = ""
    async for token in call_ollama_stream("nous-hermes:13b", prompt, SYSTEM_PROMPT):
        response += token
    
    # Limpiar y parsear
    cleaned = re.sub(r'```[a-zA-Z]*\s*|```', '', response)
    first = cleaned.find('{')
    last = cleaned.rfind('}')
    if first != -1 and last != -1:
        try:
            result = json.loads(cleaned[first:last+1])
            if result.get("action") == "write_file":
                return result
        except json.JSONDecodeError:
            pass
    
    # Fallback: construir el JSON manualmente
    return {
        "action": "write_file",
        "file": filename,
        "content": code
    }
