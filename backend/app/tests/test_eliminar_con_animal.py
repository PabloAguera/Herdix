"""Borrar un nacimiento o una compra, con y sin eliminar también el animal del censo."""
import pytest


@pytest.fixture(params=["nacimiento", "compra"])
def registro(request, client, usuario_y_token, ganaderia):
    """Registro con su animal en el censo. Devuelve (url del registro, url base, headers, crotal)."""
    gid, headers = ganaderia["id"], usuario_y_token[2]
    base, crotal = f"/ganaderias/{gid}", f"ES7{gid:06d}0001"
    if request.param == "nacimiento":
        url = f"{base}/animales/nacimientos/"
        resp = client.post(url, headers=headers, json={
            "anio": 2026, "fecha_exacta": "2026-05-01", "crotal_animal": crotal, "sexo": "macho",
            "crotal_madre": "ES700000000000", "ganaderia_id": gid})
    else:
        url = f"{base}/compras/"
        assert client.post(f"{base}/animales/", headers=headers, json={
            "crotal": crotal, "fecha_nacimiento": "2024-01-01", "sexo": "macho", "rol": "padre",
            "composicion_racial": {}, "ganaderia_id": gid}).status_code == 201
        resp = client.post(url, headers=headers, json={
            "anio": 2026, "fecha_exacta": "2026-05-01", "crotal_animal": crotal, "precio": "900", "ganaderia_id": gid})
    assert resp.status_code == 201, resp.json()
    return f"{url}{resp.json()['id']}", base, headers, crotal


def _crotales(client, base, headers, ruta="/animales/"):
    return [a["crotal"] for a in client.get(base + ruta, headers=headers).json()]


def test_por_defecto(client, registro):
    """Al borrar un nacimiento la cría se queda; al borrar una compra el animal sale del censo."""
    url, base, headers, crotal = registro
    assert client.delete(url, headers=headers).status_code == 204
    assert client.delete(url, headers=headers).status_code == 404
    esperado = [] if "/compras/" in url else [crotal]
    assert _crotales(client, base, headers) == esperado


def test_solo_el_registro(client, registro):
    url, base, headers, crotal = registro
    assert client.delete(url, params={"eliminar_animal": False}, headers=headers).status_code == 204
    assert _crotales(client, base, headers) == [crotal]


def test_eliminar_tambien_el_animal(client, registro):
    url, base, headers, _ = registro
    assert client.delete(url, params={"eliminar_animal": True}, headers=headers).status_code == 204
    assert client.delete(url, headers=headers).status_code == 404
    assert _crotales(client, base, headers) == []


def test_si_el_animal_ya_salio_no_se_toca_su_historial(client, registro):
    url, base, headers, crotal = registro
    salida = {"crotal": crotal, "fecha_salida": "2026-08-01", "motivo_salida": "venta", "precio": "1200"}
    assert client.post(f"{base}/animales/{crotal}/salida", json=salida, headers=headers).status_code == 200
    assert client.delete(url, params={"eliminar_animal": True}, headers=headers).status_code == 204
    assert _crotales(client, base, headers, "/animales/historial/") == [crotal]
