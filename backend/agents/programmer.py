from .base_agent import call_ollama_stream, read_file, write_file
from .formatter import format_code
import json, re, asyncio, ast

SYSTEM_PROMPT = """Eres un Ingeniero de Código. Tu trabajo es generar el mejor código Python posible para la tarea.
Responde exclusivamente con el código, sin markdown, sin explicaciones adicionales.
El código debe ser completo, ejecutable y libre de errores de sintaxis."""

def validate_syntax(code: str) -> str:
    try:
        ast.parse(code)
        return ""
    except SyntaxError as e:
        return str(e)

async def execute(task: str, files_content: dict, cancel_event: asyncio.Event = None):
    context = "Tarea: " + task + "\n\nArchivos relevantes:\n"
    for fname, content in files_content.items():
        context += f"--- {fname} ---\n{content}\n"
    context += "\nEscribe solo el código Python completo y ejecutable."
    
    # Generar código con Nous Hermes 13B
    response = ""
    async for token in call_ollama_stream("nous-hermes:13b", context, SYSTEM_PROMPT, cancel_event=cancel_event):
        response += token
    
    code = re.sub(r'```[a-zA-Z]*\s*|```', '', response).strip()
    syntax_error = validate_syntax(code)
    
    # Si falla, reintentar con Qwen 2.5 Coder 14B
    if syntax_error:
        response = ""
        async for token in call_ollama_stream("qwen2.5-coder:14b", context, SYSTEM_PROMPT, cancel_event=cancel_event):
            response += token
        code = re.sub(r'```[a-zA-Z]*\s*|```', '', response).strip()
        syntax_error = validate_syntax(code)
    
    if syntax_error:
        return {"action": "error", "message": f"Error de sintaxis: {syntax_error}"}
    
    # Determinar nombre de archivo
    filename = "script.py"
    file_match = re.search(r'(\w+\.py)', task)
    if file_match:
        filename = file_match.group(1)
    
    # Intentar usar el Formatter (Nous Hermes 13B para JSON)
    formatted = await format_code(task, code, filename)
    if formatted.get("action") == "write_file":
        write_file(formatted["file"], formatted["content"])
        return formatted
    
    # FALLBACK: si el Formatter falla, guardar directamente
    write_file(filename, code)
    return {
        "action": "write_file",
        "file": filename,
        "content": code,
        "reasoning": "Código guardado directamente (Formatter falló)"
    }
