"""El asistente sabe qué rol y sexo tenía cada animal vendido ("¿cuántas madres vendí?")."""
import pytest

from app.routers.agente import _ejecutar_herramienta, _listar_salidas, _listar_ventas


@pytest.fixture()
def g(client, usuario_y_token, ganaderia, db):
    gid, headers = ganaderia["id"], usuario_y_token[2]
    base = f"/ganaderias/{gid}"
    animales = [  # nombre, sexo, rol, motivo, precio
        ("Mora", "hembra", "madre", "venta", "1200"),
        ("Lucera", "hembra", "madre", "venta", None),        # a carne, pendiente de liquidar
        ("Nube", "hembra", "recría", "venta", "700"),
        ("Toro", "macho", "padre", "venta", "1500"),
        ("Rayo", "macho", "recría", "venta", "650"),
        ("Abril", "hembra", "madre", "muerte natural", None),
    ]
    for i, (nombre, sexo, rol, motivo, precio) in enumerate(animales):
        crotal = f"ES2{gid:06d}000{i}"
        assert client.post(f"{base}/animales/", headers=headers, json={
            "crotal": crotal, "nombre": nombre, "fecha_nacimiento": "2020-01-01", "sexo": sexo, "rol": rol,
            "composicion_racial": {"Asturiana": 100}, "ganaderia_id": gid}).status_code == 201
        pendiente = motivo == "venta" and precio is None
        salida = {"crotal": crotal, "fecha_salida": "2026-05-01", "motivo_salida": motivo, "precio": precio,
                  "comprador": "Cárnicas Norte", "pendiente_liquidar": pendiente,
                  "destino": "vida" if rol == "madre" and not pendiente else "carne"}
        assert client.post(f"{base}/animales/{crotal}/salida", json=salida, headers=headers).status_code == 200
    db.expire_all()
    return gid


def test_cuantas_madres_se_vendieron(db, g):
    r = _listar_ventas(db, g, {"anio": 2026})
    assert r["total"] == 5  # incluye la venta pendiente de liquidar, no la muerte
    assert r["pendientes_de_liquidar"] == 1
    assert r["por_rol"] == {"madre": 2, "recría": 2, "padre": 1}
    assert r["por_sexo"] == {"hembra": 3, "macho": 2}
    assert r["importe_total_eur"] == 4050.0
    mora = next(v for v in r["ventas"] if v["nombre"] == "Mora")
    assert (mora["rol"], mora["sexo"], mora["destino"], mora["comprador"], mora["edad_al_venderse"]) == (
        "madre", "hembra", "vida", "Cárnicas Norte", "6 años")


def test_filtros_por_rol_y_sexo(db, g):
    assert _listar_ventas(db, g, {"rol": "madre"})["total"] == 2
    assert _listar_ventas(db, g, {"rol": "Recria", "sexo": "Hembra"})["total"] == 1  # sin acento ni mayúsculas
    # Lucera se vendió a carne (pendiente de liquidar): para vida solo cuenta Mora
    assert _listar_ventas(db, g, {"destino": "vida"})["total"] == 1
    assert _listar_ventas(db, g, {"anio": 2025})["total"] == 0


def test_salidas_con_recuentos(db, g):
    r = _listar_salidas(db, g, {"anio": 2026})
    assert r["por_motivo"] == {"venta": 5, "muerte natural": 1}
    assert _listar_salidas(db, g, {"motivo": "Muerte natural", "rol": "madre"})["total"] == 1


def test_valor_desconocido_devuelve_error_y_no_rompe(db, g):
    r = _ejecutar_herramienta("listar_salidas", {"motivo": "robo"}, db, g)
    assert "Valores válidos" in r["error"]
    assert _ejecutar_herramienta("listar_salidas", {"motivo": "muerte_natural"}, db, g)["total"] == 1
    r = _ejecutar_herramienta("listar_ventas", {"rol": "vaca"}, db, g)
    assert "madre" in r["error"]
    # Tras el error, las siguientes consultas siguen funcionando
    assert _ejecutar_herramienta("listar_ventas", {}, db, g)["total"] == 5
