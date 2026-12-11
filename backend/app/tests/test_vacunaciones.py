"""Tests de la página de vacunación."""
import pytest

from app.routers.agente import _listar_vacunaciones


@pytest.fixture()
def g(client, usuario_y_token, ganaderia):
    gid, headers = ganaderia["id"], usuario_y_token[2]
    base = f"/ganaderias/{gid}"
    crotales = [f"ES3{gid:06d}000{i}" for i in range(3)]
    for i, c in enumerate(crotales):
        assert client.post(f"{base}/animales/", headers=headers, json={
            "crotal": c, "nombre": ["Mora", "Lucera", None][i], "fecha_nacimiento": "2022-01-01", "sexo": "hembra",
            "rol": "madre", "composicion_racial": {}, "ganaderia_id": gid}).status_code == 201
    return base, headers, crotales, gid


def _vacunar(client, g, crotales, vacuna="Lengua azul", fecha="2026-03-10"):
    base, headers, _, _ = g
    return client.post(f"{base}/vacunaciones/", headers=headers, json={"crotales": crotales, "vacuna": vacuna, "fecha": fecha})


def _listar(client, g, **params):
    return client.get(f"{g[0]}/vacunaciones/", params=params, headers=g[1]).json()


def test_varios_animales_una_fila_cada_uno(client, g):
    resp = _vacunar(client, g, g[2])
    assert resp.status_code == 201, resp.json()
    filas = _listar(client, g, anio=2026)
    assert len(filas) == 3
    assert {f["nombre_animal"] for f in filas} == {"Mora", "Lucera", None}
    assert _listar(client, g, anio=2025) == []


def test_mismo_animal_varias_veces_en_el_ano(client, g):
    mora = g[2][:1]
    _vacunar(client, g, mora, "Lengua azul", "2026-03-10")
    _vacunar(client, g, mora, "lengua  azul", "2026-04-10")  # recuerdo, escrito distinto
    _vacunar(client, g, mora, "Ivermectina", "2026-04-10")
    filas = _listar(client, g, anio=2026)
    assert [(f["fecha"], f["vacuna"]) for f in filas] == [
        ("2026-04-10", "Ivermectina"), ("2026-04-10", "Lengua azul"), ("2026-03-10", "Lengua azul")]
    assert client.get(f"{g[0]}/vacunaciones/sugerencias", headers=g[1]).json() == ["Lengua azul", "Ivermectina"]


def test_validaciones_todo_o_nada(client, g):
    assert _vacunar(client, g, [*g[2], "ES000000000000"]).status_code == 404
    resp = _vacunar(client, g, g[2], fecha="2021-12-31")
    assert resp.status_code == 400 and "Mora" in resp.json()["detail"]
    assert _vacunar(client, g, g[2], vacuna="   ").status_code == 422
    assert _vacunar(client, g, []).status_code == 422
    assert _listar(client, g) == []


def test_borrar(client, g):
    fila = _vacunar(client, g, g[2][:1]).json()[0]
    url = f"{g[0]}/vacunaciones/{fila['id']}"
    assert client.delete(url, headers=g[1]).status_code == 204
    assert client.delete(url, headers=g[1]).status_code == 404
    assert _listar(client, g) == []


def test_sigue_al_animal(client, g):
    """Si cambia el crotal o el animal sale del censo, sus vacunas siguen con su nombre."""
    base, headers, crotales, _ = g
    _vacunar(client, g, crotales[:1])
    client.patch(f"{base}/animales/{crotales[0]}/crotal", json={"nuevo_crotal": "ES399999999999"}, headers=headers)
    client.post(f"{base}/animales/ES399999999999/salida", headers=headers, json={
        "crotal": "ES399999999999", "fecha_salida": "2026-06-01", "motivo_salida": "venta", "precio": "900"})
    assert [(f["crotal_animal"], f["nombre_animal"]) for f in _listar(client, g)] == [("ES399999999999", "Mora")]


def test_asistente(client, db, g):
    _vacunar(client, g, g[2][:2], "Lengua azul")
    _vacunar(client, g, g[2][:1], "Ivermectina", "2025-05-01")
    db.expire_all()
    assert _listar_vacunaciones(db, g[3], {"animal": "mora"})["total"] == 2
    assert _listar_vacunaciones(db, g[3], {"vacuna": "lengua", "anio": 2026})["total"] == 2
