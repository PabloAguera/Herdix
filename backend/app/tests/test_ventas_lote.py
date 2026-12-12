"""Tests de la venta de varios animales a la vez."""
import pytest


@pytest.fixture()
def lote(client, usuario_y_token, ganaderia):
    """Tres animales en el censo. Devuelve (url base, headers, crotales)."""
    _, _, headers = usuario_y_token
    gid = ganaderia["id"]
    crotales = [f"ES9{gid:06d}{i:04d}" for i in range(3)]
    for i, c in enumerate(crotales):
        resp = client.post(f"/ganaderias/{gid}/animales/", headers=headers, json={
            "crotal": c, "nombre": f"Ternero {i}", "fecha_nacimiento": f"2024-0{i + 1}-10", "sexo": "macho",
            "rol": "recría", "composicion_racial": {"Asturiana": 100}, "ganaderia_id": gid,
        })
        assert resp.status_code == 201, resp.json()
    return f"/ganaderias/{gid}", headers, crotales


def _vender(client, lote, crotales, **cambios):
    base, headers, _ = lote
    datos = {"crotales": crotales, "fecha_venta": "2025-06-01", "precio": "900.50",
             "comprador": "Cárnicas Norte", "destino": "vida", "notas": "Feria", **cambios}
    return client.post(f"{base}/animales/ventas-lote", json=datos, headers=headers)


def _estado(client, lote):
    """Crotales en (censo, historial, ventas)."""
    base, headers, _ = lote
    leer = lambda ruta, campo: {x[campo] for x in client.get(base + ruta, headers=headers).json()}
    return leer("/animales/", "crotal"), leer("/animales/historial/", "crotal"), leer("/ventas/", "crotal_animal")


def test_cada_animal_queda_como_venta_individual(client, lote):
    base, headers, crotales = lote
    vendidos = crotales[:2]
    resp = _vender(client, lote, vendidos)
    assert resp.status_code == 201, resp.json()
    assert [v["crotal"] for v in resp.json()] == vendidos
    assert _estado(client, lote) == ({crotales[2]}, set(vendidos), set(vendidos))

    for v in client.get(f"{base}/ventas/", params={"anio": 2025}, headers=headers).json():
        assert (v["precio"], v["comprador"], v["destino"], v["notas"], v["fecha_exacta"]) == (
            "900.50", "Cárnicas Norte", "vida", "Feria", "2025-06-01")
    for h in client.get(f"{base}/animales/historial/", headers=headers).json():
        assert h["motivo_salida"] == "venta" and h["precio"] == "900.50"


def test_un_solo_animal(client, lote):
    assert _vender(client, lote, lote[2][:1]).status_code == 201
    assert len(_estado(client, lote)[0]) == 2


def test_crotal_repetido_se_vende_una_vez(client, lote):
    c = lote[2][0]
    resp = _vender(client, lote, [c, c])
    assert resp.status_code == 201 and len(resp.json()) == 1


def test_si_falta_un_animal_no_se_vende_ninguno(client, lote):
    crotales = lote[2]
    resp = _vender(client, lote, [*crotales, "ES000000000000"])
    assert resp.status_code == 404
    assert "ES000000000000" in resp.json()["detail"]
    assert _estado(client, lote) == (set(crotales), set(), set())


def test_fecha_anterior_a_un_nacimiento_no_vende_ninguno(client, lote):
    crotales = lote[2]
    resp = _vender(client, lote, crotales, fecha_venta="2024-02-15")
    assert resp.status_code == 400
    assert "Ternero 2" in resp.json()["detail"] and "Ternero 0" not in resp.json()["detail"]
    assert _estado(client, lote) == (set(crotales), set(), set())


def test_no_se_venden_animales_de_otra_ganaderia(client, lote):
    _, headers, crotales = lote
    otra = client.post("/ganaderias/", json={"nombre": "Otra", "tipo": "equino"}, headers=headers).json()["id"]
    resp = _vender(client, (f"/ganaderias/{otra}", headers, []), crotales[:1])
    assert resp.status_code == 404
    assert set(crotales) == _estado(client, lote)[0]


@pytest.mark.parametrize("cambios", [{"crotales": []}, {"precio": "-1"}, {"precio": None}])
def test_datos_no_validos(client, lote, cambios):
    datos = {"crotales": lote[2], **cambios}
    assert _vender(client, lote, datos.pop("crotales"), **datos).status_code == 422


def test_baja_por_otro_motivo(client, lote):
    """El mismo formulario sirve para muertes y demás bajas, con indemnización opcional."""
    base, headers, crotales = lote
    resp = _vender(client, lote, crotales[:2], motivo_salida="depredador", precio=None, comprador="No aplica")
    assert resp.status_code == 201, resp.json()
    historial = client.get(f"{base}/animales/historial/", headers=headers).json()
    assert {(h["motivo_salida"], h["precio"], h["comprador"]) for h in historial} == {("depredador", None, None)}
    assert client.get(f"{base}/ventas/", headers=headers).json() == []
    # Con indemnización
    assert _vender(client, lote, crotales[2:], motivo_salida="muerte natural", precio="300").status_code == 201
