"""Tests del rol de solo lectura (lector) y del cambio de rol por el admin."""
import re

import pytest

from app.main import app
from app.tests.conftest import token_de_enlace

_n = iter(range(1, 10_000))


def _nuevo_usuario(client, bandeja):
    """Registra y verifica un usuario. Devuelve (id, headers)."""
    email = f"rol{next(_n)}@herdly.es"
    resp = client.post("/auth/register", json={"nombre": "Invitado", "email": email, "password": "test1234"})
    assert resp.status_code == 201, resp.json()
    client.post("/auth/verificar-email", json={"token": token_de_enlace(bandeja[-1])})
    token = client.post("/auth/login", json={"email": email, "password": "test1234"}).json()["access_token"]
    return resp.json()["id"], {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin(usuario_y_token):
    return usuario_y_token[2]


@pytest.fixture()
def lector(client, admin, ganaderia, bandeja):
    """Usuario que se ha unido a la ganadería con un enlace de invitación."""
    uid, headers = _nuevo_usuario(client, bandeja)
    inv = client.post(f"/ganaderias/{ganaderia['id']}/invitaciones", headers=admin).json()
    resp = client.post("/auth/invitacion/usar", json={"token": inv["token"]}, headers=headers)
    assert resp.status_code == 200, resp.json()
    return uid, headers


def _mi_rol(client, gid, headers):
    return client.get(f"/ganaderias/{gid}", headers=headers).json()["mi_rol"]


def _gasto():
    return {"fecha": "2026-01-10", "categoria": "otros", "tipo": "Varios", "precio": "10"}


def test_invitado_entra_como_lector(client, ganaderia, lector):
    assert _mi_rol(client, ganaderia["id"], lector[1]) == "lector"


# Endpoints bajo /ganaderias/{id}/ que no son GET y un lector sí puede usar
PERMITIDOS_LECTOR = {("POST", "/ganaderias/{ganaderia_id}/agente/chat")}


def _endpoints_escritura():
    return sorted(
        (metodo, ruta.path)
        for ruta in app.routes
        if getattr(ruta, "methods", None) and ruta.path.startswith("/ganaderias/{ganaderia_id}")
        for metodo in ruta.methods - {"GET", "HEAD", "OPTIONS"}
        if (metodo, ruta.path) not in PERMITIDOS_LECTOR
    )


def test_lector_no_puede_escribir_en_ningun_endpoint(client, ganaderia, lector):
    """
    Recorre todas las rutas de la app: si se añade un endpoint de escritura nuevo
    y se olvida protegerlo, este test falla.
    """
    endpoints = _endpoints_escritura()
    assert len(endpoints) >= 18
    for metodo, ruta in endpoints:
        url = ruta.replace("{ganaderia_id}", str(ganaderia["id"]))
        url = re.sub(r"\{[^}]+\}", "1", url)
        resp = client.request(metodo, url, json={}, headers=lector[1])
        assert resp.status_code == 403, f"{metodo} {ruta} devolvió {resp.status_code}"


def test_lector_puede_ver_todas_las_paginas(client, ganaderia, lector):
    base = f"/ganaderias/{ganaderia['id']}"
    for ruta in ("/animales/", "/animales/historial/", "/animales/nacimientos/", "/ventas/", "/compras/",
                 "/gastos/", "/gastos/resumen", "/gastos/sugerencias", "/reproduccion/",
                 "/vacunaciones/", "/vacunaciones/sugerencias"):
        resp = client.get(base + ruta, headers=lector[1])
        assert resp.status_code == 200, f"{ruta} devolvió {resp.status_code}"


def test_lector_puede_usar_el_asistente(client, ganaderia, lector, monkeypatch):
    from types import SimpleNamespace as NS
    from app.routers import agente

    respuesta = NS(choices=[NS(finish_reason="stop", message=NS(content="Hola", tool_calls=None))])
    falso = NS(chat=NS(completions=NS(create=lambda **_: respuesta)))
    monkeypatch.setattr(agente, "_get_client", lambda: falso)
    resp = client.post(f"/ganaderias/{ganaderia['id']}/agente/chat",
                       json={"mensaje": "Hola", "historial": []}, headers=lector[1])
    assert resp.status_code == 200, resp.json()


def test_admin_asciende_y_vuelve_a_bajar(client, admin, ganaderia, lector):
    gid = ganaderia["id"]
    uid, headers = lector
    url = f"/ganaderias/{gid}/usuarios/{uid}"

    resp = client.patch(url, json={"rol": "colaborador"}, headers=admin)
    assert resp.status_code == 200, resp.json()
    assert resp.json()["rol"] == "colaborador"
    # El cambio se aplica al momento, sin volver a iniciar sesión
    assert client.post(f"/ganaderias/{gid}/gastos/", json=_gasto(), headers=headers).status_code == 201

    assert client.patch(url, json={"rol": "lector"}, headers=admin).status_code == 200
    assert _mi_rol(client, gid, headers) == "lector"
    assert client.post(f"/ganaderias/{gid}/gastos/", json=_gasto(), headers=headers).status_code == 403


def test_solo_el_admin_cambia_roles(client, admin, ganaderia, lector):
    uid, headers = lector
    url = f"/ganaderias/{ganaderia['id']}/usuarios/{uid}"
    assert client.patch(url, json={"rol": "colaborador"}, headers=headers).status_code == 403
    # Tampoco un colaborador
    client.patch(url, json={"rol": "colaborador"}, headers=admin)
    assert client.patch(url, json={"rol": "lector"}, headers=headers).status_code == 403


def test_rol_admin_no_se_asigna_ni_se_quita(client, admin, usuario_y_token, ganaderia, lector):
    base = f"/ganaderias/{ganaderia['id']}/usuarios"
    assert client.patch(f"{base}/{lector[0]}", json={"rol": "admin"}, headers=admin).status_code == 422
    admin_id = usuario_y_token[0]["id"]
    assert client.patch(f"{base}/{admin_id}", json={"rol": "lector"}, headers=admin).status_code == 403


def test_cambiar_rol_de_quien_no_es_miembro(client, admin, ganaderia, bandeja):
    uid, _ = _nuevo_usuario(client, bandeja)
    resp = client.patch(f"/ganaderias/{ganaderia['id']}/usuarios/{uid}", json={"rol": "lector"}, headers=admin)
    assert resp.status_code == 404
