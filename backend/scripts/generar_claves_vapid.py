"""
Genera el par de claves VAPID para las notificaciones push.

Uso (una sola vez):  python scripts/generar_claves_vapid.py
Copia las dos líneas en las variables de entorno del backend en Render
(y en tu .env para probar en local). No las subas a git: la privada es secreta.
Si se cambian, los dispositivos que ya tenían las notificaciones activadas
tendrán que volver a activarlas.
"""
import base64

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid


def b64(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode()


v = Vapid()
v.generate_keys()
privada = v.private_key.private_numbers().private_value.to_bytes(32, "big")
publica = v.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
print(f"VAPID_PUBLIC_KEY={b64(publica)}")
print(f"VAPID_PRIVATE_KEY={b64(privada)}")
