from datetime import timedelta

from app.services.comun import hoy

HOY = hoy()
AYER = HOY - timedelta(days=1)


def _guardar(api, fecha, registros, esperado=200):
    return api.put("/api/jornadas/dia", esperado=esperado, json={
        "fecha": fecha.isoformat(),
        "registros": [{"id_trabajo_trabajador": a, "piezas": p} for a, p in registros],
    })


# --- Trabajos y asignaciones


def test_trabajo_con_avance(admin, datos, crear_trabajo, asignar):
    trabajo = crear_trabajo()
    assert trabajo["total"] == "12500.00"
    assert trabajo["cliente"] == "Confecciones Lima SAC" and trabajo["unidad"] == "MILLAR"

    rosa = asignar(trabajo["id"], datos["rosa"], "200")
    _guardar(admin, AYER, [(rosa["id"], 1500)])
    t = admin.get(f"/api/trabajos/{trabajo['id']}")["data"]
    assert t["piezas_registradas"] == 1500
    assert t["avance"] == "1.50"            # 1.5 millares de 50
    assert t["porcentaje_avance"] == "3.00"


def test_asignaciones(admin, datos, crear_trabajo, asignar):
    trabajo = crear_trabajo()
    rosa = asignar(trabajo["id"], datos["rosa"], "200")
    assert rosa["estado"] == "PENDIENTE" and rosa["trabajador"] == "Rosa Quispe"

    r = admin.post(f"/api/trabajos/{trabajo['id']}/trabajadores", esperado=409,
                   json={"id_trabajador": datos["rosa"], "precio_trabajador": "1"})
    assert r["message"] == "El trabajador ya está asignado a este trabajo."

    # Con jornadas sin pagar no se anula.
    _guardar(admin, AYER, [(rosa["id"], 100)])
    r = admin.patch(f"/api/asignaciones/{rosa['id']}/estado", json={"estado": "ANULADO"}, esperado=409)
    assert "jornadas sin pagar" in r["message"]

    # Sin jornadas pendientes si, y al volver a asignarla se reactiva con el precio nuevo.
    _guardar(admin, AYER, [(rosa["id"], 0)])
    admin.patch(f"/api/asignaciones/{rosa['id']}/estado", json={"estado": "ANULADO"})
    otra_vez = asignar(trabajo["id"], datos["rosa"], "210")
    assert otra_vez["id"] == rosa["id"] and otra_vez["estado"] == "PENDIENTE"
    assert otra_vez["precio_trabajador"] == "210.00"


def test_no_cambia_unidad_con_jornadas(admin, datos, crear_trabajo, asignar):
    trabajo = crear_trabajo()
    rosa = asignar(trabajo["id"], datos["rosa"], "200")
    _guardar(admin, AYER, [(rosa["id"], 10)])
    r = admin.put(f"/api/trabajos/{trabajo['id']}", esperado=409, json={
        "id_cliente": datos["cliente"], "nombre": "Armado de cajas",
        "id_unidad": datos["unidades"]["UNIDAD"], "cantidad": "50", "precio": "250"})
    assert r["message"] == "No se puede cambiar la unidad: el trabajo ya tiene jornadas registradas."


# --- Jornada del dia


def test_planilla_y_guardado_del_dia(encargado, admin, datos, crear_trabajo, asignar):
    trabajo = crear_trabajo()
    rosa = asignar(trabajo["id"], datos["rosa"], "200")
    luis = asignar(trabajo["id"], datos["luis"], "180")

    planilla = encargado.get("/api/jornadas/dia", params={"fecha": HOY.isoformat()})["data"]
    assert len(planilla["trabajos"]) == 1
    nombres = [t["trabajador"] for t in planilla["trabajos"][0]["trabajadores"]]
    assert nombres == ["Luis Rojas", "Rosa Quispe"]
    assert all(t["jornada"] is None for t in planilla["trabajos"][0]["trabajadores"])

    r = _guardar(encargado, HOY, [(rosa["id"], 1500), (luis["id"], None)])["data"]
    assert (r["creadas"], r["sin_cambios"]) == (1, 1)
    r = _guardar(encargado, HOY, [(rosa["id"], 1500), (luis["id"], 900)])["data"]
    assert (r["creadas"], r["sin_cambios"]) == (1, 1)
    r = _guardar(encargado, HOY, [(rosa["id"], 1400), (luis["id"], 0)])["data"]
    assert (r["actualizadas"], r["anuladas"]) == (1, 1)

    planilla = encargado.get("/api/jornadas/dia")["data"]  # sin fecha = hoy
    por_nombre = {t["trabajador"]: t["jornada"] for t in planilla["trabajos"][0]["trabajadores"]}
    assert por_nombre["Rosa Quispe"]["piezas"] == 1400
    assert por_nombre["Luis Rojas"] is None  # la anulada no aparece


def test_reglas_de_la_jornada(admin, datos, crear_trabajo, asignar):
    trabajo = crear_trabajo()
    rosa = asignar(trabajo["id"], datos["rosa"], "200")

    r = _guardar(admin, HOY + timedelta(days=1), [(rosa["id"], 10)], esperado=400)
    assert r["message"] == "No se pueden registrar jornadas de fechas futuras."

    r = admin.put("/api/jornadas/dia", esperado=422, json={"fecha": HOY.isoformat(), "registros": [
        {"id_trabajo_trabajador": rosa["id"], "piezas": 1},
        {"id_trabajo_trabajador": rosa["id"], "piezas": 2}]})
    assert r["message"] == "registros: Hay trabajadores repetidos en la planilla."

    # Trabajador desactivado: sale de la planilla y no se le registra.
    admin.patch(f"/api/trabajadores/{datos['rosa']}/estado", json={"estado": "INACTIVO"})
    assert admin.get("/api/jornadas/dia")["data"]["trabajos"] == []
    r = _guardar(admin, HOY, [(rosa["id"], 10)], esperado=400)
    assert r["message"] == "No se puede registrar la jornada: Rosa Quispe está desactivado."


def test_historial_de_jornadas(admin, datos, crear_trabajo, asignar):
    trabajo = crear_trabajo()
    rosa = asignar(trabajo["id"], datos["rosa"], "200")
    _guardar(admin, AYER, [(rosa["id"], 1500)])
    _guardar(admin, HOY, [(rosa["id"], 500)])

    lista = admin.get("/api/jornadas", params={"id_trabajador": datos["rosa"]})["data"]
    assert lista["total"] == 2
    primera = lista["items"][0]  # la mas reciente primero
    assert primera["fecha"] == HOY.isoformat()
    assert primera["cantidad_en_unidad"] == "0.50" and primera["monto"] == "100.00"
