"""Deshacer una salida registrada por error devuelve el animal al censo."""
import pytest


@pytest.fixture()
def g(client, usuario_y_token, ganaderia):
    gid = ganaderia["id"]
    return f"/ganaderias/{gid}", usuario_y_token[2], gid


def _alta(client, g, crotal, **extra):
    base, headers, gid = g
    datos = {"crotal": crotal, "nombre": "Mora", "fecha_nacimiento": "2022-01-01", "sexo": "hembra", "rol": "madre",
             "composicion_racial": {"Asturiana": 100}, "madre_crotal": "ES400000000099", "ganaderia_id": gid, **extra}
    assert client.post(f"{base}/animales/", json=datos, headers=headers).status_code == 201


def _salida(client, g, crotal, motivo="venta", precio="900"):
    base, headers, _ = g
    datos = {"crotal": crotal, "fecha_salida": "2026-03-01", "motivo_salida": motivo, "precio": precio}
    assert client.post(f"{base}/animales/{crotal}/salida", json=datos, headers=headers).status_code == 200


def _id_baja(client, g, crotal):
    """Id de la baja más reciente de ese crotal."""
    base, headers, _ = g
    bajas = [h for h in client.get(f"{base}/animales/historial/", headers=headers).json() if h["crotal"] == crotal]
    return max(bajas, key=lambda h: (h["fecha_salida"], h["id"]))["id"]


def _deshacer(client, g, crotal):
    base, headers, _ = g
    resp = client.delete(f"{base}/animales/historial/{_id_baja(client, g, crotal)}", headers=headers)
    assert resp.status_code == 200, resp.json()
    return resp.json()["devuelto_al_censo"]


def _get(client, g, ruta):
    return client.get(g[0] + ruta, headers=g[1]).json()


def test_deshacer_venta_devuelve_el_animal_con_sus_datos(client, g):
    crotal = f"ES4{g[2]:06d}0001"
    _alta(client, g, crotal)
    client.patch(f"{g[0]}/animales/{crotal}", json={"observaciones": "Vacunada"}, headers=g[1])
    antes = _get(client, g, f"/animales/{crotal}")
    _salida(client, g, crotal)
    assert _get(client, g, "/animales/") == []

    assert _deshacer(client, g, crotal) is True
    despues = _get(client, g, f"/animales/{crotal}")
    for campo in ("nombre", "fecha_nacimiento", "sexo", "rol", "composicion_racial", "raza_texto",
                  "madre_crotal", "observaciones", "crotal_provisional"):
        assert despues[campo] == antes[campo], campo
    assert _get(client, g, "/animales/historial/") == []
    assert _get(client, g, "/ventas/") == []


def test_deshacer_otras_salidas(client, g):
    crotal = f"ES4{g[2]:06d}0002"
    _alta(client, g, crotal)
    _salida(client, g, crotal, motivo="muerte natural", precio=None)
    assert _deshacer(client, g, crotal) is True
    assert [a["crotal"] for a in _get(client, g, "/animales/")] == [crotal]


def test_animal_no_registrado_no_vuelve_al_censo(client, g):
    crotal = f"HIST-{g[2]}"
    _alta(client, g, crotal)
    _salida(client, g, crotal)
    assert _deshacer(client, g, crotal) is False
    assert _get(client, g, "/animales/") == [] and _get(client, g, "/ventas/") == []


def test_si_ya_se_dio_de_alta_otra_vez_no_se_duplica(client, g):
    crotal = f"ES4{g[2]:06d}0003"
    _alta(client, g, crotal)
    _salida(client, g, crotal)
    _alta(client, g, crotal, nombre="Mora otra vez")
    assert _deshacer(client, g, crotal) is False
    assert [a["nombre"] for a in _get(client, g, "/animales/")] == ["Mora otra vez"]
    assert _get(client, g, "/ventas/") == []
