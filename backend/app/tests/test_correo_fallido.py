"""Si el proveedor de correo rechaza el envío, el usuario se entera en pantalla."""
import httpx
import pytest

from app.core.config import settings
from app.routers import auth
from app.services import email as email_service


@pytest.fixture()
def brevo_falla(monkeypatch):
    """Simula que Brevo rechaza todos los correos."""
    monkeypatch.setattr(auth, "enviar_email", lambda *a, **k: False)


def _registrar(client, email="fallo@herdly.es"):
    return client.post("/auth/register", json={"nombre": "Ana", "email": email, "password": "test1234"})


def test_registro_crea_la_cuenta_y_avisa(client, brevo_falla):
    resp = _registrar(client)
    assert resp.status_code == 201
    assert resp.json()["correo_enviado"] is False
    # La cuenta existe: no puede volver a registrarse, tiene que reenviar
    assert _registrar(client).status_code == 409


def test_registro_normal(client, bandeja):
    resp = _registrar(client, "bien@herdly.es")
    assert resp.status_code == 201 and resp.json()["correo_enviado"] is True
    assert len(bandeja) == 1


def test_reenviar_y_olvide_avisan_si_falla(client, brevo_falla):
    _registrar(client)
    for ruta in ("/auth/reenviar-verificacion", "/auth/olvide-password"):
        resp = client.post(ruta, json={"email": "fallo@herdly.es"})
        assert resp.status_code == 503, ruta
        assert "No hemos podido enviarte el correo" in resp.json()["detail"]


def test_email_desconocido_sigue_sin_revelarse(client, brevo_falla):
    for ruta in ("/auth/reenviar-verificacion", "/auth/olvide-password"):
        assert client.post(ruta, json={"email": "nadie@herdly.es"}).status_code == 202


def test_reenviar_cuando_vuelve_a_funcionar(client, bandeja, monkeypatch):
    monkeypatch.setattr(auth, "enviar_email", lambda *a, **k: False)
    _registrar(client)
    monkeypatch.setattr(auth, "enviar_email", email_service.enviar_email)
    assert client.post("/auth/reenviar-verificacion", json={"email": "fallo@herdly.es"}).status_code == 202
    assert len(bandeja) == 1


def _brevo(monkeypatch, status, texto):
    monkeypatch.setattr(settings, "BREVO_API_KEY", "xkeysib-prueba")
    resp = lambda *a, **k: httpx.Response(status, text=texto, request=httpx.Request("POST", email_service.BREVO_URL))
    monkeypatch.setattr(email_service.httpx, "post", resp)
    monkeypatch.setattr(email_service.httpx, "get", resp)


def test_bloqueo_de_ip_se_explica_en_el_log(monkeypatch, caplog):
    _brevo(monkeypatch, 401, '{"message":"We have detected you are using an unrecognised IP address"}')
    assert email_service.enviar_email("a@a.es", "x", "x", "x") is False
    assert email_service.comprobar_clave_brevo() is False
    assert caplog.text.count("Authorized IPs") == 2
    assert "caducado" not in caplog.text


def test_brevo_acepta(monkeypatch):
    _brevo(monkeypatch, 201, "{}")
    assert email_service.enviar_email("a@a.es", "x", "x", "x") is True
