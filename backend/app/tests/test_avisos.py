"""Avisos de partos y celos: reglas, página de inicio y notificaciones push."""
from datetime import date, timedelta

import pytest

from app.core.config import settings
from app.models.ganaderia import Ganaderia
from app.models.push import PushSuscripcion
from app.services import push as servicio_push
from app.services.avisos import avisos_ganaderia, enviar_avisos_pendientes

D = lambda s: date.fromisoformat(s)  # noqa: E731


def _crear_ganaderia(client, headers, tipo):
    resp = client.post("/ganaderias/", json={"nombre": f"G {tipo}", "tipo": tipo}, headers=headers)
    assert resp.status_code == 201, resp.json()
    return resp.json()["id"]


def _madre(client, headers, gid, crotal, nombre="Mora"):
    resp = client.post(f"/ganaderias/{gid}/animales/", headers=headers, json={
        "crotal": crotal, "nombre": nombre, "fecha_nacimiento": "2018-01-01", "sexo": "hembra",
        "rol": "madre", "composicion_racial": {}, "ganaderia_id": gid})
    assert resp.status_code == 201, resp.json()


def _prenez(client, headers, gid, crotal, cubricion):
    resp = client.post(f"/ganaderias/{gid}/reproduccion/", headers=headers, json={
        "ganaderia_id": gid, "crotal_madre": crotal, "fecha_cubricion": cubricion})
    assert resp.status_code == 201, resp.json()
    return resp.json()


def _avisos(db, gid, hoy):
    db.expire_all()
    return avisos_ganaderia(db, db.get(Ganaderia, gid), hoy)


@pytest.fixture()
def bovino(client, usuario_y_token):
    headers = usuario_y_token[2]
    gid = _crear_ganaderia(client, headers, "bovino")
    _madre(client, headers, gid, f"ES1{gid:05d}00001")
    return gid, headers, f"ES1{gid:05d}00001"


@pytest.fixture()
def equino(client, usuario_y_token):
    headers = usuario_y_token[2]
    gid = _crear_ganaderia(client, headers, "equino")
    _madre(client, headers, gid, f"724{gid:06d}000001", nombre="Lucera")
    return gid, headers, f"724{gid:06d}000001"


# ─── Reglas ─────────────────────────────────────────────────────────────────

def test_partos_previstos_30_10_y_0_dias(client, db, bovino):
    gid, headers, crotal = bovino
    parto = D(_prenez(client, headers, gid, crotal, "2026-03-10")["fecha_esperada_parto"])

    def partos(faltan):
        return [a for a in _avisos(db, gid, parto - timedelta(days=faltan)) if a.tipo == "parto"]

    a = partos(30)
    assert len(a) == 1 and a[0].dias == 30 and "Faltan 30 días para el parto previsto de Mora" in a[0].mensaje
    assert a[0].clave.startswith("parto30:")
    assert partos(10)[0].clave.startswith("parto10:") and "10 días" in partos(10)[0].mensaje
    assert "Hoy es el día previsto para el parto de Mora" in partos(0)[0].mensaje
    # Solo el día exacto: ni antes, ni después, ni con el parto ya pasado
    for faltan in (31, 29, 28, 11, 9, 1, -1, -2):
        assert partos(faltan) == [], faltan


def test_parto_confirmado_no_avisa(client, db, bovino):
    gid, headers, crotal = bovino
    p = _prenez(client, headers, gid, crotal, "2026-03-10")
    assert client.patch(f"/ganaderias/{gid}/reproduccion/{p['id']}/confirmar", headers=headers).status_code == 200
    hoy = D(p["fecha_esperada_parto"])
    assert [a for a in _avisos(db, gid, hoy) if a.tipo == "parto"] == []


