import pytest


def test_sin_token_no_hay_acceso(client):
    for url in ["/api/clientes", "/api/trabajos", "/api/jornadas/dia", "/api/pagos", "/api/inicio"]:
        assert client.get(url).status_code == 401


def test_encargado_puede_trabajar_con_clientes(encargado):
    r = encargado.post("/api/clientes", json={
        "razon_social": "Juan Perez", "tipo_documento": "DNI", "numero_documento": "12345678"})
    assert r["message"] == "Cliente creado correctamente"


# --- Unidades


def test_unidades_iniciales_y_nueva(admin):
    items = admin.get("/api/unidades")["data"]["items"]
    assert [(u["nombre"], u["equivalencia"]) for u in items] == [("UNIDAD", 1), ("MILLAR", 1000)]

    ciento = admin.post("/api/unidades", json={"nombre": "ciento", "equivalencia": 100})["data"]
    assert ciento["nombre"] == "CIENTO"
    r = admin.post("/api/unidades", json={"nombre": "Ciento", "equivalencia": 100}, esperado=409)
    assert r["message"] == "Ya existe la unidad 'CIENTO'."
    admin.post("/api/unidades", json={"nombre": "X", "equivalencia": 0}, esperado=422)


def test_no_cambia_equivalencia_si_la_unidad_se_usa(admin, datos, crear_trabajo):
    crear_trabajo()
    millar = datos["unidades"]["MILLAR"]
    r = admin.put(f"/api/unidades/{millar}", json={"nombre": "MILLAR", "equivalencia": 500}, esperado=409)
    assert "ya se usa en trabajos" in r["message"]
    # Renombrar sin cambiar la equivalencia si se puede.
    admin.put(f"/api/unidades/{millar}", json={"nombre": "MILLAR", "equivalencia": 1000})


# --- Clientes


@pytest.mark.parametrize(
    "tipo, numero, mensaje",
    [
        ("RUC", "12345678", "El RUC debe tener 11 dígitos."),
        ("DNI", "1234567A", "El DNI debe tener 8 dígitos."),
    ],
)
def test_documento_invalido(admin, tipo, numero, mensaje):
    r = admin.post("/api/clientes", esperado=422, json={
        "razon_social": "X", "tipo_documento": tipo, "numero_documento": numero})
    assert r["message"] == mensaje


def test_cliente_duplicado_busqueda_y_edicion(admin, datos):
    r = admin.post("/api/clientes", esperado=409, json={
        "razon_social": "Otro", "tipo_documento": "RUC", "numero_documento": "20123456789"})
    assert r["message"] == "Ya existe un cliente con el documento 20123456789."

    assert admin.get("/api/clientes", params={"search": "confecciones"})["data"]["total"] == 1
    assert admin.get("/api/clientes", params={"search": "2012345"})["data"]["total"] == 1
    assert admin.get("/api/clientes", params={"search": "nada"})["data"]["total"] == 0

    editado = admin.put(f"/api/clientes/{datos['cliente']}", json={
        "razon_social": "Confecciones Lima", "tipo_documento": "RUC",
        "numero_documento": "20123456789", "telefono": "924556482"})["data"]
    assert editado["razon_social"] == "Confecciones Lima"


def test_cliente_con_trabajos_activos_no_se_desactiva(admin, datos, crear_trabajo):
    trabajo = crear_trabajo()
    r = admin.patch(f"/api/clientes/{datos['cliente']}/estado", json={"estado": "INACTIVO"}, esperado=409)
    assert r["message"] == "El cliente tiene trabajos activos. Desactívalos primero."

    admin.patch(f"/api/trabajos/{trabajo['id']}/estado", json={"estado": "INACTIVO"})
    admin.patch(f"/api/clientes/{datos['cliente']}/estado", json={"estado": "INACTIVO"})
    # Con el cliente inactivo no se crean trabajos para el.
    r = admin.post("/api/trabajos", esperado=400, json={
        "id_cliente": datos["cliente"], "nombre": "X", "id_unidad": datos["unidades"]["UNIDAD"],
        "cantidad": "1", "precio": "1"})
    assert r["message"] == "El cliente está desactivado."


def test_cliente_inexistente(admin):
    assert admin.get("/api/clientes/999", esperado=404)["message"] == "El cliente no existe."


# --- Trabajadores


def test_trabajador_dni_repetido_y_paginacion(admin, datos):
    r = admin.post("/api/trabajadores", esperado=409, json={
        "nombre": "Otra", "apellido": "X", "dni": "45678912"})
    assert r["message"] == "Ya existe un trabajador con el DNI 45678912."

    pagina = admin.get("/api/trabajadores", params={"limit": 1, "offset": 1})["data"]
    assert pagina["total"] == 2 and pagina["limit"] == 1 and len(pagina["items"]) == 1
    assert pagina["items"][0]["nombre"] == "Rosa"  # orden por nombre: Luis, Rosa
