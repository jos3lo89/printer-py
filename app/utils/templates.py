from app.utils.escpos_builder import EscPosBuilder


def generate_ticket_bytes(data: dict) -> bytes:
    """Genera ticket de Venta / Pre-cuenta"""
    p = EscPosBuilder()

    # --- Encabezado ---
    p.align_center()
    p.bold(True)
    p.text(f"{data.get('company_name', '')}\n")
    p.bold(False)
    p.text(f"{data.get('company_address', '')}\n")
    p.text(f"RUC: {data.get('company_ruc', '')}\n")
    p.text("--------------------------------\n")

    # --- Info Doc ---
    p.align_left()
    p.bold(True)
    # Ejemplo: TICKET DE VENTA o PRE-CUENTA
    p.text(
        f"{data.get('document_type', 'TICKET')}: {data.get('document_number', '')}\n"
    )
    p.bold(False)
    p.text(f"Fecha: {data.get('date', '')}\n")
    p.text(f"Mesa: {data.get('table', 'Sin Mesa')}\n")
    p.text(f"Orden: #{data.get('order_number', '')}\n")
    p.text("--------------------------------\n")

    # --- Items ---
    p.bold(True)
    p.text("CANT DESCRIPCION           TOTAL\n")
    p.bold(False)

    for item in data.get("items", []):
        qty = str(item.get("quantity", 0))
        desc = item.get("description", "")[:20]  # Cortar nombre largo
        total = f"{item.get('total', 0):.2f}"

        # Formato simple de columnas
        line = f"{qty:<4} {desc:<21} {total:>6}\n"
        p.text(line)

    p.text("--------------------------------\n")

    # --- Totales ---
    p.align_right()
    p.text(f"SUBTOTAL: S/ {data.get('subtotal', 0):.2f}\n")
    p.text(f"IGV:      S/ {data.get('igv', 0):.2f}\n")
    p.bold(True)
    p.text(f"TOTAL:    S/ {data.get('total', 0):.2f}\n")
    p.bold(False)

    # --- Pago (Solo si es venta final) ---
    if data.get("payment_method"):
        p.align_left()
        p.text("--------------------------------\n")
        p.text(f"PAGO: {data.get('payment_method')}\n")
        if data.get("cash_received"):
            p.text(f"Recibido: S/ {data.get('cash_received'):.2f}\n")
            p.text(f"Vuelto:   S/ {data.get('change'):.2f}\n")

    # --- Pie ---
    p.feed(2)
    p.align_center()
    p.text("Gracias por su preferencia\n")
    p.feed(4)
    p.cut()

    return p.get_bytes()


def generate_comanda_bytes(data: dict) -> bytes:
    """Genera Comanda de Cocina/Bebidas"""

    print(data)

    p = EscPosBuilder()

    # Título Grande
    p.align_center()
    p.bold(True)
    p.text(
        "COMANDA DE COCINA\n" if data.get("printer") == "cocina" else "COMANDA BAR\n"
    )
    p.feed(1)

    # Info Grande
    p.align_left()
    p.text(f"MESA: {data.get('table', '')}\n")
    p.text(f"ORDEN: #{data.get('order_number', '')}\n")
    p.bold(False)
    p.text(f"Mozo: {data.get('waiter', '')}\n")
    p.text(f"Hora: {data.get('time', '')}\n")
    p.text("================================\n")

    # Items
    for item in data.get("items", []):
        qty = item.get("quantity", 0)
        desc = item.get("description", "")

        # Cantidad y Nombre Grande
        p.bold(True)
        p.text(f"[{qty}] {desc}\n")
        p.bold(False)

        # Variantes/Notas
        if item.get("variants"):
            p.text(f"   * {item.get('variants')}\n")
        if item.get("notes"):
            p.text(f"   > NOTA: {item.get('notes')}\n")

        p.feed(1)  # Espacio entre items

    p.text("================================\n")
    p.feed(4)
    p.cut()

    return p.get_bytes()
