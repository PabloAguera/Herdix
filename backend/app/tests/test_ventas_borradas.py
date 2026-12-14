"""Al borrar una salida, su venta deja de contar en todas partes (inicio, API y asistente)."""
from datetime import date

import pytest

from app.models.venta import VentaAnio
from app.routers.agente import _listar_ventas


@pytest.fixture()
def g(client, usuario_y_token, ganaderia):
    gid = ganaderia["id"]
    return f"/ganaderias/{gid}", usuario_y_token[2], f"ES8{gid:06d}0001", gid


def _vender(client, g, precio="900"):
    base, headers, crotal, gid = g
    # Tras deshacer una venta el animal vuelve al censo: solo se da de alta si no está
    if client.get(f"{base}/animales/{crotal}", headers=headers).status_code == 404:
        assert client.post(f"{base}/animales/", headers=headers, json={
            "crotal": crotal, "nombre": "Mora", "fecha_nacimiento": "2022-01-01", "sexo": "hembra", "rol": "madre",
            "composicion_racial": {}, "ganaderia_id": gid}).status_code == 201
    salida = {"crotal": crotal, "fecha_salida": "2026-03-01", "motivo_salida": "venta", "precio": precio}
    assert client.post(f"{base}/animales/{crotal}/salida", headers=headers, json=salida).status_code == 200


def _borrar(client, g):
    base, headers, crotal, _ = g
    bajas = [h for h in client.get(f"{base}/animales/historial/", headers=headers).json() if h["crotal"] == crotal]
    ultima = max(bajas, key=lambda h: (h["fecha_salida"], h["id"]))
    resp = client.delete(f"{base}/animales/historial/{ultima['id']}", headers=headers)
    assert resp.status_code == 200, resp.json()
    return resp.json()["devuelto_al_censo"]


def _precios(client, db, g):
    base, headers, _, gid = g
    api = [float(v["precio"]) for v in client.get(f"{base}/ventas/", params={"anio": 2026}, headers=headers).json()]
    db.expire_all()
    ventas = _listar_ventas(db, gid, {"anio": 2026})["ventas"]
    assert len([v for v in ventas if v["precio_eur"] is not None]) == len(api)
    return api


def _venta_suelta(db, g, precio=100):
    """Venta sin salida, como las que dejaba el borrado antes de corregirlo."""
    db.add(VentaAnio(anio=2026, fecha_exacta=date(2026, 2, 1), crotal_animal=g[2], ganaderia_id=g[3], precio=precio))
    db.commit()


def test_borrar_salida_borra_su_venta(client, db, g):
    _vender(client, g)
    assert _precios(client, db, g) == [900]
    _borrar(client, g)
    assert _precios(client, db, g) == []
    assert db.query(VentaAnio).filter_by(ganaderia_id=g[3]).count() == 0


def test_equivocarse_y_repetir_la_venta(client, db, g):
    _vender(client, g, "900")
    _borrar(client, g)
    _vender(client, g, "950")
    assert _precios(client, db, g) == [950]


def test_ventas_sueltas_antiguas_no_cuentan(client, db, g):
    _venta_suelta(db, g)
    assert _precios(client, db, g) == []
    # El mismo animal, vendido después correctamente: solo cuenta la venta buena
    _vender(client, g)
    assert _precios(client, db, g) == [900]


def test_venta_pendiente_de_liquidar_no_recupera_la_suelta(client, db, g):
    _venta_suelta(db, g)
    base, headers, crotal, gid = g
    assert client.post(f"{base}/animales/", headers=headers, json={
        "crotal": crotal, "nombre": "Mora", "fecha_nacimiento": "2022-01-01", "sexo": "hembra", "rol": "madre",
        "composicion_racial": {}, "ganaderia_id": gid}).status_code == 201
    salida = {"crotal": crotal, "fecha_salida": "2026-03-01", "motivo_salida": "venta", "pendiente_liquidar": True}
    assert client.post(f"{base}/animales/{crotal}/salida", headers=headers, json=salida).status_code == 200
    ventas = client.get(f"{base}/ventas/", params={"anio": 2026}, headers=headers).json()
    assert [(v["precio"], v["pendiente_liquidar"]) for v in ventas] == [(None, True)]
