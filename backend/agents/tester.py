from .base_agent import call_ollama_stream, write_file, read_file
import asyncio, os, json, re, ast

SYSTEM_PROMPT = """Eres un QA Razonador. 
Si el script recibe argumentos de línea de comandos, NO uses echo. Ejecuta directamente: python script.py arg1.
Si el script usa input(), simula la entrada con echo -e '5\\n12\\n8' | python script.py.
Responde SOLO con JSON:
{
  "test_plan": "Explica qué vas a verificar...",
  "action": "prepare_file" | "run_command" | "done" | "suggest_fix",
  "file": "ruta (si prepare_file)",
  "content": "... (si prepare_file)",
  "command": "comando exacto a ejecutar",
  "message": "... (si suggest_fix o done)"
}
No uses markdown. Solo JSON."""

def extract_json(text: str):
    cleaned = re.sub(r'```[a-zA-Z]*\s*|```', '', text)
    match = re.search(r'\{.*\}', cleaned, re.DOTALL)
    if match:
        try: return json.loads(match.group())
        except: pass
        try:
            inner = json.loads(match.group())
            if isinstance(inner, str): return json.loads(inner)
            return inner
        except: pass
    return None

async def execute(task: str, workspace_map: str, forced_command: str = "", workspace_files: list = [], cancel_event: asyncio.Event = None):
    files_str = ", ".join(workspace_files) if workspace_files else "ninguno"
    prompt = f"""Tarea de prueba: {task}
Archivos existentes: {files_str}
Comando forzado: {forced_command}
Ejecuta el comando directamente si el script recibe argumentos. Si el script usa input(), simula con echo. Responde con JSON."""
    response = ""
    async for token in call_ollama_stream("qwen2.5-coder:14b", prompt, SYSTEM_PROMPT, cancel_event=cancel_event):
        response += token
    action = extract_json(response)
    if action is None:
        if forced_command:
            # Si el comando forzado tiene argumentos, ejecutar directamente
            if forced_command != forced_command.split()[0]:
                return {"action": "run_command", "command": forced_command, "test_plan": "Ejecución directa del comando forzado."}
            # Si no, asumir que necesita input() y simular
            return {"action": "run_command", "command": f"echo -e '5\\n12\\n8' | {forced_command}", "test_plan": "Simulación de entrada interactiva."}
        return {"action": "error", "message": "No se pudo extraer JSON.", "raw": response}
    if forced_command and "echo" not in forced_command and "echo" in action.get("command", ""):
        action["command"] = forced_command
    return action

async def run_command(command: str):
    workspace = os.path.expanduser("~/MegaProyecto/agent_workspace")
    try:
        proc = await asyncio.create_subprocess_shell(command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, cwd=workspace)
        stdout, stderr = await proc.communicate()
        return {"returncode": proc.returncode, "stdout": stdout.decode(), "stderr": stderr.decode()}
    except Exception as e:
        return {"returncode": -1, "stdout": "", "stderr": str(e)}
