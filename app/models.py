from typing import Literal, Optional

from pydantic import BaseModel


# Modelo para guardar una impresora en el JSON
class PrinterConfig(BaseModel):
    id: str  # Identificador único (ej: "caja", "cocina")
    type: Literal["local", "network"]
    name: Optional[str] = None  # Para impresoras USB (ej: "POS-80")
    ip: Optional[str] = None  # Para impresoras Red
    port: Optional[int] = 9100  # Puerto por defecto


# Modelo de respuesta del escaneo
class DiscoveredPrinter(BaseModel):
    type: Literal["local", "network"]
    name: str  # Nombre visible o IP
    detail: str  # Descripción extra (puerto o controlador)
    ip: Optional[str] = None
    port: Optional[int] = None
