"""Tests del generador de crotales aleatorios: formato por especie y unicidad."""
import re

import pytest

from app.routers import animales as router_animales
from app.routers.animales import generar_crotal_aleatorio

# Mismos formatos que valida el formulario (frontend/src/lib/especieConfig.ts y CrotalInput)
REGEX_ES = re.compile(r"^ES\d{2}(0[1-9]|1[0-9])\d{8}$")
REGEX_OTROS_BOVINO = re.compile(r"^(PT|FR)\d{9,12}$")
REGEX_EQUINO = re.compile(r"^(724|250|620)\d{12}$")


# ─── Formato (sin BD) ───────────────────────────────────────────────────────

def test_formato_bovino_es():
    for _ in range(500):
        assert REGEX_ES.match(generar_crotal_aleatorio("bovino", "ES"))


@pytest.mark.parametrize("prefijo", ["PT", "FR"])
def test_formato_bovino_otros_paises(prefijo):
    for _ in range(100):
        c = generar_crotal_aleatorio("bovino", prefijo)
        assert REGEX_OTROS_BOVINO.match(c) and c.startswith(prefijo)


@pytest.mark.parametrize("prefijo", ["724", "250", "620"])
def test_formato_equino(prefijo):
    for _ in range(100):
        c = generar_crotal_aleatorio("equino", prefijo)
        assert REGEX_EQUINO.match(c) and c.startswith(prefijo)


# ─── Endpoint ───────────────────────────────────────────────────────────────

def _url(gid, prefijo=None):
    url = f"/ganaderias/{gid}/animales/crotal-aleatorio"
    return url + (f"?prefijo={prefijo}" if prefijo else "")


def test_bovino_por_defecto_es(client, ganaderia, usuario_y_token):
    resp = client.get(_url(ganaderia["id"]), headers=usuario_y_token[2])
    assert resp.status_code == 200, resp.json()
    assert REGEX_ES.match(resp.json()["crotal"])


def test_equino_por_defecto_724(client, usuario_y_token):
    headers = usuario_y_token[2]
    gid = client.post("/ganaderias/", json={"nombre": "Yeguada", "tipo": "equino"}, headers=headers).json()["id"]
    resp = client.get(_url(gid), headers=headers)
    assert resp.status_code == 200, resp.json()
    assert REGEX_EQUINO.match(resp.json()["crotal"]) and resp.json()["crotal"].startswith("724")
    assert REGEX_EQUINO.match(client.get(_url(gid, "250"), headers=headers).json()["crotal"])


def test_prefijo_de_otra_especie_no_vale(client, ganaderia, usuario_y_token):
    resp = client.get(_url(ganaderia["id"], "724"), headers=usuario_y_token[2])
    assert resp.status_code == 400


def _alta(client, gid, headers, crotal):
    resp = client.post(f"/ganaderias/{gid}/animales/", headers=headers, json={
        "crotal": crotal, "nombre": "Mora", "fecha_nacimiento": "2020-01-01", "sexo": "hembra",
        "rol": "madre", "composicion_racial": {}, "ganaderia_id": gid})
    assert resp.status_code == 201, resp.json()


def test_no_repite_crotal_del_censo_ni_del_historico(client, ganaderia, usuario_y_token, monkeypatch):
    """Si el candidato ya existe (en el censo o vendido), genera otro."""
    gid, headers = ganaderia["id"], usuario_y_token[2]
    en_censo, vendido, libre = "ES120300000001", "ES120300000002", "ES120300000003"
    _alta(client, gid, headers, en_censo)
    _alta(client, gid, headers, vendido)
    salida = {"crotal": vendido, "fecha_salida": "2026-05-01", "motivo_salida": "muerte natural"}
    assert client.post(f"/ganaderias/{gid}/animales/{vendido}/salida",
                       headers=headers, json=salida).status_code == 200

    candidatos = iter([en_censo, vendido, libre])
    monkeypatch.setattr(router_animales, "generar_crotal_aleatorio", lambda *_: next(candidatos))
    resp = client.get(_url(gid), headers=headers)
    assert resp.json()["crotal"] == libre


