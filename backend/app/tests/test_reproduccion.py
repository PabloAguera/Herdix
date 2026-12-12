"""Tests de preñeces: una sola activa por madre."""
import pytest


@pytest.fixture()
def g(client, usuario_y_token, ganaderia):
    """Ganadería con una madre. Devuelve (url de reproducción, headers, crotal, id)."""
    gid, headers = ganaderia["id"], usuario_y_token[2]
    crotal = f"ES5{gid:06d}0001"
    assert client.post(f"/ganaderias/{gid}/animales/", headers=headers, json={
        "crotal": crotal, "nombre": "Mora", "fecha_nacimiento": "2020-01-01", "sexo": "hembra", "rol": "madre",
        "composicion_racial": {}, "ganaderia_id": gid}).status_code == 201
    return f"/ganaderias/{gid}/reproduccion/", headers, crotal, gid


def _registrar(client, g, crotal=None, ganaderia_id=None):
    url, headers, madre, gid = g
    return client.post(url, headers=headers, json={
        "ganaderia_id": ganaderia_id or gid, "crotal_madre": crotal or madre, "fecha_cubricion": "2026-03-01"})


def test_no_se_registra_dos_veces_la_misma_madre(client, g):
    assert _registrar(client, g).status_code == 201
    resp = _registrar(client, g)
    assert resp.status_code == 409
    assert "Mora ya tiene una preñez registrada" in resp.json()["detail"]
    assert len(client.get(g[0], headers=g[1]).json()) == 1
    # Otra madre sí puede
    assert _registrar(client, g, crotal="ES500000009999").status_code == 201


def test_tras_el_parto_se_puede_registrar_de_nuevo(client, g):
    prenez = _registrar(client, g).json()["id"]
    assert client.patch(f"{g[0]}{prenez}/confirmar", headers=g[1]).status_code == 200
    assert _registrar(client, g).status_code == 201


def test_tras_borrarla_se_puede_registrar_de_nuevo(client, g):
    prenez = _registrar(client, g).json()["id"]
    assert client.delete(f"{g[0]}{prenez}", headers=g[1]).status_code == 204
    assert _registrar(client, g).status_code == 201


def test_no_se_puede_escribir_en_otra_ganaderia(client, g):
    """El ganaderia_id del cuerpo debe ser el de la URL, que es donde se comprueban los permisos."""
    url, headers, crotal, gid = g
    otra = client.post("/ganaderias/", json={"nombre": "Otra", "tipo": "equino"}, headers=headers).json()["id"]
    assert _registrar(client, g, ganaderia_id=otra).status_code == 400
    compra = {"anio": 2026, "crotal_animal": crotal, "precio": "900", "ganaderia_id": otra}
    assert client.post(f"/ganaderias/{gid}/compras/", json=compra, headers=headers).status_code == 400
