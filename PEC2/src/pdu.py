# pdu_protocol.py
import struct
from typing import ClassVar

# --- Constantes del Protocolo ---
# ¡IMPORTANTE! Hemos añadido '16s' (16 bytes de string) para el nombre
PDU_HEADER_FORMAT: ClassVar[str] = "!BHI16s"  # MTI(1B), Length(2B), SenderID(4B), SenderName(16B)
PDU_HEADER_SIZE: ClassVar[int] = struct.calcsize(PDU_HEADER_FORMAT)
CHECKSUM_FORMAT: ClassVar[str] = "B"      # Checksum (1 byte/uint8)
PDU_MIN_SIZE: ClassVar[int] = PDU_HEADER_SIZE + struct.calcsize(CHECKSUM_FORMAT)

# Tipos de Mensaje (MTI)
MTI_TEXT_MESSAGE: ClassVar[int] = 0x01
MTI_ACK_RECEIPT: ClassVar[int] = 0x02

class PDU:
    """
    Clase que maneja la serialización/deserialización binaria de la PDU.
    """
    
    # Hemos añadido sender_name al __init__
    def __init__(self, mti: int, sender_id: int, sender_name: str, payload: str = ""):
        self.mti = mti
        self.sender_id = sender_id
        self.sender_name = sender_name
        self.payload = payload
        self.payload_bytes = payload.encode('utf-8') 
        self.payload_len = len(self.payload_bytes)
        self.checksum = 0
        
    def pack(self) -> bytes:
        """Empaqueta la PDU en bytes, calculando el checksum."""
        
        # Rellenar el nombre a 16 bytes y codificarlo
        name_padded = self.sender_name.ljust(16, '\0')[:16] # Asegura 16 bytes y rellena con null byte
        name_bytes = name_padded.encode('ascii')
        
        # 1. Empaquetar el encabezado, incluyendo el nombre
        header = struct.pack(PDU_HEADER_FORMAT, self.mti, self.payload_len, self.sender_id, name_bytes)
        data_for_checksum = header + self.payload_bytes
        
        # 2. Lógica del Checksum XOR
        checksum = 0
        for byte in data_for_checksum:
            checksum ^= byte
        self.checksum = checksum & 0xFF
        
        # 3. Construir la PDU final
        final_pdu = data_for_checksum + struct.pack(CHECKSUM_FORMAT, self.checksum)
        return final_pdu

    @classmethod
    def unpack(cls, pdu_completa: bytes) -> 'PDU':
        """Desempaqueta los bytes en una PDU, verificando la integridad."""
        if len(pdu_completa) < PDU_MIN_SIZE:
            raise ValueError("PDU incompleta o demasiado corta.")

        received_checksum = pdu_completa[-1]
        data_without_checksum = pdu_completa[:-1]

        # Lógica de verificación del Checksum XOR
        calculated_checksum = 0
        for byte in data_without_checksum:
            calculated_checksum ^= byte
        calculated_checksum &= 0xFF

        if received_checksum != calculated_checksum:
            raise ValueError(f"Error de Checksum. Esperado: {calculated_checksum}, Recibido: {received_checksum}")
            
        # 1. Desempaquetar encabezado (ahora con 4 campos)
        header = data_without_checksum[:PDU_HEADER_SIZE]
        # Nota: El 4to valor desempaquetado es el nombre en bytes
        mti, payload_len, sender_id, name_bytes_padded = struct.unpack(PDU_HEADER_FORMAT, header)
        
        # 2. Decodificar el nombre y limpiar el relleno ('\0')
        sender_name = name_bytes_padded.decode('ascii').strip('\x00')

        # 3. Extraer payload
        start_payload = PDU_HEADER_SIZE
        end_payload = start_payload + payload_len
        
        if end_payload != len(data_without_checksum):
            raise ValueError("Longitud de payload inconsistente.")
            
        payload_bytes = data_without_checksum[start_payload:end_payload]
        payload_str = payload_bytes.decode('utf-8')
        
        # 4. Crear instancia (ahora requiere el nombre)
        instance = cls(mti, sender_id, sender_name, payload_str)
        instance.checksum = received_checksum 
        return instance

    def __str__(self):
        """Representación amigable para impresión."""
        mti_name = "TEXT_MESSAGE" if self.mti == MTI_TEXT_MESSAGE else f"MTI_{self.mti}"
        return (
            f"<PDU: MTI={mti_name} | Name={self.sender_name} (ID:{self.sender_id}) | "
            f"Len={self.payload_len} | Payload='{self.payload[:30]}...' | Checksum=0x{self.checksum:02x}>"
        )
