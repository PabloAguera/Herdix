"""Tests de las observaciones de cada animal."""
import pytest

from app.routers.agente import _detalle_animal

TEXTO = "12/03/2026 vacunada de lengua azul\nCojea un poco"


@pytest.fixture()
def animal(client, usuario_y_token, ganaderia):
    gid, headers = ganaderia["id"], usuario_y_token[2]
    crotal = f"ES6{gid:06d}0001"
    resp = client.post(f"/ganaderias/{gid}/animales/", headers=headers, json={
        "crotal": crotal, "nombre": "Mora", "fecha_nacimiento": "2022-01-01", "sexo": "hembra", "rol": "madre",
        "composicion_racial": {}, "ganaderia_id": gid})
    assert resp.status_code == 201 and resp.json()["observaciones"] is None
    return f"/ganaderias/{gid}/animales/{crotal}", headers, crotal, gid


def _guardar(client, animal, texto):
    return client.patch(animal[0], json={"observaciones": texto}, headers=animal[1])


def test_guardar_y_borrar(client, animal):
    assert _guardar(client, animal, f"  {TEXTO}\n ").json()["observaciones"] == TEXTO
    assert client.get(animal[0], headers=animal[1]).json()["observaciones"] == TEXTO
    assert _guardar(client, animal, "  ").json()["observaciones"] is None


def test_editar_otro_campo_no_las_borra(client, animal):
    _guardar(client, animal, TEXTO)
    resp = client.patch(animal[0], json={"nombre": "Morita"}, headers=animal[1]).json()
    assert (resp["nombre"], resp["observaciones"]) == ("Morita", TEXTO)


def test_limite_de_longitud(client, animal):
    assert _guardar(client, animal, "a" * 2000).status_code == 200
    assert _guardar(client, animal, "a" * 2001).status_code == 422


def test_pasan_al_historial_y_las_ve_el_asistente(client, db, animal):
    url, headers, crotal, gid = animal
    _guardar(client, animal, TEXTO)
    assert _detalle_animal(db, gid, {"crotal": crotal})["observaciones"] == TEXTO
    client.post(f"{url}/salida", headers=headers, json={
        "crotal": crotal, "fecha_salida": "2026-08-01", "motivo_salida": "venta", "precio": "900", "notas": "Feria"})
    h = client.get(f"/ganaderias/{gid}/animales/historial/", headers=headers).json()[0]
    assert (h["observaciones"], h["notas"]) == (TEXTO, "Feria")
    db.expire_all()
    assert _detalle_animal(db, gid, {"crotal": crotal})["observaciones"] == TEXTO
