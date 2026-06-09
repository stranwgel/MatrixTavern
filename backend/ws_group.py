import json, os, asyncio
from fastapi import WebSocket, WebSocketDisconnect
from ollama_service import generate_stream

CHARS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "characters")
groups = {}

async def group_websocket(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            action = message_data.get("action", "message")
            
            if action == "create_group":
                group_id = message_data.get("group_id", "default")
                character_ids = message_data.get("characters", [])
                mode = message_data.get("mode", "pingpong")
                groups[group_id] = {"characters": character_ids, "mode": mode, "history": []}
                # Cargar nombres de personajes
                char_names = []
                for cid in character_ids:
                    card_path = os.path.join(CHARS_DIR, cid, "card.json")
                    if os.path.isfile(card_path):
                        with open(card_path) as f:
                            card = json.load(f)
                            char_names.append({"id": cid, "name": card.get("name", cid)})
                await websocket.send_text(json.dumps({"type": "group_created", "group_id": group_id, "characters": char_names}))
            
            elif action == "message":
                group_id = message_data.get("group_id", "default")
                user_msg = message_data.get("content", "")
                username = message_data.get("username", "Tú")
                group = groups.get(group_id, {"characters": [], "mode": "pingpong", "history": []})
                
                # Añadir mensaje del usuario al historial
                group["history"].append(f"{username}: {user_msg}")
                
                if group["mode"] == "pingpong":
                    for char_id in group["characters"]:
                        card_path = os.path.join(CHARS_DIR, char_id, "card.json")
                        if os.path.isfile(card_path):
                            with open(card_path, "r") as f:
                                card = json.load(f)
                            model = card.get("model", "mistral-nemo:12b")
                            system = card.get("system_prompt", "")
                            recent_history = group["history"][-10:]
                            history_str = "\n".join(recent_history)
                            prompt = f"Eres {card.get('name', 'Personaje')}. Contexto de la conversación grupal:\n{history_str}\n\nAhora te toca hablar. Responde de forma natural, manteniendo tu personalidad."
                            await websocket.send_text(json.dumps({"type": "character_start", "character": char_id, "name": card.get("name", char_id)}))
                            async for token in generate_stream(prompt, system, model):
                                await websocket.send_text(json.dumps({"type": "token", "character": char_id, "name": card.get("name", char_id), "token": token}))
                            await websocket.send_text(json.dumps({"type": "character_done", "character": char_id}))
                
                elif group["mode"] == "auto":
                    # Modo autogestionado: un modelo decide quién habla
                    # Por simplicidad, hacemos que todos respondan en orden pero con contexto del grupo
                    for char_id in group["characters"]:
                        card_path = os.path.join(CHARS_DIR, char_id, "card.json")
                        if os.path.isfile(card_path):
                            with open(card_path, "r") as f:
                                card = json.load(f)
                            model = card.get("model", "mistral-nemo:12b")
                            system = card.get("system_prompt", "")
                            recent_history = group["history"][-10:]
                            history_str = "\n".join(recent_history)
                            prompt = f"Eres {card.get('name', 'Personaje')}. Estás en una conversación grupal. Historial:\n{history_str}\n\nResponde de forma natural."
                            await websocket.send_text(json.dumps({"type": "character_start", "character": char_id, "name": card.get("name", char_id)}))
                            async for token in generate_stream(prompt, system, model):
                                await websocket.send_text(json.dumps({"type": "token", "character": char_id, "name": card.get("name", char_id), "token": token}))
                            await websocket.send_text(json.dumps({"type": "character_done", "character": char_id}))
                
                groups[group_id] = group
                await websocket.send_text(json.dumps({"type": "group_done"}))
    except WebSocketDisconnect:
        pass