def test_no_repite_crotal_de_un_padre_externo(client, ganaderia, usuario_y_token, monkeypatch):
    """Un crotal que solo aparece como padre de otro animal tampoco se reutiliza."""
    gid, headers = ganaderia["id"], usuario_y_token[2]
    padre, libre = "ES120300000010", "ES120300000011"
    resp = client.post(f"/ganaderias/{gid}/animales/", headers=headers, json={
        "crotal": "ES120300000012", "fecha_nacimiento": "2024-01-01", "sexo": "macho", "rol": "recría",
        "composicion_racial": {}, "ganaderia_id": gid, "padre_crotal": padre})
    assert resp.status_code == 201, resp.json()

    candidatos = iter([padre, libre])
    monkeypatch.setattr(router_animales, "generar_crotal_aleatorio", lambda *_: next(candidatos))
    assert client.get(_url(gid), headers=headers).json()["crotal"] == libre


def test_lector_no_puede_generar(client, ganaderia, usuario_y_token, bandeja):
    from app.tests.test_roles import _nuevo_usuario
    _, headers = _nuevo_usuario(client, bandeja)
    inv = client.post(f"/ganaderias/{ganaderia['id']}/invitaciones", headers=usuario_y_token[2]).json()
    client.post("/auth/invitacion/usar", json={"token": inv["token"]}, headers=headers)
    assert client.get(_url(ganaderia["id"]), headers=headers).status_code == 403


# ─── Crotal manual que coincide con uno generado ────────────────────────────

from app.models.crotal_generado import CrotalGenerado  # noqa: E402
from app.tests.conftest import TestingSessionLocal  # noqa: E402


def _generar(client, gid, headers):
    resp = client.get(_url(gid), headers=headers)
    assert resp.status_code == 200, resp.json()
    return resp.json()["crotal"]


def _crear(client, gid, headers, crotal, nombre="Mora", **extra):
    return client.post(f"/ganaderias/{gid}/animales/", headers=headers, json={
        "crotal": crotal, "nombre": nombre, "fecha_nacimiento": "2020-01-01", "sexo": "hembra",
        "rol": "madre", "composicion_racial": {}, "ganaderia_id": gid, **extra})


def _censo(client, gid, headers):
    return {a["nombre"]: a for a in client.get(f"/ganaderias/{gid}/animales/", headers=headers).json()}


def test_el_crotal_generado_queda_reservado(client, ganaderia, usuario_y_token):
    crotal = _generar(client, ganaderia["id"], usuario_y_token[2])
    db = TestingSessionLocal()
    try:
        assert db.get(CrotalGenerado, crotal) is not None
    finally:
        db.close()


def test_usar_el_crotal_recien_generado_no_cambia_nada(client, ganaderia, usuario_y_token):
    gid, headers = ganaderia["id"], usuario_y_token[2]
    crotal = _generar(client, gid, headers)
    assert _crear(client, gid, headers, crotal).status_code == 201
    assert _censo(client, gid, headers)["Mora"]["crotal"] == crotal


def test_manual_sobre_generado_del_censo_renombra_el_antiguo(client, ganaderia, usuario_y_token):
    """El crotal real tiene prioridad: el animal con el generado recibe otro y sus referencias le siguen."""
    gid, headers = ganaderia["id"], usuario_y_token[2]
    generado = _generar(client, gid, headers)
    assert _crear(client, gid, headers, generado, nombre="Mora").status_code == 201
    assert _crear(client, gid, headers, "ES120300009001", nombre="Cría", madre_crotal=generado,
                  sexo="macho", rol="recría").status_code == 201
    assert client.post(f"/ganaderias/{gid}/vacunaciones/", headers=headers,
                       json={"crotales": [generado], "vacuna": "Lengua azul", "fecha": "2026-03-01"}
                       ).status_code in (200, 201)

    # Llega un animal con ese mismo número como crotal real
    resp = _crear(client, gid, headers, generado, nombre="Real")
    assert resp.status_code == 201, resp.json()

    censo = _censo(client, gid, headers)
    assert censo["Real"]["crotal"] == generado
    nuevo = censo["Mora"]["crotal"]
    assert nuevo != generado and REGEX_ES.match(nuevo)
    assert censo["Cría"]["madre_crotal"] == nuevo
    vacunas = client.get(f"/ganaderias/{gid}/vacunaciones/", headers=headers).json()
    assert [v["crotal_animal"] for v in vacunas] == [nuevo]
    assert "crotal_generado" not in censo["Mora"]  # dato interno, no se envía a la app

    # El número real ya no cuenta como generado: otro alta con él es un error de verdad
    assert _crear(client, gid, headers, generado, nombre="Otra").status_code == 409


