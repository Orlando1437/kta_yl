def _logs(admin, **filtros):
    return admin.get("/api/log-cambios", params=filtros)["data"]["items"]


def test_solo_el_admin_ve_el_log(encargado):
    encargado.get("/api/log-cambios", esperado=403)


def test_registra_creacion_edicion_y_estado(admin, encargado, datos):
    id_cliente = datos["cliente"]
    creacion = _logs(admin, tabla="clientes", id_registro=id_cliente)
    assert len(creacion) == 1 and creacion[0]["accion"] == "CREACION"
    assert creacion[0]["usuario"] == "Nombre Apellido"
    assert creacion[0]["cambios"]["numero_documento"] == {"antes": None, "despues": "20123456789"}

    # La encargada edita: queda quien fue y que cambio (solo lo que cambio).
    encargado.put(f"/api/clientes/{id_cliente}", json={
        "razon_social": "Confecciones Lima", "tipo_documento": "RUC",
        "numero_documento": "20123456789"})
    encargado.patch(f"/api/clientes/{id_cliente}/estado", json={"estado": "INACTIVO"})

    ultimos = _logs(admin, tabla="clientes", id_registro=id_cliente)
    assert [l["accion"] for l in ultimos] == ["CAMBIO_ESTADO", "EDICION", "CREACION"]
    assert ultimos[0]["cambios"] == {"estado": {"antes": "ACTIVO", "despues": "INACTIVO"}}
    assert ultimos[1]["cambios"] == {
        "razon_social": {"antes": "Confecciones Lima SAC", "despues": "Confecciones Lima"}}
    assert {l["id_usuario"] for l in ultimos[:2]} == {ultimos[0]["id_usuario"]}
    assert ultimos[0]["id_usuario"] != ultimos[2]["id_usuario"]


def test_guardar_sin_cambios_no_ensucia_el_log(admin, datos):
    admin.put(f"/api/clientes/{datos['cliente']}", json={
        "razon_social": "Confecciones Lima SAC", "tipo_documento": "RUC",
        "numero_documento": "20123456789"})
    assert len(_logs(admin, tabla="clientes")) == 1


def test_cambio_de_precio_queda_registrado(admin, datos, crear_trabajo, asignar):
    trabajo = crear_trabajo()
    rosa = asignar(trabajo["id"], datos["rosa"], "200")
    admin.put(f"/api/asignaciones/{rosa['id']}", json={"precio_trabajador": "220"})
    log = _logs(admin, tabla="trabajo_trabajador", accion="EDICION")[0]
    assert log["cambios"] == {"precio_trabajador": {"antes": "200.00", "despues": "220.00"}}


def test_las_contrasenas_no_se_ven(admin):
    yo = admin.get("/api/auth/me")["data"]["usuario"]
    admin.patch(f"/api/usuarios/{yo['id']}/password", json={"password_nueva": "otra-clave-9"})
    log = _logs(admin, tabla="usuarios", id_registro=yo["id"])[0]
    assert log["cambios"] == {"password_hash": {"antes": "(contraseña)", "despues": "(contraseña)"}}
