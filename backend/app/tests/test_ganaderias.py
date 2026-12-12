"""Tests de ganaderías e invitaciones."""
from app.tests.conftest import token_de_enlace
import pytest


def test_crear_ganaderia(client, usuario_y_token):
    _, _, headers = usuario_y_token
    resp = client.post("/ganaderias/", json={"nombre": "Finca La Sierra"}, headers=headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["nombre"] == "Finca La Sierra"
    assert "id" in data


def test_listar_ganaderias(client, usuario_y_token, ganaderia):
    _, _, headers = usuario_y_token
    resp = client.get("/ganaderias/", headers=headers)
    assert resp.status_code == 200
    ids = [g["id"] for g in resp.json()]
    assert ganaderia["id"] in ids


def test_crear_y_listar_invitacion(client, usuario_y_token, ganaderia):
    _, _, headers = usuario_y_token
    gid = ganaderia["id"]

    resp = client.post(f"/ganaderias/{gid}/invitaciones", headers=headers)
    assert resp.status_code == 200
    inv = resp.json()
    assert inv["estado"] == "activa"
    assert "token" in inv

    resp2 = client.get(f"/ganaderias/{gid}/invitaciones", headers=headers)
    assert resp2.status_code == 200
    tokens = [i["token"] for i in resp2.json()]
    assert inv["token"] in tokens


def test_revocar_invitacion(client, usuario_y_token, ganaderia):
    _, _, headers = usuario_y_token
    gid = ganaderia["id"]

    inv = client.post(f"/ganaderias/{gid}/invitaciones", headers=headers).json()
    resp = client.delete(f"/ganaderias/{gid}/invitaciones/{inv['id']}", headers=headers)
    assert resp.status_code == 204


def test_acceso_denegado_sin_pertenencia(client, ganaderia, bandeja):
    """Un usuario nuevo no puede ver una ganadería ajena."""
    # Registrar otro usuario y confirmar su email
    client.post("/auth/register", json={
        "nombre": "Otro",
        "email": "otro@test.es",
        "password": "12345678",
    })
    client.post("/auth/verificar-email", json={"token": token_de_enlace(bandeja[-1])})
    token_otro = client.post("/auth/login", json={
        "email": "otro@test.es",
        "password": "12345678",
    }).json()["access_token"]
    headers_otro = {"Authorization": f"Bearer {token_otro}"}

    resp = client.get(f"/ganaderias/{ganaderia['id']}", headers=headers_otro)
    assert resp.status_code == 403


# ─── Una ganadería administrada por especie ────────────────────────────────

def test_solo_se_administra_una_ganaderia_por_especie(client, usuario_y_token):
    headers = usuario_y_token[2]
    assert client.post("/ganaderias/", json={"nombre": "Vacas", "tipo": "bovino"}, headers=headers).status_code == 201
    resp = client.post("/ganaderias/", json={"nombre": "Más vacas", "tipo": "bovino"}, headers=headers)
    assert resp.status_code == 409 and "Vacas" in resp.json()["detail"]
    # De la otra especie sí
    assert client.post("/ganaderias/", json={"nombre": "Caballos", "tipo": "equino"}, headers=headers).status_code == 201
    assert client.post("/ganaderias/", json={"nombre": "Más caballos", "tipo": "equino"},
                       headers=headers).status_code == 409


def test_se_puede_ser_miembro_de_otras_de_la_misma_especie(client, usuario_y_token, bandeja):
    """El admin de una ganadería de bovino puede unirse por invitación a otras de bovino."""
    from app.tests.test_roles import _nuevo_usuario
    headers = usuario_y_token[2]
    assert client.post("/ganaderias/", json={"nombre": "Mía", "tipo": "bovino"}, headers=headers).status_code == 201

    _, headers_otro = _nuevo_usuario(client, bandeja)
    otra = client.post("/ganaderias/", json={"nombre": "Del vecino", "tipo": "bovino"}, headers=headers_otro).json()
    inv = client.post(f"/ganaderias/{otra['id']}/invitaciones", headers=headers_otro).json()
    assert client.post("/auth/invitacion/usar", json={"token": inv["token"]}, headers=headers).status_code == 200

    roles = {g["nombre"]: g["mi_rol"] for g in client.get("/ganaderias/", headers=headers).json()}
    assert roles == {"Mía": "admin", "Del vecino": "lector"}
    # Subirle a colaborador también está permitido
    yo = client.get("/auth/me", headers=headers).json()["id"]
    assert client.patch(f"/ganaderias/{otra['id']}/usuarios/{yo}", json={"rol": "colaborador"},
                        headers=headers_otro).status_code == 200