def test_manual_sobre_generado_dado_de_baja_renombra_la_baja(client, ganaderia, usuario_y_token):
    gid, headers = ganaderia["id"], usuario_y_token[2]
    generado = _generar(client, gid, headers)
    assert _crear(client, gid, headers, generado, nombre="Vendida").status_code == 201
    salida = {"crotal": generado, "fecha_salida": "2026-05-01", "motivo_salida": "venta", "precio": "900"}
    assert client.post(f"/ganaderias/{gid}/animales/{generado}/salida",
                       headers=headers, json=salida).status_code == 200

    assert _crear(client, gid, headers, generado, nombre="Real").status_code == 201

    bajas = client.get(f"/ganaderias/{gid}/animales/historial/", headers=headers).json()
    nuevo = bajas[0]["crotal"]
    assert nuevo != generado and bajas[0]["nombre"] == "Vendida"
    ventas = client.get(f"/ganaderias/{gid}/ventas/", headers=headers).json()
    assert [v["crotal_animal"] for v in ventas] == [nuevo]
    # Deshacer la baja sigue funcionando con el crotal nuevo
    assert client.delete(f"/ganaderias/{gid}/animales/historial/{bajas[0]['id']}", headers=headers).json() == {
        "devuelto_al_censo": True}


def test_crotal_real_en_un_censo_no_se_reutiliza(client, ganaderia, usuario_y_token):
    gid, headers = ganaderia["id"], usuario_y_token[2]
    real = "ES120300009100"
    assert _crear(client, gid, headers, real, nombre="Lucera").status_code == 201
    resp = _crear(client, gid, headers, real, nombre="Nueva")
    assert resp.status_code == 409 and "Lucera" in resp.json()["detail"]


def test_nacimiento_con_crotal_de_un_generado(client, ganaderia, usuario_y_token):
    gid, headers = ganaderia["id"], usuario_y_token[2]
    madre = "ES120300009200"
    assert _crear(client, gid, headers, madre, nombre="Madre").status_code == 201
    generado = _generar(client, gid, headers)
    assert _crear(client, gid, headers, generado, nombre="Mora").status_code == 201

    resp = client.post(f"/ganaderias/{gid}/animales/nacimientos/", headers=headers, json={
        "anio": 2026, "fecha_exacta": "2026-04-01", "crotal_animal": generado, "crotal_madre": madre,
        "sexo": "macho", "ganaderia_id": gid})
    assert resp.status_code == 201, resp.json()

    censo = {a["crotal"]: a for a in client.get(f"/ganaderias/{gid}/animales/", headers=headers).json()}
    assert censo[generado]["madre_crotal"] == madre  # la cría tiene el número real
    assert any(a["nombre"] == "Mora" and c != generado for c, a in censo.items())


def test_cambiar_crotal_a_uno_generado_en_uso(client, ganaderia, usuario_y_token):
    gid, headers = ganaderia["id"], usuario_y_token[2]
    generado = _generar(client, gid, headers)
    assert _crear(client, gid, headers, generado, nombre="Mora").status_code == 201
    assert _crear(client, gid, headers, None, nombre="Provisional").status_code == 201
    prov = _censo(client, gid, headers)["Provisional"]["crotal"]

    resp = client.patch(f"/ganaderias/{gid}/animales/{prov}/crotal", headers=headers,
                        json={"nuevo_crotal": generado})
    assert resp.status_code == 200, resp.json()
    censo = _censo(client, gid, headers)
    assert censo["Provisional"]["crotal"] == generado
    assert censo["Mora"]["crotal"] not in (generado, prov)


def test_un_generado_de_otra_ganaderia_no_se_toca(client, ganaderia, usuario_y_token, bandeja):
    """Cada ganadería tiene sus crotales: el número real en B no renombra el generado de A."""
    gid_a, headers_a = ganaderia["id"], usuario_y_token[2]
    generado = _generar(client, gid_a, headers_a)
    assert _crear(client, gid_a, headers_a, generado, nombre="Mora").status_code == 201

    from app.tests.test_roles import _nuevo_usuario
    _, headers_b = _nuevo_usuario(client, bandeja)
    gid_b = client.post("/ganaderias/", json={"nombre": "Otra"}, headers=headers_b).json()["id"]
    assert _crear(client, gid_b, headers_b, generado, nombre="Real").status_code == 201

    assert _censo(client, gid_a, headers_a)["Mora"]["crotal"] == generado
    assert _censo(client, gid_b, headers_b)["Real"]["crotal"] == generado
