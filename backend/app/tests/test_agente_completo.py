"""El asistente ve los datos de todas las páginas de la aplicación."""
from datetime import date, timedelta

import pytest

from app.routers.agente import HERRAMIENTAS, _ejecutar_herramienta

HOY = date.today()
ANIO = HOY.year


@pytest.fixture()
def g(client, usuario_y_token, ganaderia, db):
    """Una ganadería con datos en todas las páginas."""
    gid, h = ganaderia["id"], usuario_y_token[2]
    base = f"/ganaderias/{gid}"
    c = lambda i: f"ES1{gid:06d}000{i}"

    def post(ruta, **datos):
        resp = client.post(base + ruta, json=datos, headers=h)
        assert resp.status_code in (200, 201), (ruta, resp.json())
        return resp.json()

    def animal(i, nombre, sexo, rol):
        post("/animales/", crotal=c(i), nombre=nombre, fecha_nacimiento="2020-03-01", sexo=sexo, rol=rol,
             composicion_racial={"Asturiana": 100}, ganaderia_id=gid)

    animal(0, "Mora", "hembra", "madre")
    assert client.patch(f"{base}/animales/{c(0)}", json={"observaciones": "Cojea de la pata trasera"},
                        headers=h).status_code == 200
    animal(1, "Toro", "macho", "padre")
    animal(2, "Lucera", "hembra", "madre")
    post("/animales/nacimientos/", anio=ANIO, fecha_exacta=f"{ANIO}-01-15", crotal_animal=c(3), sexo="hembra",
         crotal_madre=c(0), crotal_padre=c(1), ganaderia_id=gid)
    # Compra de un animal que después se vende
    animal(4, "Comprada", "hembra", "recría")
    post("/compras/", anio=ANIO, fecha_exacta=f"{ANIO}-01-02", crotal_animal=c(4), precio="800", vendedor="Feria Pola",
         ganaderia_id=gid)
    post(f"/animales/{c(4)}/salida", crotal=c(4), fecha_salida=f"{ANIO}-01-20", motivo_salida="venta", precio="1000")
    # Preñez activa con parto en 10 días y otra ya confirmada
    p = post("/reproduccion/", ganaderia_id=gid, crotal_madre=c(2), fecha_cubricion=f"{ANIO - 1}-03-01")
    client.delete(f"{base}/reproduccion/{p['id']}", headers=h)
    p = post("/reproduccion/", ganaderia_id=gid, crotal_madre=c(0), fecha_cubricion=f"{ANIO - 1}-04-01")
    client.patch(f"{base}/reproduccion/{p['id']}/confirmar", headers=h)
    # Gestación bovina de 9 meses: parto esperado dentro de unos 10 días
    cub = HOY + timedelta(days=10) - timedelta(days=274)
    post("/reproduccion/", ganaderia_id=gid, crotal_madre=c(2), fecha_cubricion=cub.isoformat())
    post("/gastos/", fecha=f"{ANIO}-02-01", categoria="alimentacion", tipo="Pienso", precio="300")
    post("/vacunaciones/", crotales=[c(0)], vacuna="Lengua azul", fecha=f"{ANIO}-03-01")
    db.expire_all()
    return gid


def _h(db, gid, herramienta, **params):
    r = _ejecutar_herramienta(herramienta, params, db, gid)
    assert "error" not in r, r
    return r


def test_todas_las_herramientas_funcionan_sin_filtros(db, g):
    for t in HERRAMIENTAS:
        nombre = t["function"]["name"]
        params = {"crotal": "ES000000000000"} if nombre == "detalle_animal" else {}
        if nombre == "hijos_de_animal":
            params = {"nombre": "Mora"}
        _h(db, g, nombre, **params)


def test_resumen_como_el_inicio(db, g):
    r = _h(db, g, "estadisticas_ganaderia")
    assert r["total_animales_en_censo"] == 4  # Mora, Toro, Lucera y la cría
    assert r["por_rol"] == {"madre": 2, "recría": 1, "padre": 1}
    assert (r["nacimientos_este_anio"], r["ventas_este_anio"], r["prenyeces_activas"]) == (1, 1, 1)
    assert [p["madre"] for p in r["partos_proximos_30_dias"]] == ["Lucera"]
    assert r["economia_este_anio_eur"]["balance"] == 1000 - 800 - 300


def test_animales_con_edad_padres_y_observaciones(db, g):
    r = _h(db, g, "listar_animales", observaciones="cojea")
    assert [a["nombre"] for a in r["animales"]] == ["Mora"]
    cria = _h(db, g, "listar_animales", anio_nacimiento=ANIO)["animales"][0]
    assert (cria["madre"], cria["padre"]) == ("Mora", "Toro")
    assert _h(db, g, "listar_animales", rol="Madre", nombre="lucer")["total"] == 1


def test_compras_conservan_el_animal_vendido(db, g):
    r = _h(db, g, "listar_compras")
    compra = r["compras"][0]
    assert (compra["nombre"], compra["rol"], compra["sigue_en_censo"], r["importe_total_eur"]) == (
        "Comprada", "recría", False, 800.0)


def test_reproduccion_incluye_partos_confirmados(db, g):
    assert _h(db, g, "listar_prenyeces")["total"] == 1
    r = _h(db, g, "listar_prenyeces", incluir_confirmadas=True)
    assert sorted(p["estado"] for p in r["prenyeces"]) == ["activa", "parto confirmado"]
    assert _h(db, g, "listar_prenyeces", incluir_confirmadas=True, madre="mora")["total"] == 1


def test_nacimientos_con_recuentos(db, g):
    r = _h(db, g, "listar_nacimientos", anio=ANIO)
    assert (r["por_sexo"], r["por_madre"], r["por_padre"]) == ({"hembra": 1}, {"Mora": 1}, {"Toro": 1})


def test_balance_por_anio(db, g):
    r = _h(db, g, "balance_economico", anio=ANIO)["por_anio"][ANIO]
    assert r == {"ingresos_ventas": 1000.0, "indemnizaciones": 0.0, "compras_animales": 800.0,
                 "gastos_explotacion": 300.0, "ventas_pendientes_de_liquidar": 0, "balance": -100.0}


def test_a_quien_le_falta_una_vacuna(db, g):
    r = _h(db, g, "listar_vacunaciones", vacuna="lengua")
    assert r["total"] == 1
    assert sorted(r["animales_del_censo_sin_esta_vacuna"]) == ["Lucera", "Toro", "hembra_Mora"]
