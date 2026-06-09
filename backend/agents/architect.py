from .base_agent import call_ollama_stream
from .thinker import analyze as thinker_analyze
from .director import get_plan
import os, json, asyncio

WORKSPACE = os.path.expanduser("~/MegaProyecto/agent_workspace")

async def architect_debate(task: str, cancel_event: asyncio.Event = None):
    """
    Modo Arquitecto: todos los agentes debaten sobre un problema complejo.
    """
    map_path = os.path.join(WORKSPACE, "workspace_map.json")
    gdd_path = os.path.join(WORKSPACE, "game_design_document.md")
    workspace_map = open(map_path).read() if os.path.exists(map_path) else "{}"
    gdd = open(gdd_path).read() if os.path.exists(gdd_path) else ""
    
    # 1. El Pensador analiza
    yield {"type": "status", "message": "🧠 Pensador: Analizando el problema..."}
    analysis = await thinker_analyze(task, workspace_map, gdd, "", "", [], cancel_event)
    yield {"type": "chat", "message": f"**🧠 Pensador:**\n{analysis[:800]}"}
    
    # 2. El Director propone
    yield {"type": "status", "message": "🎯 Director: Proponiendo estrategia..."}
    plan = await get_plan(task, workspace_map, gdd, analysis, "", cancel_event)
    yield {"type": "plan", "data": plan}
    
    # 3. El Programador evalúa
    yield {"type": "status", "message": "💻 Programador: Evaluando viabilidad..."}
    prog_prompt = f"Evalúa la viabilidad técnica de esta tarea: {task}\nAnálisis: {analysis[:300]}\nResponde en 3-4 frases."
    prog_response = ""
    async for token in call_ollama_stream("qwen2.5-coder:14b", prog_prompt, "", cancel_event=cancel_event):
        prog_response += token
    yield {"type": "chat", "message": f"**💻 Programador:**\n{prog_response[:600]}"}
    
    # 4. El Tester evalúa riesgos
    yield {"type": "status", "message": "🔧 Tester: Evaluando riesgos..."}
    test_prompt = f"Evalúa los riesgos de esta tarea: {task}\nPlan: {json.dumps(plan)[:200]}\nResponde en 3-4 frases."
    test_response = ""
    async for token in call_ollama_stream("qwen2.5-coder:14b", test_prompt, "", cancel_event=cancel_event):
        test_response += token
    yield {"type": "chat", "message": f"**🔧 Tester:**\n{test_response[:600]}"}
    
    # 5. El Revisor sintetiza
    yield {"type": "status", "message": "✅ Revisor: Sintetizando..."}
    review_prompt = f"Sintetiza las opiniones del equipo sobre: {task}\nPensador: {analysis[:200]}\nProgramador: {prog_response[:200]}\nTester: {test_response[:200]}\nConclusión final en 2-3 frases."
    review_response = ""
    async for token in call_ollama_stream("deepseek-r1:14b", review_prompt, "", cancel_event=cancel_event):
        review_response += token
    yield {"type": "chat", "message": f"**✅ Revisor (conclusión):**\n{review_response[:600]}"}
    
    yield {"type": "done"}
