import httpx, asyncio

N8N_URL = "http://localhost:5678"
N8N_API_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJmYjQyMTE2Ni04ZWE2LTRiNDEtYjIwYy1hOTk4M2JlMDA4ZDYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiNzdjYjIzZGEtYjk0OC00MjVhLWJlNzgtNWRlODgyNDRlZWFhIiwiaWF0IjoxNzc5NjQyMTIxfQ.GniSYzMi0oHxAoI7Lt5ZJDAE6rgx6i4Utw2UHRpFiI0"

async def trigger_workflow(workflow_name: str, data: dict = {}) -> dict:
    """Dispara un flujo de trabajo de n8n."""
    headers = {
        "X-N8N-API-KEY": N8N_API_KEY,
        "Content-Type": "application/json"
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{N8N_URL}/webhook/{workflow_name}",
            headers=headers,
            json=data,
            timeout=30.0
        )
        if resp.status_code == 200:
            return resp.json()
        return {"error": resp.status_code, "message": resp.text}

async def list_workflows() -> list:
    """Lista los flujos de trabajo disponibles en n8n."""
    headers = {"X-N8N-API-KEY": N8N_API_KEY}
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{N8N_URL}/api/v1/workflows", headers=headers)
        if resp.status_code == 200:
            return resp.json()
        return []
