from datetime import timedelta

import pytest

from app.services.comun import hoy

DIA2 = hoy() - timedelta(days=1)
DIA1 = hoy() - timedelta(days=2)
RANGO = {"fecha_inicio": DIA1.isoformat(), "fecha_fin": DIA2.isoformat()}


def _guardar(api, fecha, registros, esperado=200):
    return api.put("/api/jornadas/dia", esperado=esperado, json={
        "fecha": fecha.isoformat(),
        "registros": [{"id_trabajo_trabajador": a, "piezas": p} for a, p in registros],
    })


@pytest.fixture
def escenario(admin, datos, crear_trabajo, asignar):
    """Cajas por millar: Rosa a S/ 200, Luis a S/ 180. Asas por unidad: Rosa a S/ 0.50."""
    cajas = crear_trabajo("Armado de cajas", "MILLAR")
    asas = crear_trabajo("Colocado de asas", "UNIDAD", cantidad="5000", precio="0.80")
    rosa_cajas = asignar(cajas["id"], datos["rosa"], "200")
    luis_cajas = asignar(cajas["id"], datos["luis"], "180")
    rosa_asas = asignar(asas["id"], datos["rosa"], "0.50")
    _guardar(admin, DIA1, [(rosa_cajas["id"], 1500), (luis_cajas["id"], 1000), (rosa_asas["id"], 40)])
    _guardar(admin, DIA2, [(rosa_cajas["id"], 1200)])
    return {"cajas": cajas["id"], "asas": asas["id"], "rosa_cajas": rosa_cajas["id"]}


def test_vista_previa(admin, escenario):
    v = admin.get("/api/pagos/vista-previa", params=RANGO)["data"]
    # Rosa: 2700 / 1000 x 200 = 540 (cajas) + 40 x 0.50 = 20 (asas). Luis: 1000 / 1000 x 180 = 180.
    assert v["monto_total"] == "740.00" and v["jornadas"] == 4
    totales = {t["trabajador"]: t["monto"] for t in v["trabajadores"]}
    assert totales == {"Luis Rojas": "180.00", "Rosa Quispe": "560.00"}

    cajas = next(t for t in v["trabajos"] if t["id_trabajo"] == escenario["cajas"])
    rosa = next(l for l in cajas["trabajadores"] if l["trabajador"] == "Rosa Quispe")
    assert (rosa["piezas"], rosa["cantidad_en_unidad"], rosa["monto"], rosa["jornadas"]) == (
        2700, "2.70", "540.00", 2)

    # Quitando asas: solo cajas, pero asas sigue en la lista marcada como no incluida.
    v = admin.get("/api/pagos/vista-previa", params={**RANGO, "excluir_trabajos": escenario["asas"]})["data"]
    assert v["monto_total"] == "720.00"
    assert {t["id_trabajo"]: t["incluido"] for t in v["trabajos"]} == {
        escenario["cajas"]: True, escenario["asas"]: False}


def test_confirmar_quitando_un_trabajo_y_luego_pagarlo(admin, escenario):
    pago = admin.post("/api/pagos", json={**RANGO, "excluir_trabajos": [escenario["asas"]]})
    assert pago["message"] == "Pago registrado correctamente"
    p = pago["data"]
    assert p["monto_total"] == "720.00" and p["trabajadores"] == 2 and p["estado"] == "CONFIRMADO"
    rosa = next(t for t in p["detalle"] if t["trabajador"] == "Rosa Quispe")
    assert rosa["monto"] == "540.00" and rosa["trabajos"][0]["precio"] == "200.00"

    # Las jornadas pagadas quedan PAGADA y no se pueden cambiar; las de asas siguen pendientes.
    estados = {j["trabajo"]: j["estado"] for j in admin.get("/api/jornadas")["data"]["items"]}
    assert estados == {"Armado de cajas": "PAGADA", "Colocado de asas": "PENDIENTE"}
    r = _guardar(admin, DIA2, [(escenario["rosa_cajas"], 1300)], esperado=409)
    assert r["message"].startswith("La jornada ya está pagada")

    # Un segundo pago del mismo rango solo lleva lo que faltaba.
    p2 = admin.post("/api/pagos", json=RANGO)["data"]
    assert p2["monto_total"] == "20.00"
    r = admin.post("/api/pagos", json=RANGO, esperado=400)
    assert r["message"].startswith("No hay jornadas pendientes de pago")


