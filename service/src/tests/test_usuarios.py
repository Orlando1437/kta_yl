from conftest import PASSWORD, Api


def _nuevo(admin, usuario="tia", rol="ENCARGADO", esperado=201, **extra):
    return admin.post("/api/usuarios", esperado=esperado, json={
        "usuario": usuario, "password": PASSWORD, "nombre": "Ana", "apellido": "Solis",
        "rol": rol, **extra,
    })


def test_encargado_no_ve_usuarios(encargado):
    r = encargado.get("/api/usuarios", esperado=403)
    assert r["message"] == "Solo el administrador puede hacer esta acción."


def test_crear_y_listar_usuarios(admin):
    creado = _nuevo(admin, usuario="Tia.Ana", telefono="924556482")
    assert creado["message"] == "Usuario creado correctamente"
    assert creado["data"]["usuario"] == "tia.ana"
    assert "password_hash" not in creado["data"]

    lista = admin.get("/api/usuarios", params={"search": "ana"})["data"]
    assert lista["total"] == 1 and lista["items"][0]["usuario"] == "tia.ana"


def test_usuario_repetido_y_datos_invalidos(admin):
    _nuevo(admin)
    assert _nuevo(admin, usuario="TIA", esperado=409)["message"] == "Ya existe el usuario 'tia'."
    r = admin.post("/api/usuarios", esperado=422, json={
        "usuario": "otra", "password": "corta", "nombre": "A", "apellido": "B", "rol": "ENCARGADO"})
    assert r["message"] == "password: La contraseña debe tener al menos 8 caracteres."


def test_no_puede_desactivarse_ni_quedar_sin_admin(admin, client):
    yo = admin.get("/api/auth/me")["data"]["usuario"]
    r = admin.patch(f"/api/usuarios/{yo['id']}/estado", json={"estado": "INACTIVO"}, esperado=409)
    assert r["message"] == "No puedes desactivar tu propio usuario."

    r = admin.put(f"/api/usuarios/{yo['id']}", esperado=409, json={
        "nombre": "Orlando", "apellido": "Solis", "rol": "ENCARGADO"})
    assert r["message"] == "Debe quedar al menos un administrador activo."


def test_desactivar_corta_la_sesion_y_restablecer_password(admin, client, login):
    tia = _nuevo(admin)["data"]
    tia_api = Api(client, login("tia"))
    tia_api.get("/api/clientes")

    admin.patch(f"/api/usuarios/{tia['id']}/estado", json={"estado": "INACTIVO"})
    tia_api.get("/api/clientes", esperado=401)

    admin.patch(f"/api/usuarios/{tia['id']}/estado", json={"estado": "ACTIVO"})
    admin.patch(f"/api/usuarios/{tia['id']}/password", json={"password_nueva": "olvidada-123"})
    assert login("tia", "olvidada-123")
