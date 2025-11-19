# chat_client.py
import socket
import time

# Importar la clase PDU y las constantes
from pdu import PDU, MTI_TEXT_MESSAGE, MTI_ACK_RECEIPT

class ChatClient:
    
    def __init__(self, host: str, port: int, client_id: int, client_name: str):
        # ¡Añadimos client_name!
        self.host = host
        self.port = port
        self.client_id = client_id
        self.client_name = client_name
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        
    def connect(self):
        """Establece la conexión con el servidor."""
        try:
            self.client_socket.connect((self.host, self.port))
            print(f"[*] Cliente '{self.client_name}' (ID {self.client_id}) conectado a {self.host}:{self.port}")
            return True
        except ConnectionRefusedError:
            print(f"[ERROR] Servidor en {self.host}:{self.port} no está activo.")
            return False
        except Exception as e:
            print(f"[ERROR] Fallo al conectar: {e}")
            return False

    def send_message(self, message: str):
        """Crea, empaqueta, envía un mensaje PDU y espera la respuesta ACK."""
        if not self.client_socket:
            print("[ERROR] No conectado al servidor.")
            return

        # 1. Crear y Empaquetar (Pasando el nombre ahora)
        outgoing_pdu = PDU(MTI_TEXT_MESSAGE, self.client_id, self.client_name, message)
        pdu_binaria = outgoing_pdu.pack()
        
        print(f"\n[TX] Enviando: '{message}' ({len(pdu_binaria)} bytes)")
        
        # 2. Enviar los datos
        self.client_socket.sendall(pdu_binaria)
        
        # 3. Esperar la respuesta ACK
        try:
            response_data = self.client_socket.recv(1024) 
            
            if response_data:
                ack_pdu = PDU.unpack(response_data)
                if ack_pdu.mti == MTI_ACK_RECEIPT:
                    print(f"[RX ACK] Servidor responde: {ack_pdu.payload}")
                else:
                    print(f"[RX] Mensaje inesperado (MTI: {ack_pdu.mti})")
            
        except ValueError as e:
            print(f"[ERROR] Fallo al desempaquetar ACK (puede ser tamaño incompleto o checksum): {e}")
        except Exception as e:
            print(f"[ERROR] Fallo en recepción de ACK: {e}")

    def start_chat(self):
        """Inicia el bucle de envío de mensajes interactivo."""
        if not self.connect():
            return
            
        print("\n--- INICIO DEL CHAT ---")
        print("Escribe 'salir' o 'exit' para terminar la conexión.")
        
        try:
            while True:
                message = input(f"[{self.client_name}] > ")
                
                if message.lower() in ('salir', 'exit'):
                    break
                
                if message:
                    self.send_message(message)
                
        except EOFError:
            print("\nCierre de entrada detectado.")
        except KeyboardInterrupt:
            print("\nCierre forzado por el usuario.")
        finally:
            self.close()

    def close(self):
        """Cierra la conexión."""
        self.client_socket.close()
        print(f"[*] Cliente '{self.client_name}' desconectado.")

if __name__ == '__main__':
    HOST = '127.0.0.1' 
    PORT = 9999
    
    # --- Pide el nombre al usuario ---
    client_name = input("Introduce tu nombre (máx. 16 caracteres): ").strip()
    client_name = client_name[:16] # Limita el nombre para ajustarse al protocolo

    # El ID puede ser un número aleatorio o predefinido
    CLIENT_ID = int(time.time() * 1000) % 1000000 # Un ID simple basado en tiempo
    
    # ¡Pasamos el nombre al inicializar el cliente!
    client = ChatClient(HOST, PORT, client_id=CLIENT_ID, client_name=client_name)
    client.start_chat()