def test_bovino_celo_a_los_9_y_21_dias_de_la_cubricion(client, db, bovino):
    gid, headers, crotal = bovino
    _prenez(client, headers, gid, crotal, "2026-03-10")

    def celos(hoy):
        return [a for a in _avisos(db, gid, D(hoy)) if a.tipo == "celo"]

    assert celos("2026-03-18") == []
    a = celos("2026-03-19")
    assert len(a) == 1 and a[0].dias == 9
    assert a[0].mensaje == "Posible celo: han pasado 9 días desde la cubrición de Mora."
    assert celos("2026-03-20") == [] and celos("2026-03-30") == []
    a = celos("2026-03-31")
    assert len(a) == 1 and a[0].dias == 21 and a[0].clave.startswith("celo21:")
    assert celos("2026-04-01") == [] and celos("2026-04-02") == []


def test_equino_celo_y_fin_de_ciclo_tras_el_parto(client, db, equino):
    gid, headers, crotal = equino
    for cria in ("1", "2"):  # mellizos: un solo aviso
        resp = client.post(f"/ganaderias/{gid}/animales/nacimientos/", headers=headers, json={
            "anio": 2026, "fecha_exacta": "2026-04-01", "crotal_animal": f"724{gid:06d}00010{cria}",
            "crotal_madre": crotal, "sexo": "hembra", "ganaderia_id": gid})
        assert resp.status_code == 201, resp.json()

    a = _avisos(db, gid, D("2026-04-10"))
    assert len(a) == 1 and a[0].tipo == "celo_potro" and a[0].dias == 9
    assert a[0].mensaje == "Posible celo: han pasado 9 días desde el parto de Lucera."
    a = _avisos(db, gid, D("2026-05-11"))
    assert len(a) == 1 and a[0].tipo == "fin_ciclo" and a[0].dias == 40
    assert a[0].mensaje == "Posible fin de ciclo: han pasado 40 días desde el parto de Lucera."
    for dia in ("2026-04-11", "2026-04-20", "2026-05-12"):
        assert _avisos(db, gid, D(dia)) == [], dia


def test_en_equino_no_hay_aviso_de_celo_tras_la_cubricion(client, db, equino):
    gid, headers, crotal = equino
    _prenez(client, headers, gid, crotal, "2026-03-10")
    assert _avisos(db, gid, D("2026-03-19")) == []


def test_animal_dado_de_baja_no_avisa(client, db, bovino):
    gid, headers, crotal = bovino
    _prenez(client, headers, gid, crotal, "2026-03-10")
    assert client.post(f"/ganaderias/{gid}/animales/{crotal}/salida", headers=headers, json={
        "crotal": crotal, "fecha_salida": "2026-03-15", "motivo_salida": "muerte natural"}).status_code == 200
    assert _avisos(db, gid, D("2026-03-19")) == []


def test_pagina_de_inicio_muestra_los_avisos_de_hoy(client, bovino, monkeypatch):
    gid, headers, crotal = bovino
    _prenez(client, headers, gid, crotal, "2026-03-10")
    monkeypatch.setattr("app.routers.push.hoy_espana", lambda: D("2026-03-19"))
    resp = client.get(f"/ganaderias/{gid}/avisos/", headers=headers)
    assert resp.status_code == 200
    assert [(a["tipo"], a["nombre"], a["dias"]) for a in resp.json()] == [("celo", "Mora", 9)]


# ─── Notificaciones push ────────────────────────────────────────────────────

@pytest.fixture()
def push(monkeypatch):
    """Claves VAPID de prueba y envío simulado: devuelve la lista de envíos."""
    monkeypatch.setattr(settings, "VAPID_PUBLIC_KEY", "clave-publica")
    monkeypatch.setattr(settings, "VAPID_PRIVATE_KEY", "clave-privada")
    enviados = []
    monkeypatch.setattr(servicio_push, "_enviar", lambda sub, datos: enviados.append((sub["endpoint"], datos)))
    return enviados


def _suscribir(client, headers, endpoint):
    resp = client.post("/push/suscripciones", headers=headers,
                       json={"endpoint": endpoint, "keys": {"p256dh": "p", "auth": "a"}})
    assert resp.status_code == 201, resp.json()


def test_sin_claves_vapid_las_notificaciones_estan_desactivadas(client, usuario_y_token):
    assert client.get("/push/clave-publica").status_code == 503


