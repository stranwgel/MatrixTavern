from memory import retrieve_work_memories
import json

PROJECT_ID = "default_project"

async def get_reflections(task: str, n_results: int = 3) -> str:
    """
    Recupera lecciones aprendidas relevantes para la tarea actual.
    Busca tanto lecciones de éxito como de fallo.
    """
    # Buscar lecciones de fallo
    failure_lessons = retrieve_work_memories(PROJECT_ID, f"Lección de fallo: {task}", n_results=n_results)
    # Buscar lecciones de éxito
    success_lessons = retrieve_work_memories(PROJECT_ID, f"Lección de éxito: {task}", n_results=n_results)
    
    reflections = []
    for lesson_text in failure_lessons + success_lessons:
        try:
            lesson = json.loads(lesson_text) if isinstance(lesson_text, str) else lesson_text
            if isinstance(lesson, dict):
                reflections.append(f"- [{lesson.get('type', 'lección')}] {lesson.get('lesson', str(lesson))}")
        except:
            reflections.append(f"- {str(lesson_text)[:200]}")
    
    if reflections:
        return "## Reflexiones de experiencias pasadas:\n" + "\n".join(reflections[-n_results:])
    return "No hay reflexiones relevantes para esta tarea."

async def get_optimized_prompt(agent_name: str) -> str:
    """
    Recupera el prompt optimizado más reciente para un agente, si existe.
    """
    from memory import retrieve_meta_prompt
    prompt = retrieve_meta_prompt(PROJECT_ID, f"optimized_prompt_{agent_name}")
    return prompt if prompt else ""
