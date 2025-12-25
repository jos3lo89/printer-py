import socket
from typing import List

import win32print


def get_local_printers() -> List[dict]:
    """Obtiene impresoras USB/Locales instaladas en Windows"""
    lista = []
    try:
        # Enumerar impresoras locales y conexiones
        flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
        printers = win32print.EnumPrinters(flags)

        for p_flags, description, name, comment in printers:
            lista.append(
                {
                    "type": "local",
                    "name": name,
                    "detail": description if description else "Impresora Local USB",
                    "ip": None,
                    "port": None,
                }
            )
    except Exception as e:
        print(f"Error escaneando locales: {e}")

    return lista


def scan_network_printers(base_ip: str = "192.168.18.", port: int = 9100) -> List[dict]:
    """Escanea la red buscando puertos 9100 abiertos"""
    impresoras = []

    # Timeout bajo para que el escaneo no sea eterno
    socket.setdefaulttimeout(0.1)

    # Escaneamos del 1 al 254
    for i in range(1, 255):
        ip = f"{base_ip}{i}"
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            result = sock.connect_ex((ip, port))
            sock.close()

            if result == 0:
                impresoras.append(
                    {
                        "type": "network",
                        "name": f"Impresora IP {ip}",
                        "detail": f"Puerto {port} abierto",
                        "ip": ip,
                        "port": port,
                    }
                )
        except:
            pass

    return impresoras
