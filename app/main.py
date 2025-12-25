import asyncio
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import Body, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.models import PrinterConfig
from app.socket_client import start_client
from app.utils.escpos_builder import create_test_ticket
from app.utils.printer_adapter import send_to_local_printer, send_to_network_printer
from app.utils.scanner import get_local_printers, scan_network_printers
from app.utils.storage import load_config, save_printer
from app.utils.templates import generate_comanda_bytes, generate_ticket_bytes


# --- LIFESPAN (Para conectar a la Nube en segundo plano) ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Al iniciar la app, arrancamos el cliente Socket.IO hacia NestJS (VPS)
    print("🚀 Iniciando Print Service + Conector Nube...")
    task = asyncio.create_task(start_client())
    yield
    # Al cerrar la app, cancelamos la tarea
    print("🛑 Deteniendo servicios...")
    task.cancel()


# --- CONFIGURACIÓN APP ---
app = FastAPI(title="Gestor de Impresoras Pro", version="2.5.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- MANAGER DE WEBSOCKET LOCAL ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)


manager = ConnectionManager()


# --- HELPER: PROCESAR IMPRESIÓN ---
def process_print_job(printer_key: str, raw_bytes: bytes):
    """Busca la impresora en config y manda los bytes"""
    config = load_config()
    target = config.get("printers", {}).get(printer_key)

    if not target:
        return {
            "status": "error",
            "message": f"Impresora '{printer_key}' no configurada",
        }

    print(f"🖨️  Enviando trabajo a {printer_key} ({target['type']})...")

    if target["type"] == "network":
        ok, msg = send_to_network_printer(
            target["ip"], target.get("port", 9100), raw_bytes
        )
    else:
        ok, msg = send_to_local_printer(target.get("name"), raw_bytes)

    status = "success" if ok else "error"
    return {"status": status, "message": msg, "printer": printer_key}


# ==========================================
# ENDPOINTS REST (Discover y Config)
# ==========================================


@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "Python Print Service v2",
        "mode": "Hybrid (Local + Cloud)",
    }


@app.get("/api/discover")
def discover_printers(network_base: str = "192.168.18."):
    """Escanea impresoras locales y de red"""
    print("🔍 Iniciando escaneo...")
    locales = get_local_printers()
    red = scan_network_printers(base_ip=network_base)

    return {
        "local": locales,
        "network": red,
        "count_local": len(locales),
        "count_network": len(red),
    }


@app.get("/api/config")
def get_configured_printers():
    """Devuelve el JSON actual con las impresoras guardadas"""
    return load_config()


@app.post("/api/config")
def save_printer_config(config: PrinterConfig):
    """Guarda una impresora en el JSON"""
    try:
        data = config.dict()
        if config.type == "local":
            data.pop("ip", None)
            data.pop("port", None)
        else:
            data.pop("name", None)

        saved = save_printer(config.id, data)
        return {"message": "Configuración guardada", "data": saved}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/print-test")
def print_test_ticket(
    target_type: Literal["local", "network"] = Body(...),
    identifier: str = Body(...),
    port: int = Body(9100),
):
    """Prueba de impresión directa (sin guardar config)"""
    ticket_bytes = create_test_ticket()

    if target_type == "network":
        ok, msg = send_to_network_printer(identifier, port, ticket_bytes)
    else:
        ok, msg = send_to_local_printer(identifier, ticket_bytes)

    if not ok:
        raise HTTPException(status_code=500, detail=msg)
    return {"status": "success", "message": msg}


# ==========================================
# ENDPOINT WEBSOCKET (Local Legacy)
# ==========================================
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket para conexiones LOCALES (ej: frontend en la misma red).
    La conexión Cloud va por separado en el lifespan.
    """
    await manager.connect(websocket)
    print("✅ Cliente Local conectado al WS")

    try:
        while True:
            # 1. Recibir mensaje
            data = await websocket.receive_json()
            action = data.get("action")
            payload = data.get("data", {})

            response = {}

            # 2. Procesar
            if action == "ping":
                response = {"action": "pong"}

            elif action == "print_ticket":
                ticket_bytes = generate_ticket_bytes(payload)
                response = process_print_job(
                    payload.get("printer", "caja"), ticket_bytes
                )
                response["action"] = "print_result"

            elif action == "print_comanda":
                comanda_bytes = generate_comanda_bytes(payload)
                response = process_print_job(payload.get("printer"), comanda_bytes)
                response["action"] = "print_result"

            elif action == "get_printers":
                config = load_config()
                response = {
                    "action": "printers_list",
                    "printers": config.get("printers", {}),
                }

            # 3. Responder
            await websocket.send_json(response)

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("❌ Cliente Local desconectado")
    except Exception as e:
        print(f"Error WS: {e}")
        manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn

    # Escucha en el puerto 8000
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
