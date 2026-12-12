"""Un mismo animal puede salir y volver: recompra, nueva venta y paso entre ganaderías."""
import pytest

from app.tests.test_roles import _nuevo_usuario


@pytest.fixture()
def g(client, usuario_y_token, ganaderia):
    gid = ganaderia["id"]
    return f"/ganaderias/{gid}", usuario_y_token[2], gid, f"ES6{gid:06d}0001"


def _alta(client, base, headers, gid, crotal, nombre="Mora"):
    return client.post(f"{base}/animales/", headers=headers, json={
        "crotal": crotal, "nombre": nombre, "fecha_nacimiento": "2020-01-01", "sexo": "hembra",
        "rol": "madre", "composicion_racial": {}, "ganaderia_id": gid})


def _comprar(client, base, headers, gid, crotal, fecha, precio, nombre="Mora"):
    """Como la página Compras: alta en el censo + registro de la compra."""
    resp = _alta(client, base, headers, gid, crotal, nombre)
    assert resp.status_code == 201, resp.json()
    resp = client.post(f"{base}/compras/", headers=headers, json={
        "anio": int(fecha[:4]), "fecha_exacta": fecha, "crotal_animal": crotal,
        "ganaderia_id": gid, "precio": precio, "vendedor": "Feria"})
    assert resp.status_code == 201, resp.json()
    return resp.json()["id"]


def _vender(client, base, headers, crotal, fecha, precio):
    resp = client.post(f"{base}/animales/{crotal}/salida", headers=headers, json={
        "crotal": crotal, "fecha_salida": fecha, "motivo_salida": "venta", "precio": precio})
    assert resp.status_code == 200, resp.json()
    return resp.json()["id"]


def _get(client, base, headers, ruta):
    return client.get(base + ruta, headers=headers).json()


def test_vender_recomprar_y_volver_a_vender(client, g):
    base, headers, gid, crotal = g
    assert _alta(client, base, headers, gid, crotal).status_code == 201
    primera = _vender(client, base, headers, crotal, "2025-03-01", "900")

    # Se recompra: el alta funciona y la venta anterior sigue ahí
    _comprar(client, base, headers, gid, crotal, "2025-09-01", "950")
    assert [a["crotal"] for a in _get(client, base, headers, "/animales/")] == [crotal]
    assert [h["id"] for h in _get(client, base, headers, "/animales/historial/")] == [primera]
    assert [v["precio"] for v in _get(client, base, headers, "/ventas/")] == ["900.00"]

    # Y se vuelve a vender: dos bajas y dos ventas del mismo animal
    segunda = _vender(client, base, headers, crotal, "2026-04-01", "1100")
    assert sorted(h["id"] for h in _get(client, base, headers, "/animales/historial/")) == sorted([primera, segunda])
    ventas = _get(client, base, headers, "/ventas/")
    assert sorted(v["precio"] for v in ventas) == ["1100.00", "900.00"]
    assert {v["historial_id"] for v in ventas} == {primera, segunda}
    assert _get(client, base, headers, "/animales/") == []


def test_deshacer_una_baja_solo_quita_su_venta(client, g):
    base, headers, gid, crotal = g
    _alta(client, base, headers, gid, crotal)
    primera = _vender(client, base, headers, crotal, "2025-03-01", "900")
    _comprar(client, base, headers, gid, crotal, "2025-09-01", "950")
    segunda = _vender(client, base, headers, crotal, "2026-04-01", "1100")

    resp = client.delete(f"{base}/animales/historial/{segunda}", headers=headers)
    assert resp.json() == {"devuelto_al_censo": True}
    assert [h["id"] for h in _get(client, base, headers, "/animales/historial/")] == [primera]
    assert [v["precio"] for v in _get(client, base, headers, "/ventas/")] == ["900.00"]
    assert [a["crotal"] for a in _get(client, base, headers, "/animales/")] == [crotal]


def test_deshacer_la_baja_antigua_de_un_animal_que_ha_vuelto(client, g):
    """El animal ya está otra vez en el censo: se borra la baja antigua y su venta, nada más."""
    base, headers, gid, crotal = g
    _alta(client, base, headers, gid, crotal)
    primera = _vender(client, base, headers, crotal, "2025-03-01", "900")
    _comprar(client, base, headers, gid, crotal, "2025-09-01", "950")

    resp = client.delete(f"{base}/animales/historial/{primera}", headers=headers)
    assert resp.json() == {"devuelto_al_censo": False}
    assert _get(client, base, headers, "/animales/historial/") == []
    assert _get(client, base, headers, "/ventas/") == []
    assert len(_get(client, base, headers, "/animales/")) == 1
    assert len(_get(client, base, headers, "/compras/")) == 1


