"""Ventas a carne cuyo precio se conoce días después, en la liquidación del matadero."""
import pytest

from app.routers.agente import _balance, _listar_ventas


@pytest.fixture()
def lote(client, usuario_y_token, ganaderia):
    """Tres animales en el censo. Devuelve (url base, headers, crotales, id de la ganadería)."""
    _, _, headers = usuario_y_token
    gid = ganaderia["id"]
    crotales = [f"ES7{gid:06d}{i:04d}" for i in range(3)]
    for i, c in enumerate(crotales):
        resp = client.post(f"/ganaderias/{gid}/animales/", headers=headers, json={
            "crotal": c, "nombre": f"Xatu {i}", "fecha_nacimiento": "2024-03-10", "sexo": "macho",
            "rol": "recría", "composicion_racial": {}, "ganaderia_id": gid,
        })
        assert resp.status_code == 201, resp.json()
    return f"/ganaderias/{gid}", headers, crotales, gid


def _vender_pendiente(client, lote, crotales, **cambios):
    base, headers, _, _ = lote
    datos = {"crotales": crotales, "fecha_venta": "2026-12-28", "comprador": "Carnicería Pepe",
             "destino": "carne", "pendiente_liquidar": True, **cambios}
    return client.post(f"{base}/animales/ventas-lote", json=datos, headers=headers)


def _ventas(client, lote):
    base, headers, _, _ = lote
    return client.get(f"{base}/ventas/", headers=headers).json()


def test_venta_pendiente_sale_del_censo_sin_precio(client, lote):
    base, headers, crotales, _ = lote
    resp = _vender_pendiente(client, lote, crotales[:2])
    assert resp.status_code == 201, resp.json()
    assert all(h["pendiente_liquidar"] and h["precio"] is None for h in resp.json())

    censo = {a["crotal"] for a in client.get(f"{base}/animales/", headers=headers).json()}
    assert censo == {crotales[2]}
    ventas = _ventas(client, lote)
    assert {(v["crotal_animal"], v["precio"], v["pendiente_liquidar"], v["destino"]) for v in ventas} == {
        (c, None, True, "carne") for c in crotales[:2]}
    historial = client.get(f"{base}/animales/historial/", headers=headers).json()
    assert all(h["pendiente_liquidar"] for h in historial)


def test_venta_individual_pendiente(client, lote):
    base, headers, crotales, _ = lote
    c = crotales[0]
    resp = client.post(f"{base}/animales/{c}/salida", headers=headers, json={
        "crotal": c, "fecha_salida": "2026-12-01", "motivo_salida": "venta", "destino": "carne",
        "pendiente_liquidar": True})
    assert resp.status_code == 200, resp.json()
    assert resp.json()["pendiente_liquidar"] is True
    assert [v["pendiente_liquidar"] for v in _ventas(client, lote)] == [True]


@pytest.mark.parametrize("cambios", [
    {"destino": "vida"},                                    # una venta para vida se cierra con precio
    {"precio": "800"},                                      # pendiente y con precio a la vez
    {"motivo_salida": "muerte natural", "destino": "carne"},
    {"pendiente_liquidar": False},                          # venta sin precio ni pendiente
])
def test_combinaciones_no_validas(client, lote, cambios):
    base, headers, crotales, _ = lote
    assert _vender_pendiente(client, lote, crotales[:1], **cambios).status_code == 422
    assert len(client.get(f"{base}/animales/", headers=headers).json()) == 3


def test_venta_a_carne_con_precio_cerrado(client, lote):
    resp = _vender_pendiente(client, lote, lote[2][:1], pendiente_liquidar=False, precio="1150")
    assert resp.status_code == 201, resp.json()
    [v] = _ventas(client, lote)
    assert (v["precio"], v["pendiente_liquidar"], v["destino"]) == ("1150.00", False, "carne")


def test_liquidar_por_kg_calcula_el_total(client, db, lote):
    base, headers, crotales, gid = lote
    _vender_pendiente(client, lote, crotales[:2])
    v = _ventas(client, lote)[0]
    resp = client.put(f"{base}/ventas/{v['id']}/liquidacion", headers=headers, json={
        "peso_canal_kg": "312.5", "precio_kg": "4.85", "fecha_liquidacion": "2027-01-03"})
    assert resp.status_code == 200, resp.json()
    r = resp.json()
    assert (r["precio"], r["peso_canal_kg"], r["precio_kg"], r["fecha_liquidacion"], r["pendiente_liquidar"]) == (
        "1515.63", "312.50", "4.850", "2027-01-03", False)
    # Cuenta en el año de la salida y la baja lleva el importe
    assert r["anio"] == 2026
    baja = next(h for h in client.get(f"{base}/animales/historial/", headers=headers).json()
                if h["id"] == v["historial_id"])
    assert (baja["precio"], baja["pendiente_liquidar"]) == ("1515.63", False)

    db.expire_all()
    ventas = _listar_ventas(db, gid, {})
    assert ventas["pendientes_de_liquidar"] == 1 and ventas["importe_total_eur"] == 1515.63
    anio = _balance(db, gid, {"anio": 2026})["por_anio"][2026]
    assert anio["ingresos_ventas"] == 1515.63 and anio["ventas_pendientes_de_liquidar"] == 1


def test_liquidar_con_total_y_corregir(client, lote):
    base, headers, crotales, _ = lote
    _vender_pendiente(client, lote, crotales[:1])
    [v] = _ventas(client, lote)
    url = f"{base}/ventas/{v['id']}/liquidacion"
    assert client.put(url, headers=headers, json={"peso_canal_kg": "300", "precio_kg": "5"}).json()["precio"] == "1500.00"
    r = client.put(url, headers=headers, json={"precio": "1490"}).json()
    assert (r["precio"], r["peso_canal_kg"], r["precio_kg"]) == ("1490.00", None, None)


@pytest.mark.parametrize("cuerpo", [{}, {"peso_canal_kg": "300"}, {"precio_kg": "4"}, {"precio": "-5"}])
def test_liquidacion_incompleta(client, lote, cuerpo):
    base, headers, crotales, _ = lote
    _vender_pendiente(client, lote, crotales[:1])
    [v] = _ventas(client, lote)
    assert client.put(f"{base}/ventas/{v['id']}/liquidacion", headers=headers, json=cuerpo).status_code == 422


def test_no_se_liquida_una_venta_para_vida(client, lote):
    base, headers, crotales, _ = lote
    _vender_pendiente(client, lote, crotales[:1], destino="vida", pendiente_liquidar=False, precio="900")
    [v] = _ventas(client, lote)
    resp = client.put(f"{base}/ventas/{v['id']}/liquidacion", headers=headers, json={"precio": "1000"})
    assert resp.status_code == 400


def test_deshacer_venta_pendiente_devuelve_el_animal(client, db, lote):
    base, headers, crotales, gid = lote
    _vender_pendiente(client, lote, crotales[:1])
    [baja] = client.get(f"{base}/animales/historial/", headers=headers).json()
    assert client.delete(f"{base}/animales/historial/{baja['id']}", headers=headers).json()["devuelto_al_censo"]
    assert _ventas(client, lote) == []
    db.expire_all()
    assert _listar_ventas(db, gid, {})["pendientes_de_liquidar"] == 0
