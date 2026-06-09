from .base_agent import call_ollama_stream
import os, asyncio

WORKSPACE = os.path.expanduser("~/MegaProyecto/agent_workspace")

def read_file_preview(filepath: str, max_chars: int = 500) -> str:
    try:
        with open(filepath, "r") as f:
            content = f.read(max_chars)
            if len(content) == max_chars:
                content += "..."
            return content
    except:
        return "[No se pudo leer]"

SYSTEM_PROMPT = """Eres un Analista de Contexto. Proporciona un análisis estructurado:
- Archivos relevantes existentes y su contenido.
- Errores previos relacionados.
- Éxitos previos relacionados.
- Estrategia recomendada.
- Riesgos potenciales.
Sé conciso."""

async def analyze(task: str, workspace_map: str, gdd: str, error_knowledge: str, success_knowledge: str, workspace_files: list, cancel_event: asyncio.Event = None):
    file_previews = {}
    for f in workspace_files:
        full_path = os.path.join(WORKSPACE, f)
        if os.path.isfile(full_path):
            file_previews[f] = read_file_preview(full_path)
        else:
            file_previews[f] = "[No existe]"
    previews_str = "\n".join([f"- {f}: {preview}" for f, preview in file_previews.items()])
    prompt = f"""Tarea a analizar: {task}
Archivos en el workspace (con contenido):
{previews_str if previews_str else 'Ninguno'}
Mapa del proyecto: {workspace_map}
GDD: {gdd}
Errores pasados: {error_knowledge if error_knowledge else 'Ninguno'}
Éxitos pasados: {success_knowledge if success_knowledge else 'Ninguno'}
Proporciona tu análisis estructurado."""
    response = ""
    async for token in call_ollama_stream("deepseek-r1:14b", prompt, SYSTEM_PROMPT, cancel_event=cancel_event):
        response += token
    return response