def test_borrar_la_compra_antigua_no_saca_al_animal_recomprado(client, g):
    base, headers, gid, crotal = g
    antigua = _comprar(client, base, headers, gid, crotal, "2024-05-01", "800")
    _vender(client, base, headers, crotal, "2025-03-01", "900")
    nueva = _comprar(client, base, headers, gid, crotal, "2025-09-01", "950")

    assert client.delete(f"{base}/compras/{antigua}", headers=headers).status_code == 204
    assert len(_get(client, base, headers, "/animales/")) == 1
    # La compra que lo trajo de vuelta sí lo saca del censo al deshacerla
    assert client.delete(f"{base}/compras/{nueva}", headers=headers).status_code == 204
    assert _get(client, base, headers, "/animales/") == []
    assert len(_get(client, base, headers, "/animales/historial/")) == 1


def test_animal_que_pasa_de_una_ganaderia_a_otra(client, g, bandeja):
    """La ganadería A lo vende, la B lo compra y lo vende: cada una conserva su baja."""
    base_a, headers_a, gid_a, crotal = g
    _alta(client, base_a, headers_a, gid_a, crotal)
    _vender(client, base_a, headers_a, crotal, "2025-03-01", "900")

    _, headers_b = _nuevo_usuario(client, bandeja)
    gid_b = client.post("/ganaderias/", json={"nombre": "Otra"}, headers=headers_b).json()["id"]
    base_b = f"/ganaderias/{gid_b}"
    _comprar(client, base_b, headers_b, gid_b, crotal, "2025-03-01", "900")
    _vender(client, base_b, headers_b, crotal, "2026-01-15", "1000")

    assert [v["precio"] for v in _get(client, base_a, headers_a, "/ventas/")] == ["900.00"]
    assert [v["precio"] for v in _get(client, base_b, headers_b, "/ventas/")] == ["1000.00"]


def test_cada_ganaderia_tiene_sus_crotales(client, g, bandeja):
    """
    La ganadería A vende un animal a la B pero aún no ha registrado la baja: la B puede
    darlo de alta igualmente, y cada una ve y gestiona solo el suyo.
    """
    base_a, headers_a, gid_a, crotal = g
    assert _alta(client, base_a, headers_a, gid_a, crotal, nombre="De A").status_code == 201
    _, headers_b = _nuevo_usuario(client, bandeja)
    gid_b = client.post("/ganaderias/", json={"nombre": "Otra"}, headers=headers_b).json()["id"]
    base_b = f"/ganaderias/{gid_b}"
    assert _alta(client, base_b, headers_b, gid_b, crotal, nombre="De B").status_code == 201

    assert client.get(f"{base_a}/animales/{crotal}", headers=headers_a).json()["nombre"] == "De A"
    assert client.get(f"{base_b}/animales/{crotal}", headers=headers_b).json()["nombre"] == "De B"

    # A registra por fin la baja: no afecta al animal de B
    _vender(client, base_a, headers_a, crotal, "2026-02-01", "900")
    assert _get(client, base_a, headers_a, "/animales/") == []
    assert [a["nombre"] for a in _get(client, base_b, headers_b, "/animales/")] == ["De B"]

    # Y B puede cambiarle el crotal sin tocar nada de A
    resp = client.patch(f"{base_b}/animales/{crotal}/crotal", headers=headers_b,
                        json={"nuevo_crotal": f"ES6{gid_b:06d}0009"})
    assert resp.status_code == 200, resp.json()
    assert [h["crotal"] for h in _get(client, base_a, headers_a, "/animales/historial/")] == [crotal]


def test_dentro_de_la_misma_ganaderia_sigue_bloqueado(client, g):
    base, headers, gid, crotal = g
    assert _alta(client, base, headers, gid, crotal).status_code == 201
    resp = _alta(client, base, headers, gid, crotal, nombre="Otra")
    assert resp.status_code == 409 and "Mora" in resp.json()["detail"]
