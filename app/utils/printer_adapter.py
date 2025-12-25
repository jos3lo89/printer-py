import socket
import win32print

def send_to_network_printer(ip: str, port: int, data: bytes):
    """Envía bytes RAW a una IP por el puerto 9100"""
    try:
        # Socket TCP standard
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(3.0) # 3 segundos de timeout
            sock.connect((ip, port))
            sock.sendall(data)
        return True, "Enviado correctamente"
    except Exception as e:
        return False, f"Error de red: {str(e)}"

def send_to_local_printer(printer_name: str, data: bytes):
    """Envía bytes RAW a una impresora instalada en Windows (USB)"""
    try:
        # Abrir la impresora
        hPrinter = win32print.OpenPrinter(printer_name)
        try:
            # Iniciar trabajo de impresión RAW
            hJob = win32print.StartDocPrinter(hPrinter, 1, ("Test Ticket Python", None, "RAW"))
            try:
                win32print.StartPagePrinter(hPrinter)
                win32print.WritePrinter(hPrinter, data)
                win32print.EndPagePrinter(hPrinter)
            finally:
                win32print.EndDocPrinter(hPrinter)
        finally:
            win32print.ClosePrinter(hPrinter)
            
        return True, "Enviado a cola de impresión"
    except Exception as e:
        return False, f"Error USB/Win32: {str(e)}"