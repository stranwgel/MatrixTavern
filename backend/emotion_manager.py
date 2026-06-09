import json
import os

CHARS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "characters")

def get_state_path(character_id: str):
    return os.path.join(CHARS_DIR, character_id, "state.json")

def load_state(character_id: str):
    path = get_state_path(character_id)
    if os.path.exists(path):
        with open(path, "r") as f:
            state = json.load(f)
            # Forzar que los valores numéricos sean enteros
            for key in ["mood", "energy", "trust"]:
                if key in state:
                    try:
                        state[key] = int(state[key])
                    except (ValueError, TypeError):
                        state[key] = 5
            return state
    return {"mood": 5, "energy": 5, "trust": 5, "last_topic": ""}

def save_state(character_id: str, state: dict):
    path = get_state_path(character_id)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(state, f, indent=2)

def update_emotion(state: dict, user_msg: str, bot_msg: str):
    user_lower = user_msg.lower()
    mood_delta = 0
    trust_delta = 0
    energy_delta = 0

    if any(w in user_lower for w in ["gracias", "te quiero", "eres genial", "me encanta", "maravilloso"]):
        mood_delta += 1
        trust_delta += 1
    if any(w in user_lower for w in ["te odio", "eres horrible", "vete", "no sirves", "estúpido"]):
        mood_delta -= 1
        trust_delta -= 1
    if any(w in user_lower for w in ["aventura", "batalla", "misterio", "viaje"]):
        energy_delta += 1
    if any(w in user_lower for w in ["triste", "muerte", "pérdida", "solo", "llorar"]):
        mood_delta -= 1
        energy_delta -= 1

    state["mood"] = max(1, min(10, state.get("mood", 5) + mood_delta))
    state["trust"] = max(1, min(10, state.get("trust", 5) + trust_delta))
    state["energy"] = max(1, min(10, state.get("energy", 5) + energy_delta))
    state["last_topic"] = user_msg[:50]
    return state
