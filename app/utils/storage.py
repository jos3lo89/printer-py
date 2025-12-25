import json
import os
from typing import Dict

CONFIG_PATH = "data/printer_config.json"


def ensure_data_dir():
    """Asegura que exista la carpeta data y el archivo json"""
    os.makedirs("data", exist_ok=True)
    if not os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "w") as f:
            json.dump({"printers": {}}, f)


def load_config() -> Dict:
    ensure_data_dir()
    try:
        with open(CONFIG_PATH, "r") as f:
            return json.load(f)
    except Exception:
        return {"printers": {}}


def save_printer(printer_id: str, data: dict):
    config = load_config()
    config["printers"][printer_id] = data

    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2)

    return config["printers"][printer_id]