def test_precio_cambiado_despues_no_altera_el_pago(admin, escenario):
    p = admin.post("/api/pagos", json=RANGO)["data"]
    admin.put(f"/api/asignaciones/{escenario['rosa_cajas']}", json={"precio_trabajador": "999"})
    assert admin.get(f"/api/pagos/{p['id']}")["data"]["monto_total"] == "740.00"


def test_trabajo_inactivo_pasa_asignaciones_a_pagado_y_anular_las_reabre(admin, escenario):
    # Inactivo con jornadas por pagar: siguen PENDIENTE.
    admin.patch(f"/api/trabajos/{escenario['cajas']}/estado", json={"estado": "INACTIVO"})
    asig = admin.get(f"/api/trabajos/{escenario['cajas']}/trabajadores")["data"]
    assert {a["estado"] for a in asig} == {"PENDIENTE"}
    assert {a["trabajador"]: a["monto_pendiente"] for a in asig} == {
        "Luis Rojas": "180.00", "Rosa Quispe": "540.00"}

    # Al pagarlas, pasan a PAGADO solas.
    pago = admin.post("/api/pagos", json=RANGO)["data"]
    asig = admin.get(f"/api/trabajos/{escenario['cajas']}/trabajadores")["data"]
    assert {a["estado"] for a in asig} == {"PAGADO"}
    assert admin.patch(f"/api/asignaciones/{asig[0]['id']}/estado", json={"estado": "ANULADO"},
                       esperado=409)["message"] == "La asignación está PAGADO y no se puede modificar."

    # Anular el pago: jornadas a PENDIENTE y asignaciones a PENDIENTE.
    anulado = admin.patch(f"/api/pagos/{pago['id']}/estado", json={"estado": "ANULADO"})
    assert anulado["message"] == "Pago anulado correctamente"
    assert {j["estado"] for j in admin.get("/api/jornadas")["data"]["items"]} == {"PENDIENTE"}
    asig = admin.get(f"/api/trabajos/{escenario['cajas']}/trabajadores")["data"]
    assert {a["estado"] for a in asig} == {"PENDIENTE"}
    r = admin.patch(f"/api/pagos/{pago['id']}/estado", json={"estado": "ANULADO"}, esperado=409)
    assert r["message"] == "El pago ya está anulado."

    # Reactivar el trabajo deja todo como al inicio y se puede volver a pagar igual.
    admin.patch(f"/api/trabajos/{escenario['cajas']}/estado", json={"estado": "ACTIVO"})
    assert admin.post("/api/pagos", json=RANGO)["data"]["monto_total"] == "740.00"


def test_lista_de_pagos_e_inicio(admin, encargado, escenario):
    inicio = encargado.get("/api/inicio")["data"]
    assert inicio["trabajos_activos"] == 2
    assert inicio["por_pagar"] == {"monto": "740.00", "jornadas": 4, "desde": DIA1.isoformat()}

    encargado.post("/api/pagos", json={**RANGO, "excluir_trabajos": [escenario["asas"]]})
    lista = admin.get("/api/pagos")["data"]
    assert lista["total"] == 1
    assert lista["items"][0]["registrado_por"] == "Nombre Apellido"
    assert encargado.get("/api/inicio")["data"]["por_pagar"]["monto"] == "20.00"


def test_rango_invertido(admin):
    r = admin.get("/api/pagos/vista-previa", esperado=400,
                  params={"fecha_inicio": DIA2.isoformat(), "fecha_fin": DIA1.isoformat()})
    assert r["message"] == "La fecha final no puede ser anterior a la inicial."
