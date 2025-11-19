# chat_server.py
import socket
import threading
import struct
import time

# Importar la clase PDU y las constantes
from pdu import PDU, PDU_HEADER_FORMAT, PDU_HEADER_SIZE, PDU_MIN_SIZE, MTI_ACK_RECEIPT, MTI_TEXT_MESSAGE

class ChatServer:
    
    SERVER_ID = 0 # ID fijo para el servidor
    
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.is_running = False

    def _handle_client(self, client_socket: socket.socket, addr: tuple):
        """Maneja la comunicación y el procesamiento de PDUs con un cliente."""
        print(f"[{addr}] Conexión establecida.")
        
        try:
            while True:
                # 1. Leer el encabezado mínimo para obtener la longitud
                # NOTA: PDU_MIN_SIZE ahora incluye el campo de 16 bytes del nombre.
                header_and_some = client_socket.recv(PDU_MIN_SIZE)
                
                if not header_and_some:
                    break
                
                # Desempaquetamos solo el inicio del encabezado para obtener payload_len (el 2do campo)
                # Para esto, necesitamos el formato sin el nombre y el checksum para saber dónde está el payload_len
                # El formato de los primeros campos es: MTI(B), Length(H), SenderID(I)
                
                # Desempaquetar el MTI, Length y SenderID para obtener payload_len
                # Usamos el formato de los primeros 7 bytes
                try:
                    # MTI (1B), Length (2B), SenderID (4B) = 7 bytes
                    temp_format = "!BHI" 
                    mti, payload_len, sender_id = struct.unpack(temp_format, header_and_some[:struct.calcsize(temp_format)])
                except struct.error:
                    print(f"[{addr}] Error al desempaquetar el encabezado inicial.")
                    break

                # 2. Leer los bytes restantes (Payload + Checksum)
                bytes_to_read = payload_len + (PDU_MIN_SIZE - struct.calcsize(temp_format)) # Lo que falta del header (nombre y checksum) + payload
                remaining_data = client_socket.recv(bytes_to_read)
                
                pdu_completa = header_and_some + remaining_data

                # 3. Desempaquetar, verificar Checksum y procesar
                try:
                    pdu_recibida = PDU.unpack(pdu_completa)
                    
                    # Usamos el nombre del remitente
                    print(f"\n[RX OK] De '{pdu_recibida.sender_name}' (ID {pdu_recibida.sender_id}):")
                    print(f"  Mensaje: {pdu_recibida.payload}")
                    
                    # Generar y enviar respuesta ACK
                    ack_payload = f"ACK recibido de '{pdu_recibida.sender_name}' para MTI {pdu_recibida.mti}"
                    # El servidor NO necesita un nombre, usamos una cadena vacía o "SERVER"
                    ack_pdu = PDU(MTI_ACK_RECEIPT, self.SERVER_ID, "SERVER", ack_payload) 
                    client_socket.sendall(ack_pdu.pack())
                    
                except ValueError as e:
                    print(f"[ERROR PDU] Error de integridad o formato: {e}")
                    break

        except Exception as e:
            print(f"[{addr}] Excepción: {e}")
        finally:
            print(f"[{addr}] Conexión cerrada.")
            client_socket.close()

    def start(self):
        """Inicializa y ejecuta el servidor."""
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        self.is_running = True
        print(f"[*] Servidor iniciado en {self.host}:{self.port}")

        while self.is_running:
            try:
                client_socket, addr = self.server_socket.accept()
                client_handler = threading.Thread(target=self._handle_client, args=(client_socket, addr))
                client_handler.daemon = True
                client_handler.start()
            except socket.error:
                if self.is_running:
                    print("[*] Error de socket al aceptar conexión.")
            except KeyboardInterrupt:
                break
                
    def stop(self):
        """Detiene el servidor."""
        self.is_running = False
        self.server_socket.close()
        print("[*] Servidor detenido.")

if __name__ == '__main__':
    HOST = '127.0.0.1' 
    PORT = 9999
    
    server = ChatServer(HOST, PORT)
    try:
        server.start()
    except KeyboardInterrupt:
        server.stop()
