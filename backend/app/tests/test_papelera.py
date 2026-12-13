"""Papelera de ganaderías: eliminar (solo admin, con confirmación), restaurar y borrado a los 30 días."""
from datetime import datetime, timedelta, timezone

import pytest

from app.models.animal import Animal
from app.models.compra import CompraAnio
from app.models.ganaderia import Ganaderia, GanaderiaUsuario
from app.models.venta import VentaAnio
from app.services.papelera import purgar_caducadas
from app.tests.test_roles import _nuevo_usuario


@pytest.fixture()
def g(client, usuario_y_token, ganaderia):
    """Ganadería con un animal, una compra, una baja con venta, un gasto y una vacuna."""
    gid, headers = ganaderia["id"], usuario_y_token[2]
    base = f"/ganaderias/{gid}"
    for c, n in (("ES7000000001", "Mora"), ("ES7000000002", "Lucera")):
        assert client.post(f"{base}/animales/", headers=headers, json={
            "crotal": f"{c}{gid}", "nombre": n, "fecha_nacimiento": "2020-01-01", "sexo": "hembra",
            "rol": "madre", "composicion_racial": {}, "ganaderia_id": gid}).status_code == 201
    assert client.post(f"{base}/compras/", headers=headers, json={
        "anio": 2026, "fecha_exacta": "2026-01-10", "crotal_animal": f"ES7000000001{gid}",
        "ganaderia_id": gid, "precio": "800"}).status_code == 201
    assert client.post(f"{base}/animales/ES7000000002{gid}/salida", headers=headers, json={
        "crotal": f"ES7000000002{gid}", "fecha_salida": "2026-02-01", "motivo_salida": "venta",
        "precio": "900"}).status_code == 200
    assert client.post(f"{base}/gastos/", headers=headers, json={
        "fecha": "2026-01-10", "categoria": "otros", "tipo": "Varios", "precio": "10"}).status_code == 201
    assert client.post(f"{base}/vacunaciones/", headers=headers, json={
        "crotales": [f"ES7000000001{gid}"], "vacuna": "Lengua azul", "fecha": "2026-03-01"}).status_code in (200, 201)
    return gid, headers, ganaderia["nombre"]


def _eliminar(client, gid, headers, nombre):
    return client.post(f"/ganaderias/{gid}/eliminar", headers=headers, json={"nombre": nombre})


def _miembro(client, gid, headers_admin, bandeja, rol=None):
    uid, headers = _nuevo_usuario(client, bandeja)
    inv = client.post(f"/ganaderias/{gid}/invitaciones", headers=headers_admin).json()
    assert client.post("/auth/invitacion/usar", json={"token": inv["token"]}, headers=headers).status_code == 200
    if rol:
        client.patch(f"/ganaderias/{gid}/usuarios/{uid}", json={"rol": rol}, headers=headers_admin)
    return headers


def test_hay_que_escribir_el_nombre_para_eliminar(client, g):
    gid, headers, nombre = g
    assert _eliminar(client, gid, headers, "otro nombre").status_code == 400
    assert _eliminar(client, gid, headers, "").status_code == 400
    assert client.get(f"/ganaderias/{gid}/animales/", headers=headers).status_code == 200
    # Sin distinguir mayúsculas ni espacios de los extremos
    assert _eliminar(client, gid, headers, f"  {nombre.upper()} ").status_code == 200


def test_solo_el_admin_puede_eliminar(client, g, bandeja):
    gid, headers, nombre = g
    colaborador = _miembro(client, gid, headers, bandeja, rol="colaborador")
    lector = _miembro(client, gid, headers, bandeja)
    assert _eliminar(client, gid, colaborador, nombre).status_code == 403
    assert _eliminar(client, gid, lector, nombre).status_code == 403


def test_eliminada_desaparece_para_todos(client, g, bandeja):
    gid, headers, nombre = g
    lector = _miembro(client, gid, headers, bandeja)
    assert _eliminar(client, gid, headers, nombre).status_code == 200

    for h in (headers, lector):
        assert all(x["id"] != gid for x in client.get("/ganaderias/", headers=h).json())
        assert client.get(f"/ganaderias/{gid}", headers=h).status_code == 403
        assert client.get(f"/ganaderias/{gid}/animales/", headers=h).status_code == 403
    papelera = client.get("/ganaderias/papelera", headers=headers).json()
    assert [p["id"] for p in papelera] == [gid] and 29 <= papelera[0]["dias_restantes"] <= 30
    # La papelera es solo del admin
    assert client.get("/ganaderias/papelera", headers=lector).json() == []


def test_restaurar_devuelve_todo(client, g, bandeja):
    gid, headers, nombre = g
    lector = _miembro(client, gid, headers, bandeja)
    inv = client.post(f"/ganaderias/{gid}/invitaciones", headers=headers).json()
    assert _eliminar(client, gid, headers, nombre).status_code == 200

    otro = _nuevo_usuario(client, bandeja)[1]
    assert client.post("/auth/invitacion/usar", json={"token": inv["token"]}, headers=otro).status_code == 404
    assert client.post(f"/ganaderias/{gid}/restaurar", headers=lector).status_code == 403

    resp = client.post(f"/ganaderias/{gid}/restaurar", headers=headers)
    assert resp.status_code == 200 and resp.json()["mi_rol"] == "admin"
    assert len(client.get(f"/ganaderias/{gid}/animales/", headers=headers).json()) == 1
    assert len(client.get(f"/ganaderias/{gid}/ventas/", headers=headers).json()) == 1
    assert len(client.get(f"/ganaderias/{gid}/animales/", headers=lector).json()) == 1  # el lector vuelve a verla
    assert client.get("/ganaderias/papelera", headers=headers).json() == []
    assert client.post(f"/ganaderias/{gid}/restaurar", headers=headers).status_code == 404


def test_tras_eliminarla_se_puede_crear_otra_de_la_misma_especie(client, g):
    """La de la papelera no cuenta para el límite, pero entonces no se puede restaurar."""
    gid, headers, nombre = g
    assert _eliminar(client, gid, headers, nombre).status_code == 200
    assert client.post("/ganaderias/", json={"nombre": "Nueva", "tipo": "bovino"}, headers=headers).status_code == 201
    resp = client.post(f"/ganaderias/{gid}/restaurar", headers=headers)
    assert resp.status_code == 409 and "Nueva" in resp.json()["detail"]


def test_a_los_30_dias_se_borra_definitivamente(client, db, g, usuario_y_token):
    gid, headers, nombre = g
    otra = client.post("/ganaderias/", json={"nombre": "Caballos", "tipo": "equino"}, headers=headers).json()["id"]
    assert _eliminar(client, gid, headers, nombre).status_code == 200
    ahora = datetime.now(timezone.utc)

    assert purgar_caducadas(db, ahora + timedelta(days=29)) == 0
    db.expire_all()
    assert db.get(Ganaderia, gid) is not None

    assert purgar_caducadas(db, ahora + timedelta(days=31)) >= 1  # (también las de otros tests)
    db.expire_all()
    assert db.get(Ganaderia, gid) is None
    for modelo in (Animal, CompraAnio, VentaAnio, GanaderiaUsuario):
        assert db.query(modelo).filter(modelo.ganaderia_id == gid).count() == 0
    # Las demás ganaderías no se tocan
    assert db.get(Ganaderia, otra) is not None
    assert client.get(f"/ganaderias/{otra}", headers=headers).status_code == 200
