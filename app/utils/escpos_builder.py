import datetime

class EscPosBuilder:
    def __init__(self):
        # Comandos ESC/POS estándar (basados en manual 3nStar)
        self.ESC = b'\x1b'
        self.GS = b'\x1d'
        self.buffer = bytearray()
        self.reset()

    def reset(self):
        self.buffer = bytearray()
        self.buffer += self.ESC + b'@' # Inicializar impresora

    def text(self, txt: str):
        # Codificamos a CP850 o UTF-8 (depende de la config interna, probamos CP850 para tildes básicas)
        try:
            self.buffer += txt.encode('cp850')
        except:
            self.buffer += txt.encode('utf-8')

    def align_center(self):
        self.buffer += self.ESC + b'a' + b'\x01'

    def align_left(self):
        self.buffer += self.ESC + b'a' + b'\x00'
    
    def align_right(self):
        self.buffer += self.ESC + b'a' + b'\x02'

    def bold(self, on: bool = True):
        val = b'\x01' if on else b'\x00'
        self.buffer += self.ESC + b'E' + val

    def feed(self, n: int = 1):
        self.buffer += self.ESC + b'd' + bytes([n])

    def cut(self):
        self.buffer += self.GS + b'V' + b'\x42' + b'\x00' # Cortar papel

    def get_bytes(self) -> bytes:
        return bytes(self.buffer)

def create_test_ticket() -> bytes:
    """Crea un ticket de venta falso para pruebas"""
    p = EscPosBuilder()
    
    # --- Encabezado ---
    p.align_center()
    p.bold(True)
    p.text("HELADERIA EL GUSTITO\n")
    p.bold(False)
    p.text("Av. Principal 123, Andahuaylas\n")
    p.text("RUC: 20123456789\n")
    p.text("--------------------------------\n")
    
    # --- Datos Venta ---
    p.align_left()
    fecha = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    p.text(f"Fecha: {fecha}\n")
    p.text("Ticket: #F001-000234\n")
    p.text("Cliente: Publico General\n")
    p.text("--------------------------------\n")
    
    # --- Items (Simulando columnas con espacios) ---
    # En papel de 80mm entran aprox 48 caracteres (Font A)
    # Formato: Cant x Producto ....... Total
    p.bold(True)
    p.text("CANT  DESCRIPCION          TOTAL\n")
    p.bold(False)
    
    items = [
        ("2", "Helado Fresa (Copa)", "12.00"),
        ("1", "Agua Mineral 500ml", " 2.50"),
        ("1", "Torta Chocolate", " 8.00")
    ]
    
    for cant, desc, total in items:
        # Alineación manual simple
        linea = f"{cant:<5} {desc:<18} {total:>8}\n"
        p.text(linea)
        
    p.text("--------------------------------\n")
    
    # --- Totales ---
    p.align_right()
    p.bold(True)
    p.text("SUBTOTAL: S/ 22.50\n")
    p.text("IGV: S/  0.00\n")
    p.text("TOTAL: S/ 22.50\n")
    p.bold(False)
    
    # --- Pie ---
    p.feed(2)
    p.align_center()
    p.text("Gracias por su preferencia!\n")
    p.text("Vuelva pronto\n")
    p.feed(4) # Espacio para cortar
    p.cut()
    
    return p.get_bytes()