def test_suscribirse_probar_y_darse_de_baja(client, usuario_y_token, push):
    headers = usuario_y_token[2]
    assert client.get("/push/clave-publica").json() == {"clave": "clave-publica"}
    assert client.post("/push/prueba", headers=headers).status_code == 404
    _suscribir(client, headers, "https://push.test/movil")
    _suscribir(client, headers, "https://push.test/movil")  # repetir no duplica
    assert client.post("/push/prueba", headers=headers).json() == {"enviadas": 1}
    assert client.post("/push/suscripciones/baja", headers=headers,
                       json={"endpoint": "https://push.test/movil"}).status_code == 200
    assert client.post("/push/prueba", headers=headers).status_code == 404


def test_se_envia_una_vez_cada_aviso_al_admin(client, db, bovino, push):
    gid, headers, crotal = bovino
    _prenez(client, headers, gid, crotal, "2026-03-10")
    _suscribir(client, headers, f"https://push.test/admin{gid}")

    assert enviar_avisos_pendientes(db, D("2026-03-19")) == 1
    assert len(push) == 1 and "Mora" in push[0][1] and "9 días" in push[0][1]
    # La tarea se repite cada hora: el mismo día no se vuelve a notificar
    assert enviar_avisos_pendientes(db, D("2026-03-19")) == 0
    assert len(push) == 1


def test_si_nadie_tiene_notificaciones_el_aviso_queda_pendiente(client, db, bovino, push):
    """Si el admin las activa ese mismo día, el aviso le llega en la siguiente revisión."""
    gid, headers, crotal = bovino
    _prenez(client, headers, gid, crotal, "2026-03-10")
    assert enviar_avisos_pendientes(db, D("2026-03-19")) == 0
    _suscribir(client, headers, f"https://push.test/tarde{gid}")
    assert enviar_avisos_pendientes(db, D("2026-03-19")) == 1


def test_los_avisos_llegan_a_todos_los_miembros_con_notificaciones(client, db, bovino, push, bandeja):
    """Admin, colaborador y solo lectura reciben los avisos si los activan en su dispositivo."""
    from app.tests.test_roles import _nuevo_usuario
    gid, headers, crotal = bovino
    _prenez(client, headers, gid, crotal, "2026-03-10")
    _, headers_lector = _nuevo_usuario(client, bandeja)
    inv = client.post(f"/ganaderias/{gid}/invitaciones", headers=headers).json()
    client.post("/auth/invitacion/usar", json={"token": inv["token"]}, headers=headers_lector)
    _suscribir(client, headers_lector, f"https://push.test/lector{gid}")
    _suscribir(client, headers, f"https://push.test/jefe{gid}")

    assert enviar_avisos_pendientes(db, D("2026-03-19")) == 1
    assert sorted(e for e, _ in push) == sorted([f"https://push.test/jefe{gid}", f"https://push.test/lector{gid}"])


def test_si_falla_el_envio_el_aviso_se_reintenta(client, db, bovino, push, monkeypatch):
    gid, headers, crotal = bovino
    _prenez(client, headers, gid, crotal, "2026-03-10")
    _suscribir(client, headers, f"https://push.test/falla{gid}")

    def falla(sub, datos):
        raise RuntimeError("servicio de push caído")
    original = servicio_push._enviar
    monkeypatch.setattr(servicio_push, "_enviar", falla)
    assert enviar_avisos_pendientes(db, D("2026-03-19")) == 0
    monkeypatch.setattr(servicio_push, "_enviar", original)
    assert enviar_avisos_pendientes(db, D("2026-03-19")) == 1


def test_dispositivo_caducado_se_elimina(client, db, usuario_y_token, push, monkeypatch):
    headers = usuario_y_token[2]
    _suscribir(client, headers, "https://push.test/viejo")

    class Caducada(Exception):
        response = type("R", (), {"status_code": 410})()

    def falla(sub, datos):
        raise Caducada()
    monkeypatch.setattr(servicio_push, "_enviar", falla)
    assert client.post("/push/prueba", headers=headers).status_code == 404
    db.expire_all()
    assert db.query(PushSuscripcion).filter_by(endpoint="https://push.test/viejo").first() is None
