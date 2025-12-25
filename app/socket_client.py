import asyncio

import socketio

from app.utils.printer_adapter import send_to_local_printer, send_to_network_printer
from app.utils.storage import load_config
from app.utils.templates import generate_comanda_bytes, generate_ticket_bytes

SERVER_URL = "http://localhost:5000"

sio = socketio.AsyncClient()


# --- Lógica de Impresión (Reutilizada) ---
def process_print_job(payload):
    printer_key = payload.get("printer", "caja")
    print(f"📥 Recibido trabajo para: {printer_key}")

    config = load_config()
    target = config.get("printers", {}).get(printer_key)

    if not target:
        print(f"❌ Impresora {printer_key} no encontrada en config")
        return

    # Generar bytes según el tipo de acción
    action = payload.get("action_type")  # NestJS debe mandar esto

    raw_bytes = b""
    if action == "print_ticket":
        raw_bytes = generate_ticket_bytes(payload)
    elif action == "print_comanda":
        raw_bytes = generate_comanda_bytes(payload)

    # Imprimir
    if target["type"] == "network":
        send_to_network_printer(target["ip"], target.get("port", 9100), raw_bytes)
    else:
        send_to_local_printer(target.get("name"), raw_bytes)

    print("✅ Trabajo enviado a impresora")


# --- Eventos Socket.IO ---
@sio.event
async def connect():
    print("✅ Conectado al Servidor NestJS en la Nube")
    # Nos identificamos
    await sio.emit("register_printer", {"location": "local-tienda-1"})


@sio.event
async def disconnect():
    print("❌ Desconectado del servidor")


@sio.event
async def print_job(data):
    """NestJS nos mandó un trabajo"""
    # data trae: { action: 'print_ticket', data: { ... } }

    full_payload = data.get("data")
    full_payload["action_type"] = data.get("action")  # Le inyectamos la acción

    # Procesar en hilo aparte para no bloquear
    try:
        process_print_job(full_payload)
        await sio.emit("print_confirm", {"status": "ok"})
    except Exception as e:
        print(f"Error imprimiendo: {e}")


async def start_client():
    while True:
        try:
            await sio.connect(SERVER_URL)
            await sio.wait()
        except Exception as e:
            print(f"⚠️ Error de conexión: {e}. Reintentando en 5s...")
            await asyncio.sleep(5)
