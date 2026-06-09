import asyncio

# Lock global para garantizar ejecuciones secuenciales en la GPU
gpu_lock = asyncio.Lock()
