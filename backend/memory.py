import chromadb
from chromadb.config import Settings
import os
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "chroma_db")
client = chromadb.PersistentClient(path=DATA_DIR, settings=Settings(anonymized_telemetry=False))

rol_collection = client.get_or_create_collection(name="rol_libre")
work_collection = client.get_or_create_collection(name="work_memory")
error_kb_collection = client.get_or_create_collection(name="error_kb")
success_kb_collection = client.get_or_create_collection(name="success_kb")
meta_prompts_collection = client.get_or_create_collection(name="meta_prompts")

def store_memory(collection, entity_id: str, text: str, metadata: dict = None):
    timestamp = datetime.now().isoformat()
    if metadata is None:
        metadata = {}
    metadata.update({"entity_id": entity_id, "timestamp": timestamp})
    collection.add(documents=[text], metadatas=[metadata], ids=[f"{entity_id}_{timestamp}"])

def retrieve_memories(collection, entity_id: str, query: str, n_results: int = 3):
    try:
        results = collection.query(query_texts=[query], where={"entity_id": entity_id}, n_results=n_results)
        if results["documents"]:
            return results["documents"][0]
        return []
    except Exception:
        return []

def store_rol_memory(character_id: str, user_msg: str, bot_msg: str):
    text = f"Usuario: {user_msg} | Bot: {bot_msg}"
    store_memory(rol_collection, character_id, text, {"type": "interaction"})

def store_work_memory(project_id: str, text: str, metadata: dict = None):
    store_memory(work_collection, project_id, text, metadata)

def retrieve_work_memories(project_id: str, query: str, n_results: int = 3):
    return retrieve_memories(work_collection, project_id, query, n_results)

def store_error_knowledge(project_id: str, error_text: str, fix_text: str):
    text = f"Error: {error_text}\nSolución: {fix_text}"
    store_memory(error_kb_collection, project_id, text, {"type": "error_fix"})

def retrieve_error_knowledge(project_id: str, query: str, n_results: int = 2):
    return retrieve_memories(error_kb_collection, project_id, query, n_results)

def store_success_knowledge(project_id: str, task: str, code_summary: str):
    text = f"Tarea: {task}\nResumen del código exitoso: {code_summary}"
    store_memory(success_kb_collection, project_id, text, {"type": "success"})

def retrieve_success_knowledge(project_id: str, query: str, n_results: int = 2):
    return retrieve_memories(success_kb_collection, project_id, query, n_results)

def store_meta_prompt(project_id: str, task_type: str, meta_prompt: str):
    store_memory(meta_prompts_collection, project_id, meta_prompt, {"task_type": task_type})

def retrieve_meta_prompt(project_id: str, query: str) -> str:
    results = retrieve_memories(meta_prompts_collection, project_id, query, n_results=1)
    return results[0] if results else ""

def retrieve_meta_prompts(project_id: str, n_results: int = 3):
    # Para limpieza, no se usa en este momento
    return []
